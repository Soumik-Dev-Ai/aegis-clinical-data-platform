from contextlib import closing
from hashlib import sha256
import json
import sqlite3

import pytest

from aegis.contracts import IntakeError
from aegis.normalize import normalize
from aegis.quality import load_bindings, review
from test_normalize import sample


def report(rows, *, unlinked=0, missing=0, mappings=0):
    role = "medications.csv"
    return {
        "profile": "test", "ruleset": "v1", "bindings": "demo",
        "files": {role: {"duplicate": 0, "held": 0}},
        "source_metrics": {role: {
            "rows": rows, "unlinked": unlinked, "missing": {"START": missing},
            "unknown_products": mappings, "instruction_like_text": 0,
        }},
    }


def test_drift_boundaries():
    assert review(report(200, unlinked=2), report(200)) == ["medications.csv:drift:unlinked"]
    assert review(report(99, unlinked=1), report(200)) == ["medications.csv:volume"]
    assert review(report(99, unlinked=1), report(99)) == []
    assert review(report(100, missing=5)) == ["medications.csv:missing:START"]
    assert review(report(100, mappings=5)) == ["medications.csv:mapping"]
    assert review(report(300), report(200)) == ["medications.csv:volume"]
    prior = report(200)
    prior["ruleset"] = "v0"
    assert review(report(200, unlinked=2), prior) == []
    assert review(report(200, unlinked=4), prior) == ["medications.csv:unlinked"]


def test_binding_approval_and_raw_category_exclusion(tmp_path):
    counts = sample(tmp_path)
    config = tmp_path / "rules.json"
    config.write_text(json.dumps({
        "numeric": {"T-1": ["u", "units"]},
        "categorical": {"T-2": {"example fixture label": "A"}},
        "medications": {"861007": ["approved fixture label"]},
    }))
    checksum = sha256(config.read_bytes()).hexdigest()
    with pytest.raises(IntakeError):
        load_bindings(config, "0" * 64)
    bindings = load_bindings(config, checksum)
    role = "observations.csv"
    (tmp_path / role).write_text(
        "PATIENT,DATE,CODE,VALUE,UNITS\n"
        "Person-A,2010-02-01,T-1,0.05001,units\n"
        "Person-A,2010-02-01,T-2,example fixture label,\n"
    )
    output = tmp_path / "output"
    output.mkdir()
    result = normalize(tmp_path, output, scope=("a", "b"), key=b"test", inspected_counts=counts,
                       trusted_systems=True, bindings=bindings)
    assert result["source_metrics"]["medications.csv"]["unknown_products"] == 3
    assert result["files"]["medications.csv"]["held"] == 2
    with closing(sqlite3.connect(output / "candidate.sqlite3")) as db:
        assert db.execute("SELECT value,units FROM event WHERE role=? ORDER BY ordinal", (role,)).fetchall() == [
            ("0.05001", "u"), ("A", None),
        ]
    assert b"example fixture label" not in (output / "candidate.sqlite3").read_bytes()


def test_locked_challenge_unit(tmp_path):
    file = tmp_path / "rules.json"
    file.write_text(json.dumps({"numeric": {"4548-4": ["%", "other"]}}))
    with pytest.raises(IntakeError, match="binding_configuration"):
        load_bindings(file, sha256(file.read_bytes()).hexdigest())
