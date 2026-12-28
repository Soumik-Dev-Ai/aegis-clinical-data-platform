"""Approved methodology report serialization with formula-injection protection."""
import csv
import io

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(value) -> str:
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def build_report_document(report, *, release=None) -> dict:
    """Build an allowlisted report object from an approved ReleaseDecision only."""
    release = release or report.release
    execution = report.execution
    snapshot = execution.snapshot
    revision = execution.revision
    base = {
        "report_id": str(report.pk),
        "execution_id": str(execution.pk),
        "snapshot_id": str(snapshot.pk),
        "dataset_id": str(snapshot.dataset_id),
        "revision_id": str(revision.pk),
        "profile": execution.profile,
        "ruleset": snapshot.ruleset,
        "dictionary_digest": snapshot.dictionary_digest,
        "verification_status": execution.verification_status,
        "question_summary": revision.summary,
        "definition": revision.definition,
        "created_at": report.created_at.isoformat(),
        "limitations": [
            "Synthetic dataset evaluation only; counts do not establish causal treatment effects.",
            "Prescriptions reflect recorded orders rather than verified consumption.",
        ],
    }
    if release.status != "approved":
        base["release"] = {"status": "suppressed", "message": release.payload.get("message", "")}
    else:
        base["release"] = {
            "status": "approved",
            "count": release.approved_count,
            "history_generation": release.history_generation,
            "floor": release.floor,
        }
    return base


def render_report_csv(doc: dict) -> bytes:
    """Render an approved report as formula-safe CSV; never emit suppressed numbers."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["field", "value"])
    rows = [
        ("report_id", doc["report_id"]),
        ("execution_id", doc["execution_id"]),
        ("snapshot_id", doc["snapshot_id"]),
        ("profile", doc["profile"]),
        ("ruleset", doc["ruleset"]),
        ("dictionary_digest", doc["dictionary_digest"]),
        ("verification_status", doc["verification_status"]),
        ("question_summary", doc["question_summary"]),
        ("release_status", doc["release"]["status"]),
    ]
    if doc["release"]["status"] == "approved":
        rows.append(("distinct_patients", str(doc["release"]["count"])))
    else:
        rows.append(("message", doc["release"]["message"]))
    for k, v in rows:
        writer.writerow([safe_cell(k), safe_cell(v)])
    return buf.getvalue().encode("utf-8")
