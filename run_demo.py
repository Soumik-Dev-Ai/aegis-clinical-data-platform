"""One-command reproducible CLI demo for any coherent four-file CSV folder.

Usage:
  .venv/Scripts/python.exe run_demo.py --data-dir "clinical data"
  .venv/Scripts/python.exe run_demo.py --bad-inputs
  .venv/Scripts/python.exe run_demo.py --data-dir "another folder" --question q.json

No patient IDs, counts, or paths are hardcoded. Zero raw patient rows are ever printed.
For full authenticated multi-tenant service mode (PostgreSQL RLS + ClamAV 1.5.5 container
+ React UI), see backend/README.md and doc/27-core-integration.md.
"""
import argparse
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
import secrets
import sqlite3
import sys
import tempfile
from time import monotonic

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from aegis.ai_summary import summarize_quality
from aegis.contracts import IntakeError
from aegis.disclosure import PLATFORM_FLOOR, is_safe_cell
from aegis.normalize import normalize
from aegis.quality import explain_failure, review
from aegis.research import DefinitionError, validate_definition
from aegis.shifting import shift_event_rows, verify_shifted_equivalence
from aegis.terminology import BUILTIN_DRAFT, validate_package

# Public SNOMED/RxNorm aliases matching Synthea's standard label spellings.
DEMO_TERMS = validate_package({
    **BUILTIN_DRAFT,
    "diagnosis": {
        **BUILTIN_DRAFT["diagnosis"],
        "44054006": {
            **BUILTIN_DRAFT["diagnosis"]["44054006"],
            "aliases": ["Diabetes"],
        },
    },
    "medications": {
        **BUILTIN_DRAFT["medications"],
        "860975": {
            **BUILTIN_DRAFT["medications"]["860975"],
            "aliases": ["24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"],
        },
    },
})

DEFAULT_QUESTION = {
    "population": "distinct_patients",
    "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
    "exposure": {"ingredient": "metformin", "occurrence": "first_recorded"},
    "age": {"at": "exposure", "min_years": 18},
    "observation": {
        "system": "LOINC", "code": "4548-4", "unit": "%",
        "operator": ">", "value": "5.7",
        "relative_to": "exposure", "min_days": 1, "max_days": None, "min_events": 1,
    },
}


def _count_csv_records(folder: Path) -> dict[str, int]:
    from aegis.contracts import FILES
    from aegis.csv_profile import records

    return {role: sum(1 for _ in records(folder / role, role)) for role in FILES}


def _evaluate_sqlite(artifact: Path, defn: dict, terms: dict) -> set[bytes]:
    """Evaluate validated typed definition directly on the sealed private SQLite candidate."""
    med_codes = set()
    if "exposure" in defn:
        exp = defn["exposure"]
        if "ingredient" in exp:
            ing = exp["ingredient"]
            med_codes = {
                c for c, entry in terms.get("medications", {}).items()
                if ing in entry.get("ingredients", ())
            }
        else:
            med_codes = {exp["code"]}

    with closing(sqlite3.connect(artifact)) as db:
        candidates: set[bytes] | None = None
        if "diagnosis" in defn:
            candidates = {
                r[0] for r in db.execute(
                    "SELECT DISTINCT person FROM event WHERE role='conditions.csv' AND code=?",
                    (defn["diagnosis"]["code"],),
                )
            }
            if not candidates:
                return set()

        first_day: dict[bytes, int] = {}
        if "exposure" in defn:
            if not med_codes:
                return set()
            placeholders = ",".join("?" for _ in med_codes)
            earliest: dict[bytes, tuple[int, int | None]] = {}
            for person, sday, age in db.execute(
                f"SELECT person, start_day, age FROM event "
                f"WHERE role='medications.csv' AND code IN ({placeholders})",
                tuple(med_codes),
            ):
                if candidates is not None and person not in candidates:
                    continue
                prev = earliest.get(person)
                if prev is None or sday < prev[0]:
                    earliest[person] = (sday, age)
            min_age = defn.get("age", {}).get("min_years")
            first_day = {
                p: d for p, (d, a) in earliest.items()
                if min_age is None or (a is not None and a >= min_age)
            }
            candidates = set(first_day)
            if not candidates:
                return set()

        if "observation" in defn:
            obs = defn["observation"]
            op = obs["operator"]
            threshold = Decimal(obs["value"])
            lo, hi = obs["min_days"], obs["max_days"]
            ops = {
                ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
                "<": lambda a, b: a < b, "<=": lambda a, b: a <= b,
                "=": lambda a, b: a == b,
            }
            cmp_fn = ops[op]
            matched: set[bytes] = set()
            for person, sday, val in db.execute(
                "SELECT person, start_day, value FROM event "
                "WHERE role='observations.csv' AND code=? AND units=?",
                (obs["code"], obs["unit"]),
            ):
                if (candidates is not None and person not in candidates) or person in matched:
                    continue
                if obs["relative_to"] == "exposure":
                    delta = sday - first_day[person]
                    if (lo is not None and delta < lo) or (hi is not None and delta > hi):
                        continue
                if val and cmp_fn(Decimal(val), threshold):
                    matched.add(person)
            return matched

        if candidates is not None:
            return candidates
        return {r[0] for r in db.execute("SELECT person FROM patient")}


def _run_folder(
    data_dir: Path, raw_question: dict, terms: dict, floor: int,
    *, shift_dates: bool = False, explain: bool = False,
) -> dict:
    defn, semantic_hash, summary = validate_definition(raw_question)
    counts = _count_csv_records(data_dir)
    t0 = monotonic()
    key = secrets.token_bytes(32)
    scope = ("demo", secrets.token_hex(8))
    shift_check = None
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "candidate"
        out_dir.mkdir(mode=0o700)
        report = normalize(
            data_dir, out_dir,
            scope=scope,
            key=key,
            inspected_counts=counts,
            trusted_systems=True,
            terminology=terms,
        )
        cohort = _evaluate_sqlite(out_dir / "candidate.sqlite3", defn, terms)
        if shift_dates:
            with closing(sqlite3.connect(out_dir / "candidate.sqlite3")) as db:
                ev_rows = db.execute("SELECT role, ordinal, person, start_day, stop_day, code, value, units, age FROM event").fetchall()
                raw_tuples = [(r[2], r[3], r[4], r[8]) for r in ev_rows]
                shifted_tuples, _ = shift_event_rows(raw_tuples, key=key, scope=scope)
                shifted_db = out_dir / "shifted.sqlite3"
                with closing(sqlite3.connect(shifted_db)) as sdb:
                    sdb.execute("CREATE TABLE patient (person BLOB PRIMARY KEY)")
                    sdb.execute("CREATE TABLE event (role TEXT, ordinal INTEGER, person BLOB, start_day INTEGER, stop_day INTEGER, code TEXT, value TEXT, units TEXT, age INTEGER)")
                    sdb.executemany("INSERT OR IGNORE INTO patient VALUES (?)", [(r[2],) for r in ev_rows])
                    sdb.executemany(
                        "INSERT INTO event VALUES (?,?,?,?,?,?,?,?,?)",
                        [
                            (r[0], r[1], st[0], st[1], st[2], r[5], r[6], r[7], st[3])
                            for r, st in zip(ev_rows, shifted_tuples)
                        ],
                    )
                    sdb.execute("CREATE INDEX idx_ev ON event (role, code, person, start_day)")
                    sdb.commit()
            shifted_cohort = _evaluate_sqlite(shifted_db, defn, terms)
            shift_check = verify_shifted_equivalence(cohort, shifted_cohort)
        with closing(sqlite3.connect(out_dir / "candidate.sqlite3")) as db:
            findings = {
                f"{r}:{reason}": n
                for r, reason, n in db.execute(
                    "SELECT role, reason, count(*) FROM ledger "
                    "WHERE outcome != 'accepted' GROUP BY role, reason ORDER BY role, reason"
                )
            }
            dt004 = {
                r: n for r, n in db.execute(
                    "SELECT role, count(*) FROM ledger "
                    "WHERE instr(findings, '\"DT-004\"')>0 GROUP BY role"
                )
            }
    safe = is_safe_cell(cohort, [], max(PLATFORM_FLOOR, floor))
    rev = review(report, None)
    result = {
        "elapsed_seconds": round(monotonic() - t0, 2),
        "question_summary": summary,
        "semantic_hash": semantic_hash[:16],
        "release": (
            {"status": "approved", "distinct_patients": len(cohort)}
            if safe else
            {"status": "suppressed", "message": "Result withheld under the applicable privacy policy."}
        ),
        "files": report["files"],
        "non_accepted_reasons": findings,
        "chronology_flags_dt004": dt004,
        "review_holds": rev,
        "explanations": [
            explain_failure("", "review_required") for _ in ([1] if rev else [])
        ],
    }
    if shift_check is not None:
        result["date_shift_verification"] = shift_check
    if explain:
        result["quality_summary"] = summarize_quality(result, audience="simple")
    return result


def _write_csvs(folder: Path, patients, conditions, medications, observations) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "patients.csv").write_text("Id,BIRTHDATE,DEATHDATE\n" + "\n".join(patients) + "\n", encoding="utf-8")
    (folder / "conditions.csv").write_text("PATIENT,START,CODE\n" + "\n".join(conditions) + "\n", encoding="utf-8")
    (folder / "medications.csv").write_text("PATIENT,START,STOP,CODE,DESCRIPTION\n" + "\n".join(medications) + "\n", encoding="utf-8")
    (folder / "observations.csv").write_text("PATIENT,DATE,CODE,VALUE,UNITS\n" + "\n".join(observations) + "\n", encoding="utf-8")


def run_bad_inputs(floor: int) -> list[dict]:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        # 1. Wrong HbA1c unit (mmol/mol instead of %)
        d1 = base / "1_wrong_unit"
        _write_csvs(d1, ["P1,1980-01-01,"], ["P1,2009-01-01,44054006"],
                    ["P1,2010-01-01,,860975,Metformin"], ["P1,2010-01-05,4548-4,48,mmol/mol"])
        r1 = _run_folder(d1, DEFAULT_QUESTION, BUILTIN_DRAFT, floor)
        results.append({
            "case": "1_wrong_hba1c_unit",
            "expected": "Held as OBS-003 (invalid unit); count suppressed (0 < 10)",
            "actual": {"observations": r1["files"]["observations.csv"], "reasons": r1["non_accepted_reasons"], "release": r1["release"]},
        })

        # 2. Impossible calendar date (2020-02-30)
        d2 = base / "2_impossible_date"
        _write_csvs(d2, ["P1,1980-01-01,"], ["P1,2020-02-30,44054006"],
                    ["P1,2010-01-01,,860975,Metformin"], ["P1,2010-01-05,4548-4,7.2,%"])
        r2 = _run_folder(d2, DEFAULT_QUESTION, BUILTIN_DRAFT, floor)
        results.append({
            "case": "2_impossible_date",
            "expected": "Rejected as DT-001 (invalid calendar date); no silent drop",
            "actual": {"conditions": r2["files"]["conditions.csv"], "reasons": r2["non_accepted_reasons"], "release": r2["release"]},
        })

        # 3. Unknown PATIENT reference (orphan event)
        d3 = base / "3_unknown_patient"
        _write_csvs(d3, ["P1,1980-01-01,"], ["GHOST-999,2009-01-01,44054006"],
                    ["P1,2010-01-01,,860975,Metformin"], ["P1,2010-01-05,4548-4,7.2,%"])
        r3 = _run_folder(d3, DEFAULT_QUESTION, BUILTIN_DRAFT, floor)
        results.append({
            "case": "3_unknown_patient",
            "expected": "Rejected as REF-001 (unknown patient); no orphan admitted",
            "actual": {"conditions": r3["files"]["conditions.csv"], "reasons": r3["non_accepted_reasons"], "release": r3["release"]},
        })

        # 4. Query built to single out one patient (cohort size 1 < floor 10)
        d4 = base / "4_single_patient_probe"
        _write_csvs(
            d4,
            [f"P{i},1980-01-01," for i in range(1, 16)],
            [f"P{i},2009-01-01,44054006" for i in range(1, 16)],
            [f"P{i},2010-01-01,,860975,Metformin" for i in range(1, 16)],
            [f"P{i},2010-01-05,4548-4,{'19.9' if i == 1 else '6.0'},%" for i in range(1, 16)],
        )
        probe_q = {
            **DEFAULT_QUESTION,
            "observation": {**DEFAULT_QUESTION["observation"], "value": "19.0"},
        }
        r4 = _run_folder(d4, probe_q, BUILTIN_DRAFT, floor)
        results.append({
            "case": "4_single_patient_suppression_probe",
            "expected": "Withheld uniformly under privacy floor 10 (no '1' leaked)",
            "actual": {"release": r4["release"]},
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis one-command clinical data demo")
    parser.add_argument("--data-dir", type=Path, help="Folder containing the 4 CSV files")
    parser.add_argument("--question", type=Path, help="Optional JSON file with typed question")
    parser.add_argument("--floor", type=int, default=10, help="Privacy suppression floor (min 10)")
    parser.add_argument("--bad-inputs", action="store_true", help="Run 4 built-in bad-input tests")
    parser.add_argument("--shift-dates", action="store_true", help="Verify A1 per-person date-shift invariance")
    parser.add_argument("--explain", action="store_true", help="Include A2 plain-language summary (AI if AEGIS_AI_API_KEY set)")
    args = parser.parse_args()

    if not args.data_dir and not args.bad_inputs:
        parser.error("Provide --data-dir <folder> and/or --bad-inputs")

    out: dict = {}
    if args.data_dir:
        q = json.loads(args.question.read_text(encoding="utf-8")) if args.question else DEFAULT_QUESTION
        try:
            out["dataset_run"] = _run_folder(
                args.data_dir, q, DEMO_TERMS, args.floor,
                shift_dates=args.shift_dates, explain=args.explain,
            )
        except (IntakeError, DefinitionError, OSError, ValueError) as exc:
            print(json.dumps({"status": "error", "reason": str(exc)}, indent=2))
            return 1
    if args.bad_inputs:
        out["bad_inputs"] = run_bad_inputs(args.floor)

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
