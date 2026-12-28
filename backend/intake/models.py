import uuid

from django.conf import settings
from django.db import models


class Workspace(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80)
    personal = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    disclosure_floor = models.PositiveIntegerField(default=10)


class Membership(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    OWNER = "owner"
    MANAGER = "data_manager"
    VIEWER = "reviewer"
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=16, choices=[
        (OWNER, "Owner"), (MANAGER, "Data manager"), (VIEWER, "Reviewer"),
    ])
    generation = models.PositiveBigIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace", "user"], name="one_membership")]


class Factor(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    seed = models.CharField(max_length=64)
    active = models.BooleanField(default=False)
    last_step = models.BigIntegerField(default=-1)


class RecoveryCode(models.Model):
    factor = models.ForeignKey(Factor, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    used_at = models.DateTimeField(null=True)


class Throttle(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveIntegerField(default=0)


class Invitation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    inviter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    recipient = models.EmailField(max_length=150)
    role = models.CharField(max_length=16)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=16, default="pending")


class Dataset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    name = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)
    deleted = models.BooleanField(default=False)
    archived = models.BooleanField(default=False)
    active_snapshot = models.ForeignKey(
        "Snapshot", null=True, on_delete=models.SET_NULL, related_name="+",
    )
    history_generation = models.PositiveBigIntegerField(default=1)


class Import(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT)
    importer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    membership_generation = models.PositiveBigIntegerField()
    membership_id_at_start = models.UUIDField()
    manifest = models.JSONField()
    declaration = models.JSONField()
    status = models.CharField(max_length=24, default="uploading", db_index=True)
    reason = models.CharField(max_length=64, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    attempt = models.PositiveSmallIntegerField(default=0)
    lease = models.UUIDField(null=True)
    lease_until = models.DateTimeField(null=True)
    inspect_evidence = models.JSONField(default=dict)
    report = models.JSONField(default=dict)
    candidate = models.CharField(max_length=64, blank=True)
    cleanup_done = models.BooleanField(default=False)
    request_key = models.CharField(max_length=64, null=True, unique=True)
    request_digest = models.CharField(max_length=64, blank=True)

    class Meta:
        indexes = [models.Index(fields=["status", "created_at"])]


class Part(models.Model):
    upload = models.ForeignKey(Import, on_delete=models.CASCADE)
    role = models.CharField(max_length=24)
    number = models.PositiveIntegerField()
    digest = models.CharField(max_length=64)
    length = models.PositiveIntegerField()
    blob = models.UUIDField(default=uuid.uuid4, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["upload", "role", "number"], name="one_part")]


class Audit(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    object_id = models.UUIDField()
    action = models.CharField(max_length=40)
    at = models.DateTimeField(auto_now_add=True)


class TerminologyPackage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    name = models.CharField(max_length=80)
    version = models.CharField(max_length=40)
    digest = models.CharField(max_length=64)
    rules = models.JSONField()
    status = models.CharField(max_length=16, default="proposed")
    proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True)
    expires_at = models.DateTimeField(null=True)
    revoked_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace", "digest"], name="one_term_pkg")]


class Snapshot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT)
    source_import = models.ForeignKey(Import, on_delete=models.PROTECT)
    previous = models.ForeignKey("self", null=True, on_delete=models.PROTECT)
    profile = models.CharField(max_length=24, default="ordinary")
    status = models.CharField(max_length=24, default="staging", db_index=True)
    reason = models.CharField(max_length=64, blank=True)
    expected_previous_id = models.UUIDField(null=True)
    artifact_sha256 = models.CharField(max_length=64)
    ruleset = models.CharField(max_length=32)
    bindings_digest = models.CharField(max_length=64)
    dictionary_digest = models.CharField(max_length=64)
    coverage = models.JSONField(default=dict)
    capabilities = models.JSONField(default=dict)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    membership_id = models.UUIDField()
    membership_generation = models.PositiveBigIntegerField()
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+",
    )
    published_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class SnapshotPatient(models.Model):
    snapshot = models.ForeignKey(Snapshot, on_delete=models.CASCADE)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    person = models.BinaryField(max_length=32)
    death_day = models.IntegerField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["snapshot", "person"], name="one_snapshot_patient")]


class SnapshotEvent(models.Model):
    snapshot = models.ForeignKey(Snapshot, on_delete=models.CASCADE)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    role = models.CharField(max_length=24)
    ordinal = models.PositiveIntegerField()
    person = models.BinaryField(max_length=32)
    start_day = models.IntegerField()
    stop_day = models.IntegerField(null=True)
    code = models.CharField(max_length=64)
    value_text = models.CharField(max_length=42, blank=True)
    value_num = models.DecimalField(max_digits=38, decimal_places=18, null=True)
    units = models.CharField(max_length=32, blank=True)
    age = models.SmallIntegerField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["snapshot", "role", "ordinal"], name="one_snapshot_event"),
        ]
        indexes = [
            models.Index(fields=["snapshot", "role", "code", "person", "start_day"], name="snap_evt_lookup"),
        ]


class SnapshotEvidenceGap(models.Model):
    snapshot = models.ForeignKey(Snapshot, on_delete=models.CASCADE)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    role = models.CharField(max_length=24)
    ordinal = models.PositiveIntegerField()
    person = models.BinaryField(max_length=32, null=True)
    code = models.CharField(max_length=64, blank=True)
    reason = models.CharField(max_length=32)

    class Meta:
        indexes = [models.Index(fields=["snapshot", "role", "reason"], name="snap_gap_lookup")]


class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    name = models.CharField(max_length=120)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class QuestionRevision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    question = models.ForeignKey(Question, null=True, on_delete=models.CASCADE)
    parent = models.ForeignKey("self", null=True, on_delete=models.PROTECT)
    revision_number = models.PositiveIntegerField(default=1)
    semantic_hash = models.CharField(max_length=64, db_index=True)
    definition = models.JSONField()
    summary = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class ResearchExecution(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    snapshot = models.ForeignKey(Snapshot, on_delete=models.PROTECT)
    revision = models.ForeignKey(QuestionRevision, on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    membership_id = models.UUIDField()
    membership_generation = models.PositiveBigIntegerField()
    profile = models.CharField(max_length=24, default="ordinary")
    status = models.CharField(max_length=24, default="queued", db_index=True)
    reason = models.CharField(max_length=64, blank=True)
    request_key = models.CharField(max_length=64, null=True, unique=True)
    request_digest = models.CharField(max_length=64, blank=True)
    attempt = models.PositiveSmallIntegerField(default=0)
    lease = models.UUIDField(null=True)
    lease_until = models.DateTimeField(null=True)
    elapsed_ms = models.PositiveIntegerField(null=True)
    private_count = models.IntegerField(null=True)
    cohort_blob = models.BinaryField(default=b"")
    verification_status = models.CharField(max_length=32, default="unverified")
    result_payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        indexes = [
            models.Index(fields=["workspace", "snapshot", "status", "created_at"], name="exec_cost_idx"),
        ]


class ReleaseDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT)
    execution = models.ForeignKey(ResearchExecution, on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    history_generation = models.PositiveBigIntegerField()
    floor = models.PositiveIntegerField()
    status = models.CharField(max_length=24)
    approved_count = models.IntegerField(null=True)
    cohort_blob = models.BinaryField(default=b"")
    source_digest = models.CharField(max_length=64, db_index=True, default="")
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)


class Report(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    execution = models.ForeignKey(ResearchExecution, on_delete=models.PROTECT)
    release = models.ForeignKey(ReleaseDecision, on_delete=models.PROTECT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class DownloadTicket(models.Model):
    session_digest = models.CharField(max_length=64, default="")
    file_format = models.CharField(max_length=16, default="csv")
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    report = models.ForeignKey(Report, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    membership_generation = models.PositiveBigIntegerField()
    expires_at = models.DateTimeField()
    redeemed_at = models.DateTimeField(null=True)


class ResearchGrant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT)
    membership = models.ForeignKey(Membership, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    dataset = models.ForeignKey(Dataset, null=True, on_delete=models.CASCADE)
    can_quality = models.BooleanField(default=False)
    can_research = models.BooleanField(default=False)
    can_export = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True)
    revoked = models.BooleanField(default=False)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
