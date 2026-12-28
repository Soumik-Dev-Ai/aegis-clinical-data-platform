"""Clinical intake regression checks. No operator database or patient records required."""
import os
import json
from hashlib import sha256
from zipfile import ZipFile
from contextlib import closing
import sqlite3
import time

import pytest
from test_normalize import sample

from aegis.contracts import IntakeError
from aegis.inventory import Inventory
from aegis.normalize import normalize
from aegis.quality import load_bindings
from aegis.rxnorm_review import product_candidates
from aegis.terminology import classify_medication_binding, exposure_codes, validate_package
from aegis.inspection import inspect_oci, verify_digests
from intake.management.commands.intake_check import signatures_ready


def test_unavailable_image_and_changed_bytes(tmp_path):
    with pytest.raises(IntakeError, match="inspection_unavailable"):
        inspect_oci(tmp_path, "", tmp_path)
    (tmp_path / "patients.csv").write_bytes(b"changed")
    with pytest.raises(IntakeError, match="object_integrity"):
        verify_digests(tmp_path, {"patients.csv": "0" * 64})


def test_stale_signature_marker(tmp_path):
    for stem in ("main", "daily", "bytecode"):
        (tmp_path / f"{stem}.cvd").touch()
    marker = tmp_path / "update.ok"
    marker.touch()
    recent = time.time() - 60
    os.utime(marker, (recent, recent))
    assert signatures_ready(tmp_path)
    old = time.time() - 25 * 3600
    os.utime(marker, (old, old))
    assert not signatures_ready(tmp_path)


def candidate(tmp_path, changes, **kwargs):
    counts = sample(tmp_path)
    for role, content in changes.items():
        (tmp_path / role).write_text(content, encoding="utf-8")
        counts[role] = len(content.splitlines()) - 1
    out = tmp_path / "out"
    out.mkdir()
    return normalize(tmp_path, out, scope=("w", "d"), key=b"test", inspected_counts=counts,
                     trusted_systems=True, **kwargs)


def test_inventory_before_exclusions(tmp_path):
    role = "observations.csv"
    report = candidate(tmp_path, {role: (
        "\ufeffTYPE,UNITS,PATIENT,DATE,CODE,VALUE,DESCRIPTION,extra\n"
        "numeric,u,absent,invalid,001,5,private,other\n"
        "numeric,u,absent,invalid,001,5,private,other\n"
        "numeric,v,absent,invalid,001,5,private,other\n"
        "numeric,v,absent,invalid,1,5,private,other\n"
    )})
    assert report["source_metrics"][role]["inventory"] == {"rows": 4, "codes": 2, "bindings": 3}
    assert report["files"][role]["duplicate"] == 1
    assert report["source_metrics"]["medications.csv"]["inventory"]["rows"] == 3
    assert b"private" not in (tmp_path / "out/candidate.sqlite3").read_bytes()


def test_inventory_flush_and_mismatch():
    with closing(sqlite3.connect(":memory:")) as db:
        inv = Inventory(db, b"seed")
        for i in range(4097):
            inv.count("condition", str(i % 2049), "", "a", "", "")
        inv.count("condition", "1", "", "x" * 1024, "", "")
        assert inv.summary("condition", 4098) == {"rows": 4098, "codes": 2049, "bindings": 2050}
        with pytest.raises(IntakeError, match="inventory_reconciliation"):
            inv.summary("condition", 4099)


def test_date_dependencies_stay_private(tmp_path):
    role = "medications.csv"
    report = candidate(tmp_path, {
        "patients.csv": "Id,BIRTHDATE,DEATHDATE\nPerson-A,1990-01-01,2015-01-01\n",
        role: ("PATIENT,START,STOP,CODE,DESCRIPTION\n"
               "Person-A,2010-01-01,2009-01-01,1,X\n"
               "Person-A,2011-01-01,bad,2,Y\n"
               "Person-A,2012-01-01,,3,Z\n"
               "Person-A,2015-01-01,2018-01-01,4,Q\n"
               "Person-A,2015-01-02,2011-01-01,5,A\n"
               "Person-A,1980-01-01,1978-01-01,6,B\n"
               "Person-A,,2014-01-01,7,C\n"),
    })
    assert report["files"][role] == {"accepted": 2, "rejected": 1, "held": 4, "duplicate": 0}
    with closing(sqlite3.connect(tmp_path / "out/candidate.sqlite3")) as db:
        assert db.execute("select code,age from provisional_start order by ordinal").fetchall() == [
            ("1", 20), ("2", 21)]
        assert db.execute("select code,stop_day is null from event where role=? order by ordinal",
                          (role,)).fetchall() == [("3", 1), ("4", 0)]
        findings = dict(db.execute("select ordinal,findings from ledger where role=?", (role,)))
        assert "DT-004" in findings[5] and "END-REVERSED" in findings[5]
        assert "END-INVALID" in findings[2] and "MED-001" in findings[7]


def test_product_relationships_and_unknowns():
    pkg = validate_package({"version": "v1", "medications": {
        "01": {"label": "Alpha 20 / Beta 5", "ingredients": ["alpha", "beta"], "aliases": ["Combo"]},
        "1": {"label": "Alpha 10", "ingredients": ["alpha"]},
        "2": {"label": "Unknown", "ingredients": []},
    }})
    assert exposure_codes(pkg, ingredient="beta") == {"01"}
    assert exposure_codes(pkg, ingredient="alpha") == {"1", "01"}
    for system, code, label, kind in [
        ("RxNorm", "01", " combo ", "positive"), ("RxNorm", "1", "Alpha 20", "conflict"),
        ("RxNorm", "2", "", "unknown"), ("local", "01", "Combo", "conflict"),
        ("RxNorm", "9", "Alpha 10", "unknown"), ("", "01", "Combo", "unknown"),
    ]:
        assert classify_medication_binding(pkg, system, code, label) == kind
    with pytest.raises(ValueError):
        validate_package({"version": "v1", "medications": {
            "01": {"label": "Deprecated", "ingredients": ["alpha"], "retired": True}
        }})


def test_contradictory_condition_label_held(tmp_path):
    report = candidate(tmp_path, {
        "conditions.csv": "PATIENT,START,CODE,DESCRIPTION\nPerson-A,2010-01-01,123,wrong\n",
    }, terminology={"diagnosis": {"123": {"label": "approved"}}})
    assert report["files"]["conditions.csv"]["held"] == 1


def test_review_candidate_relationship_direction(tmp_path):
    path = tmp_path / "review.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("rrf/RXNCONSO.RRF", "".join(
            f"{i}|ENG||||||1|1|1||RXNORM|{kind}|1|term{i}||N|4096|\n"
            for i, kind in enumerate(["SCD", "SCDC", "PIN", "IN", "SCDC", "IN", "SBD"])))
        archive.writestr("rrf/RXNREL.RRF", "".join(
            f"{a}||CUI|RO|{b}||CUI|{relation}|1||RXNORM|||||4096|\n"
            for a, b, relation in [
                (1, 0, "consists_of"), (2, 1, "has_precise_ingredient"), (3, 2, "form_of"),
                (4, 0, "consists_of"), (5, 4, "has_ingredient"), (0, 6, "tradename_of"),
            ]))
    with pytest.raises(ValueError, match="release_digest"):
        product_candidates(path, "wrong", {"0"})
    items = product_candidates(path, sha256(path.read_bytes()).hexdigest(), {"0", "6", "7"})
    assert items["0"]["ingredients"] == {"3": "term3", "5": "term5"}
    assert items["6"]["generic_codes"] == ["0"] and not items["6"]["ingredients"]
    assert "7" not in items


def test_numeric_boolean_ordinal_and_source_only(tmp_path):
    config = {
        "numeric": {"lab": ["g"]}, "scales": {"lab": {"mg": "0.001"}},
        "ordinal": {"grade": {"moderate": "2"}},
        "boolean": {"flag": {"Y": "true", "N": "false"}},
    }
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    rules = load_bindings(path, sha256(path.read_bytes()).hexdigest())
    role = "observations.csv"
    body = ["lab,0.1234,mg,numeric", "flag,Y,,boolean", "grade,moderate,,ordinal",
            "lab,NaN,g,numeric", "lab,2,mL,numeric", "lab,1,,numeric", "lab,1,g,text",
            "other,9.10,private-unit,numeric", "free,private text,,text",
            "lab,0.000000000000000001,mg,numeric", "flag,unknown,,boolean"]
    result = candidate(tmp_path, {role: "PATIENT,DATE,CODE,VALUE,UNITS,TYPE\n" +
                                  "".join(f"Person-A,2010-01-01,{r}\n" for r in body)}, bindings=rules)
    assert result["source_metrics"][role]["source_only_events"] == 2
    artifact = tmp_path / "out/candidate.sqlite3"
    with closing(sqlite3.connect(artifact)) as db:
        assert db.execute("select value, units from event where role=? order by ordinal", (role,)).fetchall() == [
            ("0.0001234", "g"), ("true", None), ("2", None), (None, None), (None, None)]
        assert db.execute("select numeric_value from source_result order by ordinal").fetchall() == [
            ("9.10",), (None,)]
        assert db.execute("select count(*) from evidence_gap where reason='OBS-SOURCE'").fetchone() == (2,)
        reasons = dict(db.execute("select ordinal,reason from ledger where role=?", (role,)))
        assert all(reasons[i] == "OBS-002" for i in (4, 7, 10))
        assert all(reasons[i] == "OBS-003" for i in (5, 6))
        plan = " ".join(r[3] for r in db.execute(
            "EXPLAIN QUERY PLAN SELECT person FROM event WHERE role='observations.csv' AND code='lab'"
        ))
        assert "event_role_code_person_day" in plan
    assert b"private" not in artifact.read_bytes()


@pytest.mark.parametrize("rules", [
    {"numeric": {"x": ["g"]}, "scales": {"x": {"g": "0.001"}}},
    {"numeric": {"x": ["g"]}, "scales": {"x": {"mg": "0"}}},
    {"ordinal": {"x": {"grade": "2.5"}}}, {"boolean": {"x": {"no": "false"}}},
    {"categorical": {"x": {"A": "A"}}, "numeric": {"x": ["g"]}},
])
def test_invalid_rules_fail_closed(tmp_path, rules):
    path = tmp_path / "rules.json"
    path.write_text(json.dumps(rules))
    with pytest.raises(IntakeError, match="binding_configuration"):
        load_bindings(path, sha256(path.read_bytes()).hexdigest())
