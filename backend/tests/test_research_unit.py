"""Unit tests for C2 terminology, typed definition validation, disclosure, and report safety."""
from hashlib import sha256
import json

import pytest

from aegis.disclosure import evaluate_multi_cell_release, is_safe_cell
from aegis.reports import render_report_csv, safe_cell
from aegis.research import DefinitionError, validate_definition
from aegis.terminology import (
    BUILTIN_DRAFT, assess_medication_coverage, exposure_codes, load_pinned_terminology,
    search_concepts, validate_package,
)


def test_definition_validation_and_decimals():
    defn, h1, summary = validate_definition({
        "population": "distinct_patients",
        "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
        "exposure": {"ingredient": "Metformin", "occurrence": "first_recorded"},
        "age": {"at": "exposure", "min_years": 18},
        "observation": {
            "system": "LOINC", "code": "4548-4", "unit": "%",
            "operator": ">", "value": "05.7000", "relative_to": "exposure",
            "min_days": 1, "max_days": None, "min_events": 1,
        },
    })
    assert defn["exposure"]["ingredient"] == "metformin"
    assert defn["observation"]["value"] == "5.7000"
    assert len(h1) == 64
    assert "44054006" in summary and "5.7000 %" in summary

    for bad in (
        {},
        {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}, "sql": "SELECT 1"},
        {"age": {"at": "exposure", "min_years": 18}},
        {"observation": {"system": "LOINC", "code": "4548-4", "unit": "%", "operator": ">", "value": 5.7}},
        {"observation": {"system": "LOINC", "code": "4548-4", "unit": "%", "operator": ">", "value": "NaN"}},
        {"observation": {
            "system": "LOINC", "code": "4548-4", "unit": "%",
            "operator": ">", "value": "5." + "0" * 19,
        }},
        {
            "exposure": {"ingredient": "metformin"},
            "observation": {
                "system": "LOINC", "code": "4548-4", "unit": "%", "operator": ">",
                "value": "5.7", "relative_to": "exposure", "min_days": 10, "max_days": 5,
            },
        },
    ):
        with pytest.raises(DefinitionError):
            validate_definition(bad)


def test_terminology_coverage_and_pinned_digest(tmp_path):
    pkg = validate_package(BUILTIN_DRAFT)
    assert exposure_codes(pkg, ingredient="metformin") == {
        "861007", "861010", "861004", "860975", "860981", "861819",
    }
    cov = assess_medication_coverage(pkg, ["861007", "861819", "314076", "999999"])
    assert cov["total_rows"] == 4
    assert cov["verified_rows"] == 3
    assert cov["unknown_rows"] == 1
    assert not cov["critical_complete"]
    assert cov["total_bindings"] == 4 and cov["unknown_bindings"] == 1

    # Catalog search returns no patient counts, ranks exact code first, and supports role aliases.
    hits = search_concepts(pkg, "diagnosis", "44054006")
    assert len(hits) == 1 and "count" not in hits[0] and hits[0]["match_reason"] == "exact_code"
    alias_hits = search_concepts(pkg, "condition", "44054006")
    assert len(alias_hits) == 1 and alias_hits[0]["role"] == "diagnosis"
    assert search_concepts(pkg, "medication", "metf") and search_concepts(pkg, "observations", "4548-4")

    file_path = tmp_path / "terms.json"
    raw = json.dumps(BUILTIN_DRAFT).encode()
    file_path.write_bytes(raw)
    loaded, _, approved = load_pinned_terminology(str(file_path), sha256(raw).hexdigest())
    assert not approved and loaded["version"] == "challenge-terms-v1-draft"
    with pytest.raises(Exception):
        load_pinned_terminology(str(file_path), "0" * 64)


def test_disclosure_set_differences_and_multi_cell_g10():
    def keys(n, offset=0):
        return {f"{i + offset:032d}".encode() for i in range(n)}

    # Floor 10 blocks 0..9, allows 10; floor 20 blocks 10.
    assert not is_safe_cell(keys(0), [], 10)
    assert not is_safe_cell(keys(9), [], 10)
    assert is_safe_cell(keys(10), [], 10)
    assert not is_safe_cell(keys(10), [], 20)

    # Pairwise subtraction: 100 then 101 exposes diff 1 -> blocked; identical set -> safe.
    s100 = keys(100)
    s101 = keys(101)
    assert not is_safe_cell(s101, [s100], 10)
    assert is_safe_cell(s100, [s100], 10)

    # G10: 110 -> 54 -> 50 keeps 50 and 110, drops 54 (54 - 50 = 4 < 10).
    s50 = keys(50)
    s54 = keys(54)
    s110 = keys(110)
    ok, kept = evaluate_multi_cell_release(s50, [("mid", s54), ("top", s110)], [], 10)
    assert ok and kept == ["top"]

    # Prior 54 blocks 50.
    ok2, _ = evaluate_multi_cell_release(s50, [], [s54], 10)
    assert not ok2

    # Two disjoint 20s within 41 leave remainder 1 -> second 20 omitted.
    s41 = keys(41)
    a20 = keys(20, 0)
    b20 = keys(20, 20)
    ok3, kept3 = evaluate_multi_cell_release(a20, [("b20", b20)], [s41], 10)
    assert ok3 and kept3 == []

    # 3-way disjoint remainder: 50 - (15 + 15 + 15) = 5 < 10 -> third cell omitted.
    s50b = keys(50)
    t1, t2, t3 = keys(15, 0), keys(15, 15), keys(15, 30)
    ok4, kept4 = evaluate_multi_cell_release(t1, [("t2", t2), ("t3", t3)], [s50b], 10)
    assert ok4 and kept4 == ["t2"]

    # explain_failure never echoes unrecognized/malicious strings verbatim.
    from aegis.quality import explain_failure
    redacted = explain_failure("'; DROP TABLE users;--", "evil\nstatus")
    assert redacted["reason"] == "unknown" and redacted["stage"] == "unknown"


def test_csv_formula_neutralization_p16():
    assert safe_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert safe_cell("+1+1") == "'+1+1"
    assert safe_cell("-2+3") == "'-2+3"
    assert safe_cell("@SUM(A1)") == "'@SUM(A1)"
    csv_bytes = render_report_csv({
        "report_id": "r1", "execution_id": "e1", "snapshot_id": "s1",
        "profile": "ordinary", "ruleset": "strict-c1-v1", "dictionary_digest": "d",
        "verification_status": "ordinary_dual_checked", "question_summary": "=HYPERLINK()",
        "release": {"status": "suppressed", "message": "Result withheld"},
    })
    assert b"'=HYPERLINK()" in csv_bytes
    assert b"distinct_patients" not in csv_bytes


def test_pre_filter_medication_inventory_1_07(tmp_path):
    """Pre-filter med inventory retains rare unknown codes, unassessed non-RxNorm systems, and label conflicts."""
    from contextlib import closing
    import sqlite3
    from aegis.normalize import normalize

    src = tmp_path / "src"
    out = tmp_path / "out"
    src.mkdir()
    out.mkdir()
    med_rows = ["P01,2010-01-01,rxnorm,861007,Metformin"] * 999
    med_rows.append("P01,2010-01-02,rxnorm,9999999,MysteryMed")       # 1/1000 unknown RxNorm
    med_rows.append("P01,bad-date,icd10,861007,Metformin")            # unassessed non-RxNorm & held DT-001
    med_rows.append("P01,2010-01-03,rxnorm,314076,Metformin")         # contradictory label -> MED-002
    raw = {
        "patients.csv": "ID,BIRTHDATE,DEATHDATE\nP01,1980-01-01,\n",
        "conditions.csv": "PATIENT,START,CODE\nP01,2009-01-01,44054006\n",
        "medications.csv": "PATIENT,START,SYSTEM,CODE,DESCRIPTION\n" + "\n".join(med_rows) + "\n",
        "observations.csv": "PATIENT,DATE,CODE,VALUE,UNITS\nP01,2010-01-05,4548-4,7.0,%\n",
    }
    for name, body in raw.items():
        (src / name).write_text(body, encoding="utf-8")
    counts = {name: len(body.splitlines()) - 1 for name, body in raw.items()}
    report = normalize(
        src, out, scope=("w", "d"), key=b"key", inspected_counts=counts,
        trusted_systems=False, terminology=BUILTIN_DRAFT,
    )
    cov = report["source_metrics"]["medications.csv"]["coverage"]
    assert cov["total_rows"] == 1002
    assert cov["unknown_rows"] == 1
    assert cov["conflicting_rows"] == 2
    assert cov["unassessed_rows"] == 0
    assert not cov["critical_complete"]
    with closing(sqlite3.connect(out / "candidate.sqlite3")) as db:
        findings = [r[0] for r in db.execute("SELECT findings FROM ledger WHERE role='medications.csv'")]
        assert any("MED-002" in f for f in findings)

    out2 = tmp_path / "out2"
    out2.mkdir()
    report2 = normalize(
        src, out2, scope=("w", "d2"), key=b"key", inspected_counts=counts,
        trusted_systems=False, terminology=None,
    )
    assert report2["source_metrics"]["medications.csv"]["coverage"]["unassessed_rows"] == 1002
