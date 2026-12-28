from django.http import JsonResponse
from django.urls import path

from intake import accounts, study, transfers

API = "api/v1/"
WORKSPACE = API + "workspaces/<uuid:workspace_id>/"
UPLOAD = WORKSPACE + "uploads/<uuid:upload_id>/"


def health(request):
    return JsonResponse({"status": "alive"})


def ready(request):
    from pathlib import Path
    from django.conf import settings
    from intake.management.commands.intake_check import database_ready, storage_ready

    if database_ready("web") and storage_ready(Path(settings.AEGIS_STORAGE)):
        return JsonResponse({"status": "ready"})
    return JsonResponse({"status": "unavailable"}, status=503)


urlpatterns = [
    path(API + "health", health),
    path(API + "ready", ready),
    path(API + "session", accounts.session),
    path(API + "account", accounts.account),
    path(API + "account/password", accounts.change_password),
    path(API + "invitations/inspect", accounts.inspect_invite),
    path(WORKSPACE + "settings", accounts.workspace_settings),
    path(WORKSPACE + "uploads/capabilities", transfers.capabilities),
    path(API + "auth/signup", accounts.signup),
    path(API + "auth/verify", accounts.verify),
    path(API + "auth/login", accounts.sign_in),
    path(API + "auth/logout", accounts.sign_out),
    path(API + "auth/recover", accounts.recover),
    path(API + "auth/recover/confirm", accounts.recover_confirm),
    path(API + "auth/mfa/setup", accounts.factor_setup),
    path(API + "auth/mfa/confirm", accounts.factor_confirm),
    path(API + "auth/mfa/recovery", accounts.factor_recovery),
    path(API + "workspaces", accounts.workspaces),
    path(API + "invitations/accept", accounts.accept_invite),
    path(WORKSPACE + "invitations", accounts.invite),
    path(WORKSPACE + "invitations/<uuid:invitation_id>/revoke", accounts.revoke_invite),
    path(WORKSPACE + "members/<uuid:membership_id>", accounts.remove_membership),
    path(WORKSPACE + "members/<uuid:membership_id>/role", accounts.change_role),
    path(WORKSPACE + "grants", accounts.create_grant),
    path(WORKSPACE + "grants/<uuid:grant_id>/revoke", accounts.revoke_grant),
    path(WORKSPACE + "uploads", transfers.create_upload),
    path(UPLOAD.rstrip("/"), transfers.upload_status),
    path(UPLOAD + "parts/authorize", transfers.authorize_part),
    path(UPLOAD + "parts", transfers.accept_part),
    path(UPLOAD + "complete", transfers.complete_upload),
    path(UPLOAD + "cancel", transfers.cancel_upload),
    path(UPLOAD + "retry", transfers.retry_upload),
    path(WORKSPACE + "datasets", transfers.datasets),
    path(WORKSPACE + "datasets/<uuid:dataset_id>", transfers.dataset),
    path(WORKSPACE + "datasets/<uuid:dataset_id>/archive", transfers.archive_dataset),
    path(WORKSPACE + "datasets/<uuid:dataset_id>/restore", transfers.restore_dataset),
    path(WORKSPACE + "runs/<uuid:upload_id>/quality", transfers.quality),
    path(WORKSPACE + "runs/<uuid:upload_id>/summary", transfers.quality_summary),
    path(WORKSPACE + "runs/<uuid:upload_id>/baseline", transfers.approve_baseline),
    path(WORKSPACE + "runs/<uuid:upload_id>/publish", study.publish_run),
    path(WORKSPACE + "terminology", study.terminology_list),
    path(WORKSPACE + "terminology/<uuid:package_id>/approve", study.approve_terminology),
    path(WORKSPACE + "terminology/<uuid:package_id>/revoke", study.revoke_terminology),
    path(WORKSPACE + "snapshots", study.snapshots),
    path(WORKSPACE + "snapshots/<uuid:snapshot_id>", study.snapshot_detail),
    path(WORKSPACE + "snapshots/<uuid:snapshot_id>/withdraw", study.withdraw_snapshot),
    path(WORKSPACE + "snapshots/<uuid:snapshot_id>/concepts", study.concepts),
    path(WORKSPACE + "research/validate", study.validate_question),
    path(WORKSPACE + "research", study.questions),
    path(WORKSPACE + "research/<uuid:question_id>", study.question_versions),
    path(WORKSPACE + "research/<uuid:question_id>/versions", study.question_versions),
    path(WORKSPACE + "research/<uuid:revision_id>/execute", study.execute_revision),
    path(WORKSPACE + "query/count", study.query_count),
    path(WORKSPACE + "executions/<uuid:execution_id>", study.execution_detail),
    path(WORKSPACE + "executions/<uuid:execution_id>/result", study.execution_result),
    path(WORKSPACE + "executions/<uuid:execution_id>/cancel", study.cancel_execution),
    path(WORKSPACE + "runs", study.runs),
    path(WORKSPACE + "chat", study.chat_assistant),
    path(WORKSPACE + "reports", study.reports),
    path(WORKSPACE + "reports/<uuid:report_id>", study.report_detail),
    path(WORKSPACE + "reports/<uuid:report_id>/tickets", study.create_download_ticket),
    path(WORKSPACE + "downloads", study.redeem_download),
]
