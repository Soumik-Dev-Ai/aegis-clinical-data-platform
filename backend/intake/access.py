from datetime import timedelta
from hashlib import sha256
import hmac
import time

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .http import APIError
from .models import Membership, ResearchGrant, Throttle


def limit(purpose, value, *, maximum=10, seconds=900):
    key = hmac.new(settings.SECRET_KEY.encode(), f"{purpose}:{value}".encode(), sha256).hexdigest()
    now = timezone.now()
    with transaction.atomic():
        bucket, _ = Throttle.objects.select_for_update().get_or_create(
            key=key, defaults={"expires_at": now + timedelta(seconds=seconds)},
        )
        if bucket.expires_at <= now:
            bucket.attempts = 0
            bucket.expires_at = now + timedelta(seconds=seconds)
        if bucket.attempts >= maximum:
            raise APIError(429, "try_later")
        bucket.attempts += 1
        bucket.save(update_fields=("attempts", "expires_at"))


def member(request, workspace_id, *, write=False):
    if not request.user.is_authenticated or not request.user.is_active:
        raise APIError(401, "authentication_required")
    grant = Membership.objects.select_related("workspace").filter(
        workspace_id=workspace_id, workspace__active=True, user=request.user,
    ).first()
    if not grant:
        raise APIError(404, "not_found")
    if write and grant.role not in (Membership.OWNER, Membership.MANAGER):
        raise APIError(403, "forbidden")
    if request.session.get("mfa_user") != request.user.pk:
        raise APIError(403, "mfa_required")
    return grant


def recent_mfa(request):
    confirmation = request.session.get("mfa_at", 0)
    if request.session.get("mfa_user") != request.user.pk or not 0 <= time.time() - confirmation <= 300:
        raise APIError(403, "recent_mfa_required")


def active_grants(grant, dataset_id=None):
    """Return active, non-expired ResearchGrant queryset for this membership incarnation."""
    now = timezone.now()
    qs = ResearchGrant.objects.filter(
        membership=grant, workspace_id=grant.workspace_id, user_id=grant.user_id, revoked=False,
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
    if dataset_id is not None:
        qs = qs.filter(Q(dataset_id__isnull=True) | Q(dataset_id=dataset_id))
    return qs


def capabilities_for(grant, dataset_id=None) -> list[str]:
    """Compute server-authoritative capability list for a membership (1.03)."""
    caps: list[str] = []
    personal_owner = grant.workspace.personal and grant.role == Membership.OWNER
    if grant.role in (Membership.OWNER, Membership.MANAGER):
        caps.extend(["dataset.import", "dataset.publish"])
    if grant.role == Membership.OWNER:
        caps.extend(["dataset.delete", "workspace.view_settings", "workspace.manage"])

    grants = active_grants(grant, dataset_id=dataset_id)
    has_q = grants.filter(can_quality=True).exists()
    has_r = grants.filter(can_research=True).exists()
    has_e = grants.filter(can_export=True).exists()

    if personal_owner or grant.role in (Membership.MANAGER, Membership.VIEWER) or has_q:
        caps.append("quality.view")
    if grant.role == Membership.VIEWER:
        caps.append("quality.baseline")
    if grant.role == Membership.VIEWER or (not grant.workspace.personal and grant.role == Membership.OWNER):
        caps.append("terminology.approve")
    if personal_owner or has_r:
        caps.extend(["research.save", "research.execute"])
    if personal_owner or has_r or has_e:
        caps.append("report.read")
    if personal_owner or has_e:
        caps.append("report.export")
    return caps


def require_capability(request, workspace_id, cap: str, *, dataset_id=None) -> Membership:
    grant = member(request, workspace_id)
    if cap not in capabilities_for(grant, dataset_id=dataset_id):
        raise APIError(403, "forbidden")
    return grant


def accessible_dataset_ids(grant, cap: str):
    """Return None when all workspace datasets are allowed, or the exact allowed UUID set."""
    if cap in ("dataset.import", "dataset.publish", "dataset.delete"):
        if cap == "dataset.delete":
            return None if grant.role == Membership.OWNER else set()
        return None if grant.role in (Membership.OWNER, Membership.MANAGER) else set()
    if grant.workspace.personal and grant.role == Membership.OWNER:
        return None
    if cap == "quality.view" and grant.role in (Membership.MANAGER, Membership.VIEWER):
        return None
    grants = active_grants(grant)
    if cap == "quality.view":
        qs = grants.filter(can_quality=True)
    elif cap in ("research.save", "research.execute"):
        qs = grants.filter(can_research=True)
    elif cap == "report.read":
        qs = grants.filter(Q(can_research=True) | Q(can_export=True))
    elif cap == "report.export":
        qs = grants.filter(can_export=True)
    else:
        return set()
    if qs.filter(dataset_id__isnull=True).exists():
        return None
    return set(qs.values_list("dataset_id", flat=True))
