import time
from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
import pyotp

from .access import capabilities_for, limit, member, recent_mfa
from .http import APIError, api, bind_workspace, body, required_text
from .models import (
    Audit, Dataset, DownloadTicket, Factor, Import, Invitation, Membership,
    RecoveryCode, ResearchExecution, ResearchGrant, Workspace,
)

User = get_user_model()
SIGNUP_SALT = "aegis.email-verification.v1"
INVITE_SALT = "aegis.membership-invitation.v1"


def email_value(data):
    email = required_text(data, "email", 150).lower()
    try:
        validate_email(email)
    except ValidationError as exc:
        raise APIError(422, "invalid_email") from exc
    return email


def remote(request):
    return request.META.get("REMOTE_ADDR", "unknown")


def _account_user(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    if request.session.get("mfa_user") != request.user.pk:
        raise APIError(403, "mfa_required")
    return request.user


@api("GET", "PATCH")
def account(request):
    user = _account_user(request)
    if request.method == "PATCH":
        user.first_name = required_text(body(request), "name", 100)
        user.save(update_fields=("first_name",))
    return JsonResponse({"name": user.first_name or user.email, "email": user.email,
                         "mfaEnabled": Factor.objects.filter(user=user, active=True).exists(), "sessions": []})


@api("POST")
def change_password(request):
    from django.contrib.auth import update_session_auth_hash

    user = _account_user(request)
    recent_mfa(request)
    limit("password-change", user.pk, maximum=5)
    data = body(request)
    new = data.get("next")
    if not isinstance(new, str) or not 12 <= len(new) <= 128:
        raise APIError(422, "invalid_password")
    if not user.check_password(required_text(data, "current", 128)):
        raise APIError(403, "reauthentication_required")
    try:
        password_validation.validate_password(new, user)
    except ValidationError as exc:
        raise APIError(422, "invalid_password") from exc
    user.set_password(new)
    user.save(update_fields=("password",))
    update_session_auth_hash(request, user)
    return JsonResponse({"status": "password_changed"})


@api("POST")
def inspect_invite(request):
    user = _account_user(request)
    try:
        key = signing.loads(required_text(body(request), "token", 1024), salt=INVITE_SALT, max_age=72*3600)
    except signing.BadSignature as exc:
        raise APIError(404, "not_found") from exc
    invite = Invitation.objects.select_related("workspace").filter(
        pk=key, recipient=user.email, status="pending", expires_at__gt=timezone.now(), workspace__active=True,
    ).first()
    if not invite:
        raise APIError(404, "not_found")
    return JsonResponse({"organization": invite.workspace.name, "email": user.email, "role": invite.role,
                         "scope": "Internal workspace", "state": "open", "expiresAt": invite.expires_at,
                         "policies": [{"title": "Synthetic data only", "summary": "Use authorized inputs only."}]})


@api("GET")
def workspace_settings(request, workspace_id):
    grant = member(request, workspace_id)
    if grant.role != Membership.OWNER:
        raise APIError(403, "forbidden")
    members = Membership.objects.select_related("user").filter(workspace_id=workspace_id).order_by("pk")
    invites = Invitation.objects.filter(
        workspace_id=workspace_id, status="pending", expires_at__gt=timezone.now(),
    ).order_by("-expires_at")
    grants = ResearchGrant.objects.select_related("user", "dataset").filter(
        workspace_id=workspace_id, revoked=False,
    ).order_by("-created_at")
    return JsonResponse({
        "members": [{"id": m.pk, "role": m.role, "name": m.user.first_name or m.user.email,
                     "email": m.user.email} for m in members[:100]],
        "invitations": [{"id": i.pk, "role": i.role, "email": i.recipient,
                         "expiresAt": i.expires_at} for i in invites[:100]],
        "grants": [{"id": g.pk, "membership_id": g.membership_id, "email": g.user.email,
                    "dataset_id": g.dataset_id, "can_quality": g.can_quality,
                    "can_research": g.can_research, "can_export": g.can_export,
                    "expires_at": g.expires_at} for g in grants[:100]],
        "roles": [{"name": Membership.MANAGER, "description": "Import and publish synthetic data."},
                  {"name": Membership.VIEWER, "description": "Review quality and approved results."}],
        "permittedActions": [] if grant.workspace.personal else ["invite", "change_role", "remove_member", "manage_grants"],
    })


@api("GET")
def session(request):
    csrf = get_token(request)
    user = request.user
    user_info = None
    if user.is_authenticated:
        user_info = {
            "id": str(user.pk), "name": user.first_name or user.email, "email": user.email, "mfa": request.session.get("mfa_user") == user.pk,
            "factor_enrolled": Factor.objects.filter(user=user, active=True).exists(),
        }
    return JsonResponse({"user": user_info, "csrf_token": csrf})


@api("POST")
def signup(request):
    data = body(request)
    email = email_value(data)
    limit("signup-address", remote(request), maximum=20)
    limit("signup-email", email, maximum=3)
    if "password" in data and data.get("password"):
        password = data.get("password")
        if not isinstance(password, str) or not 12 <= len(password) <= 128:
            raise APIError(422, "invalid_password")
        name = required_text(data, "name", 100) if data.get("name") else ""
        try:
            with transaction.atomic():
                user = User(username=email, email=email, first_name=name)
                password_validation.validate_password(password, user)
                user.set_password(password)
                user.save(force_insert=True)
                workspace = Workspace.objects.create(name="Personal workspace", personal=True)
                membership = Membership.objects.create(workspace=workspace, user=user, role=Membership.OWNER)
                bind_workspace(workspace.pk, user.pk)
                ResearchGrant.objects.create(
                    workspace=workspace, membership=membership, user=user,
                    can_quality=True, can_research=True, can_export=True, granted_by=user,
                )
        except ValidationError as exc:
            raise APIError(422, "invalid_password") from exc
        except IntegrityError as exc:
            if User.objects.filter(username=email).exists():
                raise APIError(409, "account_exists") from exc
            raise
        request.session.flush()
        login(request, user)
        request.session["mfa_user"] = user.pk
        request.session["mfa_at"] = time.time()
        return JsonResponse({"status": "signed_in"}, status=201)
    if not User.objects.filter(username=email).exists():
        token = signing.dumps({"email": email, "name": required_text(data, "name", 100) if "name" in data else ""}, salt=SIGNUP_SALT)
        send_mail("Verify your Aegis email", f"Use this verification code within one hour:\n\n{token}",
                  settings.DEFAULT_FROM_EMAIL, [email])
    return JsonResponse({"status": "verification_requested"}, status=202)


@api("POST")
def verify(request):
    data = body(request)
    limit("verify-address", remote(request), maximum=30)
    token = required_text(data, "token", 2048)
    password = data.get("password")
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise APIError(422, "invalid_password")
    try:
        proof = signing.loads(token, salt=SIGNUP_SALT, max_age=3600)
        email = proof["email"]
    except signing.BadSignature as exc:
        raise APIError(422, "invalid_verification") from exc
    try:
        with transaction.atomic():
            user = User(username=email, email=email, first_name=required_text(proof, "name", 100) if proof.get("name") else "")
            password_validation.validate_password(password, user)
            user.set_password(password)
            user.save(force_insert=True)
            workspace = Workspace.objects.create(name="Personal workspace", personal=True)
            membership = Membership.objects.create(workspace=workspace, user=user, role=Membership.OWNER)
            bind_workspace(workspace.pk, user.pk)
            ResearchGrant.objects.create(
                workspace=workspace, membership=membership, user=user,
                can_quality=True, can_research=True, can_export=True, granted_by=user,
            )
    except ValidationError as exc:
        raise APIError(422, "invalid_password") from exc
    except IntegrityError as exc:
        if User.objects.filter(username=email).exists():
            raise APIError(409, "verification_used") from exc
        raise
    return JsonResponse({"status": "verified"}, status=201)


@api("POST")
def sign_in(request):
    data = body(request)
    ident = required_text(data, "email" if "email" in data else "username", 150)
    password = data.get("password")
    if not isinstance(password, str) or not 1 <= len(password) <= 128:
        raise APIError(401, "invalid_credentials")
    limit("login-address", remote(request), maximum=50)
    limit("login-email", ident.lower(), maximum=10)
    user = authenticate(request, username=ident.lower(), password=password)
    if user is None:
        by_email = User.objects.filter(email__iexact=ident, is_active=True).first()
        if by_email is not None:
            user = authenticate(request, username=by_email.username, password=password)
        else:
            matches = list(User.objects.filter(first_name__iexact=ident, is_active=True)[:2])
            if len(matches) == 1:
                user = authenticate(request, username=matches[0].username, password=password)
    if user is None:
        raise APIError(401, "invalid_credentials")
    request.session.flush()
    login(request, user)
    if getattr(settings, "SIMPLE_AUTH", False) and not Factor.objects.filter(user=user, active=True).exists():
        request.session["mfa_user"] = user.pk
        request.session["mfa_at"] = time.time()
        return JsonResponse({"status": "authenticated", "mfa_required": False})
    return JsonResponse({"status": "authenticated", "mfa_required": True})


@api("POST")
def sign_out(request):
    logout(request)
    return JsonResponse({"status": "signed_out"})


@api("POST")
def recover(request):
    email = email_value(body(request))
    limit("recovery-address", remote(request), maximum=20)
    limit("recovery-email", email, maximum=3)
    user = User.objects.filter(username=email, is_active=True).first()
    if user:
        code = default_token_generator.make_token(user)
        send_mail("Recover your Aegis account", f"Use this recovery code within one hour:\n\n{code}",
                  settings.DEFAULT_FROM_EMAIL, [email])
    return JsonResponse({"status": "recovery_requested"}, status=202)


@api("POST")
def recover_confirm(request):
    data = body(request)
    email = email_value(data)
    token = required_text(data, "token", 128)
    password = data.get("password")
    limit("recovery-confirm-address", remote(request), maximum=30)
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise APIError(422, "invalid_password")
    with transaction.atomic():
        user = User.objects.select_for_update().filter(username=email, is_active=True).first()
        if not user or not default_token_generator.check_token(user, token):
            raise APIError(422, "invalid_recovery")
        try:
            password_validation.validate_password(password, user)
        except ValidationError as exc:
            raise APIError(422, "invalid_password") from exc
        user.set_password(password)
        user.save(update_fields=("password",))
    logout(request)
    return JsonResponse({"status": "password_changed"})


@api("POST")
def factor_setup(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    limit("factor-setup", request.user.pk, maximum=5)
    data = body(request)
    password = data.get("password")
    if (not isinstance(password, str) or len(password) > 128 or
            not request.user.check_password(password)):
        raise APIError(403, "reauthentication_required")
    with transaction.atomic():
        factor, _ = Factor.objects.select_for_update().get_or_create(
            user=request.user, defaults={"seed": pyotp.random_base32()},
        )
        if factor.active:
            raise APIError(409, "factor_already_enrolled")
        uri = pyotp.TOTP(factor.seed).provisioning_uri(name=request.user.email, issuer_name="Aegis")
    return JsonResponse({"provisioning_uri": uri})


@api("POST")
def factor_confirm(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    limit("factor", request.user.pk, maximum=8)
    code = required_text(body(request), "code", 6)
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        raise APIError(422, "invalid_code")
    with transaction.atomic():
        factor = Factor.objects.select_for_update().filter(user=request.user).first()
        if not factor:
            raise APIError(409, "factor_setup_required")
        totp = pyotp.TOTP(factor.seed)
        current = int(time.time()) // totp.interval
        matching = next((step for step in (current, current - 1, current + 1)
                         if step > factor.last_step and
                         pyotp.utils.strings_equal(totp.generate_otp(step), code)), None)
        if matching is None:
            raise APIError(403, "invalid_code")
        new_codes = [] if factor.active else [token_urlsafe(20) for _ in range(10)]
        factor.active = True
        factor.last_step = matching
        factor.save(update_fields=("active", "last_step"))
        RecoveryCode.objects.bulk_create([
            RecoveryCode(factor=factor, digest=sha256(code.encode()).hexdigest()) for code in new_codes
        ])
    _step_up(request)
    response = {"status": "confirmed"}
    if new_codes:
        response["recovery_codes"] = new_codes
    return JsonResponse(response)


def _step_up(request):
    request.session.cycle_key()
    request.session["mfa_user"] = request.user.pk
    request.session["mfa_at"] = int(time.time())


@api("POST")
def factor_recovery(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    limit("factor", request.user.pk, maximum=8)
    code = required_text(body(request), "code", 64)
    hashed = sha256(code.encode()).hexdigest()
    with transaction.atomic():
        record = RecoveryCode.objects.select_for_update().filter(
            factor__user=request.user, factor__active=True, digest=hashed, used_at__isnull=True,
        ).first()
        if not record:
            raise APIError(403, "invalid_code")
        record.used_at = timezone.now()
        record.save(update_fields=("used_at",))
    _step_up(request)
    return JsonResponse({"status": "confirmed"})


@api("GET", "POST")
def workspaces(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    if request.method == "GET":
        result = Membership.objects.select_related("workspace").filter(
            user=request.user, workspace__active=True,
        ).order_by("workspace_id")[:100]
        if request.session.get("mfa_user") != request.user.pk:
            raise APIError(403, "mfa_required")
        return JsonResponse({"items": [
            {
                "workspace_id": m.workspace_id,
                "workspace__name": m.workspace.name,
                "workspace__personal": m.workspace.personal,
                "role": m.role,
                "capabilities": capabilities_for(m),
            }
            for m in result
        ]})
    if request.session.get("mfa_user") != request.user.pk:
        raise APIError(403, "mfa_required")
    limit("organization-create", request.user.pk, maximum=3, seconds=86400)
    name = required_text(body(request), "name", 80)
    with transaction.atomic():
        workspace = Workspace.objects.create(name=name)
        Membership.objects.create(workspace=workspace, user=request.user, role=Membership.OWNER)
        bind_workspace(workspace.pk, request.user.pk)
        Audit.objects.create(workspace=workspace, actor=request.user, object_id=workspace.pk, action="workspace_created")
    return JsonResponse({"id": workspace.pk, "name": workspace.name}, status=201)


@api("DELETE")
def remove_membership(request, workspace_id, membership_id):
    grant = member(request, workspace_id, write=True)
    recent_mfa(request)
    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        owner = Membership.objects.filter(pk=grant.pk, workspace=workspace, role=Membership.OWNER).first()
        if not owner:
            raise APIError(403, "forbidden")
        target = Membership.objects.filter(pk=membership_id, workspace=workspace).first()
        if not target:
            raise APIError(404, "not_found")
        if target.role == Membership.OWNER and Membership.objects.filter(
            workspace=workspace, role=Membership.OWNER, user__is_active=True,
        ).count() <= 1:
            raise APIError(409, "last_owner")
        Audit.objects.create(workspace=workspace, actor=request.user,
                             object_id=membership_id, action="membership_removed")
        ResearchGrant.objects.filter(membership=target).update(revoked=True)
        Import.objects.filter(
            dataset__workspace=workspace, membership_id_at_start=target.pk,
            status__in=("uploading", "queued", "inspecting", "processing", "inspection_pending"),
        ).update(status="cancelled", reason="grant_revoked")
        ResearchExecution.objects.filter(
            workspace=workspace, membership_id=target.pk, status__in=("queued", "running"),
        ).update(status="cancelled", reason="grant_revoked")
        DownloadTicket.objects.filter(
            workspace=workspace, user_id=target.user_id, redeemed_at__isnull=True,
        ).update(expires_at=timezone.now())
        target.delete()
    return JsonResponse({"status": "removed"})


@api("POST")
def change_role(request, workspace_id, membership_id):
    grant = member(request, workspace_id, write=True)
    recent_mfa(request)
    new_role = body(request).get("role")
    if new_role not in (Membership.OWNER, Membership.MANAGER, Membership.VIEWER):
        raise APIError(422, "invalid_role")
    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        if not Membership.objects.filter(pk=grant.pk, workspace=workspace, role=Membership.OWNER).exists():
            raise APIError(403, "forbidden")
        target = Membership.objects.select_for_update().filter(pk=membership_id, workspace=workspace).first()
        if not target:
            raise APIError(404, "not_found")
        if (target.role == Membership.OWNER and new_role != Membership.OWNER and
                Membership.objects.filter(workspace=workspace, role=Membership.OWNER, user__is_active=True).count() <= 1):
            raise APIError(409, "last_owner")
        if target.role != new_role:
            target.role = new_role
            target.save(update_fields=("role",))
            Audit.objects.create(workspace=workspace, actor=request.user,
                                 object_id=target.pk, action="membership_role_changed")
    return JsonResponse({"id": target.pk, "role": target.role})


@api("POST")
def create_grant(request, workspace_id):
    grant = member(request, workspace_id, write=True)
    recent_mfa(request)
    if grant.role != Membership.OWNER:
        raise APIError(403, "forbidden")
    data = body(request)
    try:
        target_id = UUID(data.get("membership_id"))
    except (ValueError, TypeError, AttributeError) as exc:
        raise APIError(422, "invalid_membership") from exc
    dataset_id = data.get("dataset_id")
    if dataset_id is not None:
        try:
            dataset_id = UUID(dataset_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise APIError(422, "invalid_dataset") from exc
    expires_hours = data.get("expires_hours")
    expires_at = None
    if expires_hours is not None:
        if type(expires_hours) is not int or not 1 <= expires_hours <= 720:
            raise APIError(422, "invalid_expiry")
        expires_at = timezone.now() + timedelta(hours=expires_hours)
    can_q = bool(data.get("can_quality", False))
    can_r = bool(data.get("can_research", False))
    can_e = bool(data.get("can_export", False))
    if not (can_q or can_r or can_e):
        raise APIError(422, "grant_capability_required")

    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        target = Membership.objects.filter(pk=target_id, workspace=workspace, user__is_active=True).first()
        if not target:
            raise APIError(404, "not_found")
        if dataset_id is not None and not Dataset.objects.filter(
            pk=dataset_id, workspace=workspace, deleted=False,
        ).exists():
            raise APIError(404, "not_found")
        created = ResearchGrant.objects.create(
            workspace=workspace, membership=target, user_id=target.user_id,
            dataset_id=dataset_id, can_quality=can_q, can_research=can_r, can_export=can_e,
            expires_at=expires_at, granted_by=request.user,
        )
        Audit.objects.create(workspace=workspace, actor=request.user,
                             object_id=created.pk, action="research_grant_created")
    return JsonResponse({"id": created.pk, "membership_id": target.pk}, status=201)


@api("POST")
def revoke_grant(request, workspace_id, grant_id):
    grant = member(request, workspace_id, write=True)
    recent_mfa(request)
    if grant.role != Membership.OWNER:
        raise APIError(403, "forbidden")
    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        target = ResearchGrant.objects.select_for_update().filter(
            pk=grant_id, workspace=workspace,
        ).first()
        if not target:
            raise APIError(404, "not_found")
        target.revoked = True
        target.save(update_fields=("revoked",))
        ResearchExecution.objects.filter(
            workspace=workspace, membership_id=target.membership_id, status__in=("queued", "running"),
        ).update(status="cancelled", reason="grant_revoked")
        DownloadTicket.objects.filter(
            workspace=workspace, user_id=target.user_id, redeemed_at__isnull=True,
        ).update(expires_at=timezone.now())
        Audit.objects.create(workspace=workspace, actor=request.user,
                             object_id=target.pk, action="research_grant_revoked")
    return JsonResponse({"id": target.pk, "revoked": True})


@api("POST")
def invite(request, workspace_id):
    grant = member(request, workspace_id, write=True)
    data = body(request)
    email = email_value(data)
    role = data.get("role")
    if role not in (Membership.MANAGER, Membership.VIEWER):
        raise APIError(422, "invalid_role")
    limit("membership-invite", request.user.pk, maximum=20, seconds=86400)
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        if not Membership.objects.filter(pk=grant.pk, role=Membership.OWNER, workspace__personal=False).exists():
            raise APIError(403, "forbidden")
        invitation = Invitation.objects.create(
            workspace_id=workspace_id, inviter=request.user, recipient=email, role=role,
            expires_at=timezone.now() + timedelta(hours=72),
        )
        token = signing.dumps(str(invitation.pk), salt=INVITE_SALT)
        Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                             object_id=invitation.pk, action="membership_invited")
        transaction.on_commit(lambda: send_mail(
            "Aegis invitation", f"Use this invitation code after signing in with MFA:\n\n{token}",
            settings.DEFAULT_FROM_EMAIL, [email],
        ), robust=True)
    return JsonResponse({"id": invitation.pk, "status": "pending"}, status=202)


@api("POST")
def accept_invite(request):
    if not request.user.is_authenticated:
        raise APIError(401, "authentication_required")
    if request.session.get("mfa_user") != request.user.pk:
        raise APIError(403, "mfa_required")
    token = required_text(body(request), "token", 1024)
    try:
        invite_id = signing.loads(token, salt=INVITE_SALT, max_age=72 * 3600)
    except signing.BadSignature as exc:
        raise APIError(404, "not_found") from exc
    invited = Invitation.objects.filter(pk=invite_id, recipient=request.user.email).first()
    if not invited:
        raise APIError(404, "not_found")
    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=invited.workspace_id)
        invited.refresh_from_db()
        if (not workspace.active or invited.status != "pending" or invited.expires_at <= timezone.now() or
                not Membership.objects.filter(workspace=workspace, user_id=invited.inviter_id,
                                              user__is_active=True, role=Membership.OWNER).exists()):
            raise APIError(410, "invitation_closed")
        _, created = Membership.objects.get_or_create(
            workspace=workspace, user=request.user, defaults={"role": invited.role},
        )
        invited.status = "accepted"
        invited.save(update_fields=("status",))
        bind_workspace(workspace.pk, request.user.pk)
        Audit.objects.create(workspace=workspace, actor=request.user, object_id=invited.pk,
                             action="membership_accepted")
    return JsonResponse({"workspace_id": workspace.pk, "membership_created": created})


@api("POST")
def revoke_invite(request, workspace_id, invitation_id):
    grant = member(request, workspace_id, write=True)
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        if not Membership.objects.filter(pk=grant.pk, role=Membership.OWNER).exists():
            raise APIError(403, "forbidden")
        invitation = Invitation.objects.filter(workspace_id=workspace_id, pk=invitation_id).first()
        if not invitation:
            raise APIError(404, "not_found")
        if invitation.status == "accepted":
            raise APIError(409, "invitation_accepted")
        invitation.status = "revoked"
        invitation.save(update_fields=("status",))
        Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=invitation.pk,
                             action="invitation_revoked")
    return JsonResponse({"status": "revoked"})
