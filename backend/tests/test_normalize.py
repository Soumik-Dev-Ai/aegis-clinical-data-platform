from datetime import date
import sqlite3

import pytest

from aegis.contracts import IntakeError
from aegis.normalize import age_at, calendar_day, exact_number, normalize


def sample(path):
    files = {
        "patients.csv": "Id,BIRTHDATE,NAME\nPerson-A,1990-01-01,Private-Name\n",
        "conditions.csv": "PATIENT,START,CODE\nPerson-A,2009-03-01,44054006\n",
        "medications.csv": (
            "PATIENT,START,CODE,DESCRIPTION\nPerson-A,,861007,private label\n"
            "Person-A,,861007,private label\nPerson-A,2008-01-01,861007,private label\n"
        ),
        "observations.csv": (
            "PATIENT,DATE,CODE,VALUE,UNITS\nPerson-A,2008-01-02T23:30:00-05:00,4548-4,5.7001,%\n"
            "absent,2009-01-01,4548-4,5.7,%\n"
        ),
    }
    for name, content in files.items():
        (path / name).write_text(content, encoding="utf-8")
    return {role: content.count("\n") - 1 for role, content in files.items()}


def test_ledger_and_privacy(tmp_path):
    source = tmp_path / "source"
    out = tmp_path / "out"
    source.mkdir()
    out.mkdir()
    counts = sample(source)
    report = normalize(source, out, scope=("workspace", "lineage"), key=b"key",
                       inspected_counts=counts, trusted_systems=True)
    assert report["files"]["medications.csv"] == {
        "accepted": 1, "rejected": 1, "duplicate": 1, "held": 0,
    }
    artifact = out / "candidate.sqlite3"
    with sqlite3.connect(artifact) as database:
        assert database.execute(
            "SELECT reason,duplicate_of FROM ledger WHERE role='medications.csv' ORDER BY ordinal"
        ).fetchall() == [("MED-001", None), ("DUP-001", 1), ("OK", None)]
        assert database.execute(
            "SELECT age FROM event WHERE role='medications.csv'"
        ).fetchone() == (18,)
        assert database.execute(
            "SELECT value,units FROM event WHERE role='observations.csv'"
        ).fetchall() == [("5.7001", "%")]
    for fragment in (b"Person-A", b"Private-Name", b"private label", b"1990-01-01"):
        assert fragment not in artifact.read_bytes()
    assert not (out / "identity-work.sqlite3").exists()


def test_conflicting_identity_recomputes_parent(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    out = tmp_path / "out"
    out.mkdir()
    counts = sample(source)
    with (source / "patients.csv").open("a") as patient:
        patient.write("Person-A,1991-01-01,Other\n")
    counts["patients.csv"] += 1
    report = normalize(source, out, scope=("w", "l"), key=b"key",
                       inspected_counts=counts, trusted_systems=True)
    assert report["files"]["patients.csv"]["held"] == 2
    assert report["files"]["conditions.csv"]["held"] == 1


def test_reconciliation_mismatch(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    sample(source)
    with pytest.raises(IntakeError, match="reconciliation"):
        normalize(source, tmp_path, scope=("w", "l"), key=b"key", inspected_counts={})


def test_dates_and_exact_decimal():
    assert calendar_day("2020-05-12T23:45:00-05:00") == date(2020, 5, 12)
    assert age_at(date(2000, 2, 29), date(2018, 2, 28)) == 17
    assert age_at(date(2000, 2, 29), date(2018, 3, 1)) == 18
    assert exact_number("0005.7001") == "5.7001"
    with pytest.raises(ValueError):
        exact_number("5." + "0" * 19)
