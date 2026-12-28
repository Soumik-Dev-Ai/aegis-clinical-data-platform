-- Apply as the migration owner after Django migrations.
-- Provision aegis_web and aegis_worker as NOLOGIN group roles first.
-- Login roles should inherit exactly one group and must not own the tables.
BEGIN;

GRANT SELECT ON django_migrations TO aegis_web, aegis_worker;
GRANT SELECT, INSERT, UPDATE ON auth_user, django_session, intake_throttle,
    intake_factor, intake_recoverycode, intake_workspace, intake_membership, intake_invitation TO aegis_web;
GRANT DELETE ON django_session, intake_membership TO aegis_web;
GRANT SELECT, INSERT, UPDATE ON intake_dataset, intake_import, intake_part TO aegis_web;
GRANT SELECT, INSERT, UPDATE ON intake_terminologypackage, intake_snapshot, intake_question,
    intake_questionrevision, intake_researchexecution, intake_releasedecision, intake_report,
    intake_downloadticket, intake_researchgrant TO aegis_web;
GRANT SELECT ON intake_snapshotpatient, intake_snapshotevent, intake_snapshotevidencegap TO aegis_web;
GRANT SELECT, INSERT ON intake_audit TO aegis_web;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aegis_web;

GRANT SELECT ON auth_user, intake_membership, intake_researchgrant TO aegis_worker;
GRANT SELECT, UPDATE ON intake_workspace, intake_dataset, intake_import TO aegis_worker;
GRANT SELECT, DELETE ON intake_part, intake_throttle TO aegis_worker;
GRANT SELECT ON intake_terminologypackage, intake_question, intake_questionrevision TO aegis_worker;
GRANT SELECT, INSERT, UPDATE ON intake_snapshot, intake_snapshotpatient, intake_snapshotevent,
    intake_snapshotevidencegap, intake_researchexecution, intake_releasedecision TO aegis_worker;
GRANT INSERT ON intake_audit TO aegis_worker;
GRANT SELECT (id) ON intake_audit TO aegis_worker;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO aegis_worker;

ALTER TABLE intake_dataset ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_import ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_part ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_terminologypackage ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_snapshot ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_snapshotpatient ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_snapshotevent ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_snapshotevidencegap ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_question ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_questionrevision ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_researchexecution ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_releasedecision ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_report ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_downloadticket ENABLE ROW LEVEL SECURITY;
ALTER TABLE intake_researchgrant ENABLE ROW LEVEL SECURITY;

CREATE POLICY web_dataset ON intake_dataset TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_dataset.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_import ON intake_import TO aegis_web
    USING (EXISTS (SELECT 1 FROM intake_dataset WHERE id = dataset_id));
CREATE POLICY web_part ON intake_part TO aegis_web
    USING (EXISTS (SELECT 1 FROM intake_import WHERE id = upload_id));
CREATE POLICY web_audit ON intake_audit TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_audit.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_terminology ON intake_terminologypackage TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_terminologypackage.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_snapshot ON intake_snapshot TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_snapshot.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_snapshotpatient ON intake_snapshotpatient TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_snapshotpatient.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_snapshotevent ON intake_snapshotevent TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_snapshotevent.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_snapshotevidencegap ON intake_snapshotevidencegap TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_snapshotevidencegap.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_question ON intake_question TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_question.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_questionrevision ON intake_questionrevision TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_questionrevision.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_researchexecution ON intake_researchexecution TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_researchexecution.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_releasedecision ON intake_releasedecision TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_releasedecision.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_report ON intake_report TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_report.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_downloadticket ON intake_downloadticket TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_downloadticket.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );
CREATE POLICY web_researchgrant ON intake_researchgrant TO aegis_web
    USING (
        workspace_id = nullif(current_setting('aegis.workspace', true), '')::uuid
        AND EXISTS (
            SELECT 1 FROM intake_membership AS membership
            WHERE membership.workspace_id = intake_researchgrant.workspace_id
              AND membership.user_id = nullif(current_setting('aegis.user', true), '')::bigint
        )
    );

CREATE POLICY worker_dataset ON intake_dataset TO aegis_worker USING (true);
CREATE POLICY worker_researchgrant ON intake_researchgrant TO aegis_worker USING (true);
CREATE POLICY worker_import ON intake_import TO aegis_worker USING (true);
CREATE POLICY worker_part ON intake_part TO aegis_worker USING (true);
CREATE POLICY worker_terminology ON intake_terminologypackage TO aegis_worker USING (true);
CREATE POLICY worker_snapshot ON intake_snapshot TO aegis_worker USING (true);
CREATE POLICY worker_snapshotpatient ON intake_snapshotpatient TO aegis_worker USING (true);
CREATE POLICY worker_snapshotevent ON intake_snapshotevent TO aegis_worker USING (true);
CREATE POLICY worker_snapshotevidencegap ON intake_snapshotevidencegap TO aegis_worker USING (true);
CREATE POLICY worker_question ON intake_question TO aegis_worker USING (true);
CREATE POLICY worker_questionrevision ON intake_questionrevision TO aegis_worker USING (true);
CREATE POLICY worker_researchexecution ON intake_researchexecution TO aegis_worker USING (true);
CREATE POLICY worker_releasedecision ON intake_releasedecision TO aegis_worker USING (true);
-- Django uses INSERT ... RETURNING id. Only the id column has SELECT privilege.
CREATE POLICY worker_audit_insert ON intake_audit FOR INSERT TO aegis_worker WITH CHECK (true);
CREATE POLICY worker_audit_id ON intake_audit FOR SELECT TO aegis_worker USING (true);

COMMIT;
