"""Intake quality decisions on exact integer ratios and approved local bindings."""
from hashlib import sha256
import json
from pathlib import Path
import re

from .contracts import IntakeError

CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,63}")


def load_bindings(file, checksum):
    """The server operator pins the reviewed file digest outside the upload."""
    if not file and not checksum:
        return {}
    try:
        path = Path(file)
        if path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError
        content = path.read_bytes()
        if sha256(content).hexdigest() != checksum:
            raise ValueError
        rules = json.loads(content)
        if not isinstance(rules, dict) or not set(rules) <= {
            "numeric", "categorical", "boolean", "ordinal", "medications", "scales",
        }:
            raise ValueError
        numeric = rules.get("numeric", {})
        categorical = rules.get("categorical", {})
        medications = rules.get("medications", {})
        boolean = rules.get("boolean", {})
        ordinal = rules.get("ordinal", {})
        scales = rules.get("scales", {})
        for group in (numeric, categorical, boolean, ordinal, scales, medications):
            if not isinstance(group, dict) or any(not CODE.fullmatch(key) for key in group):
                raise ValueError
        all_codes = [code for group in (numeric, categorical, ordinal, boolean) for code in group]
        if "4548-4" in all_codes or len(set(all_codes)) != len(all_codes):
            raise ValueError
        for aliases in numeric.values():
            if not isinstance(aliases, list) or not aliases or not all(
                isinstance(value, str) and 0 < len(value) <= 32 for value in aliases
            ):
                raise ValueError
        for code, factors in scales.items():
            if code not in numeric or not isinstance(factors, dict):
                raise ValueError
            for unit, factor in factors.items():
                if (unit in numeric[code] or not unit.strip() or len(unit) > 32 or not isinstance(factor, str)
                        or not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,18})?", factor)
                        or not any(c in "123456789" for c in factor)):
                    raise ValueError
        for code, choices in {**categorical, **boolean, **ordinal}.items():
            if not isinstance(choices, dict) or not choices or not all(
                key.strip() and isinstance(value, str) and len(value) <= 42 and CODE.fullmatch(value)
                for key, value in choices.items()
            ):
                raise ValueError
            if code in boolean and set(choices.values()) != {"true", "false"}:
                raise ValueError
            if code in ordinal and any(not re.fullmatch(r"0|[1-9][0-9]{0,8}", v) for v in choices.values()):
                raise ValueError
        for labels in medications.values():
            if not isinstance(labels, list) or not all(isinstance(label, str) for label in labels):
                raise ValueError
        return rules
    except (ValueError, TypeError, RecursionError, OSError) as exc:
        raise IntakeError("binding_configuration", retryable=True) from exc


def _increased(numerator, denominator, prior, prior_total, points):
    if min(denominator, prior_total) < 100:
        return False
    return 100 * (numerator * prior_total - prior * denominator) >= points * denominator * prior_total


def review(report, prior=None):
    """Require a compatible reviewed baseline. Absolute limits always apply."""
    compatible = prior and all(prior.get(key) == report[key] for key in (
        "ruleset", "bindings", "profile",
    ))
    findings = []
    for role, totals in report["files"].items():
        metrics = report["source_metrics"][role]
        rows = metrics["rows"]
        if not rows:
            findings.append(f"{role}:empty")
        if totals["held"]:
            findings.append(f"{role}:held")
        if metrics["instruction_like_text"]:
            findings.append(f"{role}:text_review")
        old = prior["source_metrics"].get(role, {}) if compatible else {}
        before = old.get("rows", 0)
        if before >= 100 and 2 * abs(rows - before) >= before:
            findings.append(f"{role}:volume")

        def assess(name, value, previous, absolute, increase, total=rows, earlier=before):
            if total and 100 * value >= absolute * total:
                findings.append(f"{role}:{name}")
            elif _increased(value, total, previous, earlier, increase):
                findings.append(f"{role}:drift:{name}")

        assess("duplicates", totals["duplicate"], prior["files"][role]["duplicate"] if old else 0, 10, 5)
        assess("unlinked", metrics["unlinked"], old.get("unlinked", 0), 2, 1)
        for field, missing in metrics["missing"].items():
            assess(f"missing:{field}", missing, old.get("missing", {}).get(field, 0), 5, 3,
                   metrics.get("applicable", {}).get(field, rows), old.get("applicable", {}).get(field, before))
        if "unknown_products" in metrics:
            assess("mapping", metrics["unknown_products"], old.get("unknown_products", 0), 5, 2)
        for code, group in metrics.get("numeric_units", {}).items():
            prior_group = old.get("numeric_units", {}).get(code, {})
            assess(f"units:{code}", group["invalid"], prior_group.get("invalid", 0), 5, 2,
                   group["rows"], prior_group.get("rows", 0))
    return findings


EXPLANATIONS: dict[str, tuple[str, str, str]] = {
    "OBS-SOURCE": ("quality", "The observation was recorded, but its result cannot be compared yet.",
                   "Request a reviewed measurement or value mapping before comparing results."),
    "LABEL-001": ("quality", "The description disagrees with the approved code.",
                  "Review the code and source description together."),
    "DT-003": ("quality", "The recorded dates disagree.", "Check the source dates before using the event."),
    "DT-004": ("quality", "The event starts after the recorded death date.",
               "Review the event, patient link and death date. Do not assume which field is incorrect."),
    "END-REVERSED": ("quality", "The end date precedes the start date.",
                     "Verify both dates. The recorded duration is unreliable."),
    "END-INVALID": ("quality", "The end date could not be read.", "Check the original date format."),
    "inventory_reconciliation": ("quality", "The inventory does not match the scanned record count.",
                                 "Stop this import and request an integrity review."),
    "headers": ("structure", "Required CSV headers are missing or mismatched.", "Match canonical headers for all four files and upload a new version."),
    "column_count": ("structure", "A CSV row has an unexpected number of columns.", "Fix quoting or extra delimiters and upload a new version."),
    "csv_structure": ("structure", "Malformed UTF-8, quoting, or truncated CSV record.", "Re-export clean UTF-8 CSVs with balanced quotes and retry."),
    "record_size": ("limits", "A CSV record exceeds the configured byte limit.", "Remove oversized fields or split non-clinical text."),
    "field_limit": ("limits", "A single CSV field exceeds the maximum length.", "Check for missing line breaks or unclosed quotes."),
    "row_limit": ("limits", "The file exceeds the configured row ceiling.", "Verify input scope or request an updated limit."),
    "archive_layout": ("archive", "ZIP archive does not contain exactly the four required CSVs.", "Package patients.csv, conditions.csv, medications.csv, and observations.csv in one flat directory."),
    "archive_format": ("archive", "Unsupported or encrypted ZIP compression format.", "Create a standard unencrypted Deflate ZIP archive."),
    "archive_expansion": ("archive", "Archive expands beyond the permitted size ratio or limit.", "Check for redundant files or compression bombs."),
    "transfer_size": ("transfer", "Upload exceeds the maximum permitted byte size.", "Remove extra files and verify declared sizes."),
    "object_integrity": ("transfer", "Assembled bytes do not match the declared SHA-256 digest.", "Re-upload the affected file part and retry completion."),
    "incomplete_transfer": ("transfer", "One or more file parts are missing on the server.", "Resume the transfer and send only the missing part numbers."),
    "threat_detected": ("inspection", "The isolated malware scanner blocked the upload.", "Quarantine the source file; do not attempt to bypass scanning."),
    "scanner_version": ("inspection", "The configured scanner version does not meet the patch policy.", "Update the inspection image to a supported ClamAV release."),
    "scanner_freshness": ("inspection", "Malware signatures are missing or stale.", "Run FreshClam in the trusted updater and retry."),
    "inspection_incomplete": ("inspection", "Inspection could not finish within safety checks.", "Retry once scanner health is confirmed; inspect operator logs."),
    "inspection_timeout": ("inspection", "Inspection exceeded its wall-clock deadline.", "Verify worker load and retry."),
    "inspection_unavailable": ("inspection", "The isolated inspection service is unavailable.", "Confirm Docker/scanner readiness via intake_check --role worker."),
    "storage_capacity": ("storage", "Insufficient free private storage for this reservation.", "Free disk space on AEGIS_STORAGE and retry."),
    "storage_unavailable": ("storage", "Private storage could not be read or written.", "Check AEGIS_STORAGE mount and permissions."),
    "binding_configuration": ("configuration", "Operator binding configuration failed verification.", "Confirm AEGIS_BINDINGS and AEGIS_BINDINGS_SHA256."),
    "terminology_configuration": ("configuration", "Operator terminology configuration failed verification.", "Confirm AEGIS_TERMINOLOGY and AEGIS_TERMINOLOGY_SHA256."),
    "upload_cancelled": ("transfer", "This upload was cancelled before completion.", "Start a new version upload if still needed."),
    "upload_expired": ("transfer", "The 24-hour upload reservation expired.", "Create a fresh upload reservation."),
    "worker_lease_expired": ("processing", "The worker lease expired before completion.", "Retry the job once a healthy worker is running."),
    "operator_review_required": ("inspection", "Maximum inspection retries were exhausted.", "Inspect worker diagnostics before submitting a fresh run."),
    "dataset_deleted": ("lifecycle", "The dataset was deleted.", "Create a new dataset if authorized."),
}


def explain_failure(reason: str, status: str) -> dict:
    """Return a local, privacy-safe explanation with no model calls or patient rows."""
    if reason in EXPLANATIONS:
        stage, summary, next_step = EXPLANATIONS[reason]
        return {"stage": stage, "reason": reason, "summary": summary, "next_step": next_step}
    if status == "review_required":
        return {
            "stage": "quality", "reason": "review_required",
            "summary": "Quality review holds or drift thresholds were triggered.",
            "next_step": "Inspect aggregate findings; submit corrected input or reviewed rules as a new version.",
        }
    if status in ("candidate", "baseline"):
        return {
            "stage": "quality", "reason": status,
            "summary": "Candidate passed structural and quality checks.",
            "next_step": "Request baseline approval (independent reviewer) or publication.",
        }
    return {
        "stage": "unknown", "reason": "unknown",
        "summary": "No further failure detail is recorded.",
        "next_step": "Check run status or retry when dependencies are ready.",
    }
