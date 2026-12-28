"""Stream scanned records into a disk-backed private candidate and ledger."""
from collections import Counter
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal, localcontext
from functools import lru_cache
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re
import sqlite3

from .contracts import FILES, RULESET, SYSTEMS, IntakeError
from .csv_profile import records
from .inventory import Inventory
from .quality import CODE
from .terminology import classify_medication_binding, normalize_label

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?")
DECIMAL = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")
REVIEW_CODES = {"PAT-002", "PAT-003", "DT-003", "DT-004", "SYS-001", "OBS-003", "MED-002", "LABEL-001"}
SUSPICIOUS_TEXT = re.compile(
    r"\bignore\s+(?:(?:all|the)\s+)?(?:previous|prior)\s+instructions\b"
    r"|[\u202a-\u202e\u2066-\u2069]",
    re.IGNORECASE,
)
SCHEMA = """
CREATE TABLE patient (person BLOB PRIMARY KEY, death_day INTEGER) WITHOUT ROWID;
CREATE TABLE provisional_start (
    role TEXT NOT NULL, ordinal INTEGER NOT NULL, person BLOB NOT NULL REFERENCES patient,
    start_day INTEGER NOT NULL, code TEXT NOT NULL, age INTEGER NOT NULL,
    PRIMARY KEY (role, ordinal)
) WITHOUT ROWID;
CREATE TABLE source_result (
    ordinal INTEGER PRIMARY KEY, numeric_value TEXT, unit_key BLOB
);
CREATE TABLE event (
    role TEXT NOT NULL, ordinal INTEGER NOT NULL, person BLOB NOT NULL REFERENCES patient,
    start_day INTEGER NOT NULL, stop_day INTEGER, code TEXT NOT NULL,
    value TEXT, units TEXT, age INTEGER,
    PRIMARY KEY (role, ordinal)
) WITHOUT ROWID;
CREATE TABLE ledger (
    role TEXT NOT NULL, ordinal INTEGER NOT NULL, outcome TEXT NOT NULL,
    reason TEXT NOT NULL, duplicate_of INTEGER, findings TEXT NOT NULL,
    PRIMARY KEY (role, ordinal)
) WITHOUT ROWID;
CREATE TABLE evidence_gap (
    role TEXT NOT NULL, ordinal INTEGER NOT NULL, person BLOB, code TEXT,
    reason TEXT NOT NULL, PRIMARY KEY (role, ordinal)
) WITHOUT ROWID;
CREATE INDEX event_role_code_person_day ON event (role, code, person, start_day);
"""
WORK_SCHEMA = """
CREATE TABLE identity (
    person BLOB PRIMARY KEY, birth TEXT, ordinal INTEGER NOT NULL, conflict INTEGER NOT NULL
) WITHOUT ROWID;
CREATE TABLE seen (fingerprint BLOB PRIMARY KEY, ordinal INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE med_inventory (
    sys TEXT NOT NULL, code TEXT NOT NULL, label TEXT NOT NULL,
    kind TEXT NOT NULL, rows INTEGER NOT NULL,
    PRIMARY KEY (sys, code, label)
) WITHOUT ROWID;
"""


def calendar_day(value: str) -> date:
    if DATE.fullmatch(value):
        return date.fromisoformat(value)
    if STAMP.fullmatch(value):
        if value[-6] in ("+", "-") and (int(value[-5:-3]) > 23 or int(value[-2:]) > 59):
            raise ValueError
        return datetime.fromisoformat(value).date()
    raise ValueError


def age_at(birth: date, anchor: date) -> int:
    month_day = (3, 1) if (birth.month, birth.day) == (2, 29) and not _leap(anchor.year) else (
        birth.month, birth.day
    )
    return anchor.year - birth.year - ((anchor.month, anchor.day) < month_day)


def _leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def exact_number(value: str) -> str:
    value = value.strip()
    if not DECIMAL.fullmatch(value):
        raise ValueError
    integer, point, fraction = value.partition(".")
    digits = integer.lstrip("+-").lstrip("0") or "0"
    if len(digits) > 20 or len(fraction) > 18:
        raise ValueError
    return ("-" if integer.startswith("-") else "") + digits + point + fraction


def _person(seed, source_id):
    if not source_id.strip() or len(source_id.encode("utf-8")) > 256:
        return None
    return hmac.digest(seed, source_id.encode("utf-8"), "sha256")


def _number(raw, factor):
    value = exact_number(raw)
    if factor is None:
        return value
    with localcontext() as context:
        context.prec = 80
        result = Decimal(value) * Decimal(factor)
        return exact_number(format(result.normalize(), "f"))


@lru_cache(maxsize=256)
def _finding_json(reasons):
    return json.dumps(reasons)


def _ledger(db, role, ordinal, outcome, reasons, duplicate=None):
    db.execute("INSERT INTO ledger VALUES (?,?,?,?,?,?)", (
        role, ordinal, outcome, reasons[0], duplicate, _finding_json(tuple(reasons)),
    ))


def _patient(db, work, role, ordinal, cells, person):
    if person is None:
        return ["PAT-001"]
    existing = work.execute(
        "SELECT ordinal FROM identity WHERE person = ?", (person,)
    ).fetchone()
    if existing:
        work.execute("UPDATE identity SET conflict=1 WHERE person = ?", (person,))
        db.execute("DELETE FROM patient WHERE person = ?", (person,))
        db.execute(
            "UPDATE ledger SET outcome='held',reason='PAT-003',findings=? WHERE role=? AND ordinal=?",
            ('["PAT-003"]', role, existing[0]),
        )
        db.execute("INSERT OR REPLACE INTO evidence_gap VALUES (?,?,?,?,?)", (
            role, existing[0], person, None, "PAT-003",
        ))
        return ["PAT-003"]
    birth = None
    findings = []
    death_day = None
    try:
        if not DATE.fullmatch(cells["BIRTHDATE"]):
            raise ValueError
        birth = date.fromisoformat(cells["BIRTHDATE"])
    except ValueError:
        findings.append("PAT-002")
    work.execute("INSERT INTO identity VALUES (?,?,?,0)", (
        person, birth.isoformat() if birth else None, ordinal,
    ))
    if birth and cells.get("DEATHDATE"):
        try:
            death_day = (calendar_day(cells["DEATHDATE"]) - birth).days
            if death_day < 0:
                raise ValueError
        except ValueError:
            findings.append("DT-003")
    if not findings:
        db.execute("INSERT INTO patient VALUES (?,?)", (person, death_day))
    return findings


def _event(
    db, parent, role, ordinal, cells, person, trusted_systems, numeric, categorical, unknown,
    med_conflict=False, label_conflict=False, measurement=None,
):
    findings = []
    if label_conflict:
        findings.append("LABEL-001")
    if not parent or not parent[2]:
        findings.append("REF-001")
        if parent and parent[1]:
            findings.append("PAT-003")
    code = cells.get("CODE", "").strip()
    if not CODE.fullmatch(code):
        findings.append("OBS-001" if role == "observations.csv" else "CODE-001")
    system = cells.get("SYSTEM", "").strip().lower()
    if (system and system not in SYSTEMS[role]) or (not system and not trusted_systems):
        findings.append("SYS-001")
    start = stop_day = value = units = age = start_day = None
    try:
        start = calendar_day(cells.get("DATE" if role == "observations.csv" else "START", ""))
    except ValueError:
        findings.append("MED-001" if role == "medications.csv" and not cells.get("START") else "DT-001")
    if start and parent and parent[0]:
        birth = parent[0]
        start_day = (start - birth).days
        age = age_at(birth, start)
        if start_day < 0:
            findings.append("DT-003")
        if parent[3] is not None and start_day > parent[3]:
            findings.append("DT-004")
        if cells.get("STOP"):
            try:
                end = calendar_day(cells["STOP"])
                if end < start:
                    findings.append("END-REVERSED")
                    raise ValueError
                stop_day = (end - birth).days
            except ValueError:
                if "END-REVERSED" not in findings:
                    findings.append("END-INVALID")
                if "DT-003" not in findings:
                    findings.append("DT-003")
    if unknown or med_conflict:
        findings.append("MED-002")
    if role == "observations.csv":
        value, units, issues, limited = measurement
        findings.extend(issues)
        if limited and not findings:
            db.execute("INSERT INTO source_result VALUES (?,?,?)", (ordinal, value, units))
            value = units = None
    # Keep the possible start private until an independent policy review.
    # No interval, publication exception or automated date repair is implied.
    if (role == "medications.csv" and start_day is not None and start_day >= 0
            and set(findings) in ({"END-INVALID", "DT-003"}, {"END-REVERSED", "DT-003"})):
        db.execute("INSERT INTO provisional_start VALUES (?,?,?,?,?,?)",
                   (role, ordinal, person, start_day, code, age))
    if not findings:
        db.execute("INSERT INTO event VALUES (?,?,?,?,?,?,?,?,?)", (
            role, ordinal, person, start_day, stop_day, code, value, units, age,
        ))
    if role == "observations.csv" and limited and not findings:
        findings.append("OBS-SOURCE")
    return findings, code if CODE.fullmatch(code) else None


def normalize(
    source: Path, output: Path, *, scope: tuple[str, str], key: bytes,
    inspected_counts: dict[str, int], trusted_systems: bool = False, heartbeat=lambda: None,
    bindings=None, terminology=None,
) -> dict:
    """The worker owns the directory and supplies independently inspected row totals."""
    seed = hmac.digest(key, json.dumps(["person-v1", *scope]).encode(), "sha256")
    bindings = bindings or {}
    numeric = {**bindings.get("numeric", {}), "4548-4": ["%"]}
    categorical = {**bindings.get("categorical", {}), **bindings.get("boolean", {}),
                   **bindings.get("ordinal", {})}
    scales = bindings.get("scales", {})
    for code, entry in (terminology or {}).get("observations", {}).items():
        if code not in categorical:
            if numeric.setdefault(code, [entry["unit"]])[0] != entry["unit"]:
                raise IntakeError("binding_configuration")
    products = bindings.get("medications")
    with closing(sqlite3.connect(output / "candidate.sqlite3")) as db, closing(
        sqlite3.connect(output / "identity-work.sqlite3")
    ) as work:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA cache_size = -32768")
        work.execute("PRAGMA cache_size = -16384")
        db.executescript(SCHEMA)
        inventory = Inventory(db, seed)
        work.executescript(WORK_SCHEMA)

        # Parent resolution begins only after the complete patient file is reconciled.
        identify = lru_cache(maxsize=8192)(lambda source_id: _person(seed, source_id))
        unit_key = lru_cache(maxsize=512)(lambda unit: hmac.digest(seed, b"unit:"+unit.encode(), "sha256"))

        @lru_cache(maxsize=2048)
        def classify(system, code, label):
            return classify_medication_binding(terminology, system, code, label, trusted_systems=trusted_systems)

        approved_labels = {}
        for domain, role_name in (("diagnosis", "conditions.csv"), ("observations", "observations.csv")):
            for code, term in (terminology or {}).get(domain, {}).items():
                approved_labels[role_name, code] = {
                    normalize_label(v) for v in [term["label"], *term.get("aliases", [])]
                }

        @lru_cache(maxsize=8192)
        def lookup(person):
            parent = work.execute(
                "SELECT birth, conflict FROM identity WHERE person=?", (person,)
            ).fetchone()
            if not parent:
                return None
            accepted = db.execute("SELECT death_day FROM patient WHERE person=?", (person,)).fetchone()
            return (date.fromisoformat(parent[0]) if parent[0] else None,
                    parent[1], bool(accepted), accepted[0] if accepted else None)

        report = {}
        metrics = {}
        for role in FILES:
            work.execute("DELETE FROM seen")
            row_count = 0
            missing = Counter()
            optional_units = 0
            suspicious = 0
            unknown_count = 0
            indications = 0
            unit_counts = {}
            obs_inventory = {"total_rows": 0, "valid_rows": 0, "missing_unit": 0, "invalid_unit": 0, "invalid_value": 0, "unsupported": 0, "system_conflict": 0}
            for ordinal, original, cells in records(source / role, role):
                row_count = ordinal
                unknown = False
                med_conflict = False
                source_code = cells.get("CODE", "").strip()
                source_sys = cells.get("SYSTEM", "").strip().lower()
                measurement = None
                if role != "patients.csv":
                    inventory.count(
                        role, source_code, source_sys, cells.get("DESCRIPTION", "").strip(),
                        cells.get("TYPE", "").strip(), cells.get("UNITS", "").strip(),
                    )
                    if role == "medications.csv" and (cells.get("REASONCODE") or cells.get("REASONDESCRIPTION")):
                        indications += 1
                        inventory.count("indication", cells.get("REASONCODE", "").strip(),
                                        cells.get("REASONSYSTEM", "").strip().lower(),
                                        cells.get("REASONDESCRIPTION", "").strip(), "", "")
                if role == "medications.csv":
                    label = cells.get("DESCRIPTION", "").strip()
                    if products is not None:
                        unknown = source_code not in products or bool(label and label not in products[source_code])
                        unknown_count += int(unknown)
                    if terminology is not None:
                        kind = (classify(source_sys, source_code, label)
                                if len(source_sys) + len(source_code) + len(label) <= 512
                                else classify.__wrapped__(source_sys, source_code, label))
                        if kind == "conflict":
                            med_conflict = True
                    else:
                        kind = "unassessed"
                    work.execute(
                        "INSERT INTO med_inventory VALUES (?,?,?,?,1) "
                        "ON CONFLICT(sys,code,label) DO UPDATE SET rows=rows+1, kind=excluded.kind",
                        (source_sys or ("rxnorm" if trusted_systems else ""), source_code, normalize_label(label), kind),
                    )
                if role == "observations.csv":
                    obs_inventory["total_rows"] += 1
                    val_str = cells.get("VALUE", "").strip()
                    unit_val = cells.get("UNITS", "").strip()
                    kind = cells.get("TYPE", "").strip().lower()
                    result = canonical = None
                    issues = []
                    limited = False
                    if (source_sys and source_sys not in SYSTEMS[role]) or (not source_sys and not trusted_systems):
                        obs_inventory["system_conflict"] += 1
                    elif source_code in numeric:
                        group = unit_counts.setdefault(source_code, {"rows": 0, "invalid": 0})
                        group["rows"] += 1
                        factor = scales.get(source_code, {}).get(unit_val)
                        try:
                            if kind and kind != "numeric":
                                raise ValueError
                            result = _number(val_str, factor)
                        except ValueError:
                            issues.append("OBS-002")
                            obs_inventory["invalid_value"] += 1
                        if unit_val not in numeric[source_code] and factor is None:
                            group["invalid"] += 1
                            issues.append("OBS-003")
                            obs_inventory["invalid_unit" if unit_val else "missing_unit"] += 1
                        elif not issues:
                            canonical = numeric[source_code][0]
                            obs_inventory["valid_rows"] += 1
                    elif source_code in categorical:
                        result = categorical[source_code].get(val_str)
                        if result is not None and not unit_val:
                            obs_inventory["valid_rows"] += 1
                        else:
                            issues.append("OBS-UNSUPPORTED")
                            obs_inventory["unsupported"] += 1
                    elif kind in ("numeric", "text", "boolean", "ordinal", "categorical") and val_str:
                        limited = True
                        if kind == "numeric":
                            try:
                                result = exact_number(val_str)
                            except ValueError:
                                issues.append("OBS-002")
                                obs_inventory["invalid_value"] += 1
                        if unit_val and len(unit_val) <= 32:
                            canonical = unit_key(unit_val)
                        elif unit_val:
                            issues.append("OBS-003")
                            obs_inventory["invalid_unit"] += 1
                        if not issues:
                            obs_inventory["source_only"] = obs_inventory.get("source_only", 0) + 1
                    else:
                        issues.append("OBS-UNSUPPORTED")
                        obs_inventory["unsupported"] += 1
                    measurement = result, canonical, issues, limited
                categorical_result = role == "observations.csv" and (
                    source_code in categorical or (measurement[3] and kind != "numeric"))
                optional_units += int(categorical_result)
                for field in FILES[role]:
                    if field == "UNITS" and categorical_result:
                        continue
                    if not cells.get(field, "").strip():
                        missing[field] += 1
                if ordinal % 10_000 == 0:
                    heartbeat()
                if any(SUSPICIOUS_TEXT.search(cells.get(field, "")) for field in ("DESCRIPTION", "COMMENT", "NOTES")):
                    suspicious += 1
                # CSV profile rejects NUL. Prefix the cell count to distinguish blank records.
                fingerprint = sha256(bytes([len(original)]) + "\0".join(original).encode()).digest()
                inserted = work.execute("INSERT OR IGNORE INTO seen VALUES (?,?)", (fingerprint, ordinal))
                if inserted.rowcount == 0:
                    first = work.execute("SELECT ordinal FROM seen WHERE fingerprint=?", (
                        fingerprint,
                    )).fetchone()[0]
                    _ledger(db, role, ordinal, "duplicate", ["DUP-001"], first)
                    continue
                source_id = cells.get("ID" if role == "patients.csv" else "PATIENT", "")
                person = identify(source_id) if len(source_id) <= 256 else None
                code = None
                if not cells:
                    findings = ["EMPTY-001"]
                elif role == "patients.csv":
                    findings = _patient(db, work, role, ordinal, cells, person)
                else:
                    allowed = approved_labels.get((role, source_code))
                    supplied = cells.get("DESCRIPTION", "").strip()
                    findings, code = _event(
                        db, lookup(person), role, ordinal, cells, person, trusted_systems,
                        numeric, categorical, unknown, med_conflict=med_conflict,
                        measurement=measurement,
                        label_conflict=bool(allowed and supplied and normalize_label(supplied) not in allowed),
                    )
                ordered = sorted(set(findings), key=lambda reason: (reason not in REVIEW_CODES, reason))
                outcome = ("held" if set(ordered) & REVIEW_CODES else
                           "rejected" if ordered and ordered != ["OBS-SOURCE"] else "accepted")
                _ledger(db, role, ordinal, outcome, ordered or ["OK"])
                if ordered:
                    db.execute("INSERT INTO evidence_gap VALUES (?,?,?,?,?)", (
                        role, ordinal, person, code, ordered[0],
                    ))
            if row_count != inspected_counts.get(role):
                raise IntakeError("reconciliation")
            count, low, high = db.execute(
                "SELECT count(*), COALESCE(min(ordinal),0), COALESCE(max(ordinal),0) FROM ledger WHERE role=?",
                (role,),
            ).fetchone()
            if (count, low, high) != (row_count, int(bool(row_count)), row_count):
                raise IntakeError("reconciliation")
            totals = Counter(dict(db.execute(
                "SELECT outcome,count(*) FROM ledger WHERE role=? GROUP BY outcome", (role,),
            )))
            report[role] = {outcome: totals[outcome] for outcome in ("accepted", "rejected", "duplicate", "held")}
            unlinked, units = db.execute(
                """SELECT COALESCE(sum(instr(original.findings, '"REF-001"') > 0), 0),
                          COALESCE(sum(instr(original.findings, '"OBS-003"') > 0), 0)
                   FROM ledger AS entry
                   JOIN ledger AS original ON original.role=entry.role
                     AND original.ordinal=COALESCE(entry.duplicate_of,entry.ordinal)
                   WHERE entry.role=?""", (role,),
            ).fetchone()
            metrics[role] = {
                "rows": row_count, "missing": dict(missing), "unlinked": unlinked,
                "unit_conflicts": units,
                "instruction_like_text": suspicious,
            }
            if role != "patients.csv":
                metrics[role]["inventory"] = inventory.summary(role, row_count)
            if unit_counts:
                metrics[role]["numeric_units"] = unit_counts
            if role == "observations.csv":
                metrics[role]["source_only_events"] = db.execute("SELECT count(*) FROM source_result").fetchone()[0]
                metrics[role]["applicable"] = {"UNITS": row_count - optional_units}
                metrics[role]["observation_inventory"] = obs_inventory
            if role == "medications.csv":
                metrics[role]["indications"] = inventory.summary("indication", indications)
                if products is not None:
                    metrics[role]["unknown_products"] = unknown_count
                inv = dict(
                    (k, (r, b)) for k, r, b in work.execute(
                        "SELECT kind, COALESCE(sum(rows),0), count(*) FROM med_inventory GROUP BY kind"
                    )
                )
                pos_r, pos_b = inv.get("positive", (0, 0))
                neg_r, neg_b = inv.get("negative", (0, 0))
                unk_r, unk_b = inv.get("unknown", (0, 0))
                con_r, con_b = inv.get("conflict", (0, 0))
                unass_r, unass_b = inv.get("unassessed", (0, 0))
                tot_b = pos_b + neg_b + unk_b + con_b + unass_b
                metrics[role]["coverage"] = {
                    "total_rows": row_count,
                    "verified_rows": pos_r + neg_r,
                    "positive_rows": pos_r,
                    "negative_rows": neg_r,
                    "unknown_rows": unk_r,
                    "conflicting_rows": con_r,
                    "unassessed_rows": unass_r,
                    "total_bindings": tot_b,
                    "verified_bindings": pos_b + neg_b,
                    "unknown_bindings": unk_b,
                    "conflicting_bindings": con_b,
                    "critical_complete": row_count > 0 and unk_r == 0 and con_r == 0 and unass_r == 0,
                }
            db.commit()
            work.commit()
            heartbeat()
        lookup.cache_clear()
        identify.cache_clear()
        classify.cache_clear()
        unit_key.cache_clear()
    (output / "identity-work.sqlite3").unlink()
    return {"ruleset": RULESET, "files": report, "source_metrics": metrics}
