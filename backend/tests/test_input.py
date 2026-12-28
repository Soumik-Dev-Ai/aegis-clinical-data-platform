import zipfile

import pytest

from aegis.archive import unpack
from aegis.contracts import IntakeError, Limits
from aegis.csv_profile import records

HEADERS = "ID,BIRTHDATE,COMMENT"


def test_multiline_bom_and_ordinal(tmp_path):
    file = tmp_path / "patients.csv"
    file.write_bytes(f'\ufeff{HEADERS}\r\nA,1990-01-01,"line 1\r\nline 2"\r\n'.encode())
    [(ordinal, _, cells)] = records(file, file.name)
    assert ordinal == 1
    assert cells["COMMENT"] == "line 1\r\nline 2"


@pytest.mark.parametrize(("body", "reason"), [
    ('ID,BIRTHDATE,Id\n', "headers"),
    (HEADERS + '\nA,1990-01-01,"unfinished', "csv_structure"),
    (HEADERS + '\nA,1990-01-01\n', "column_count"),
])
def test_structural_failures(tmp_path, body, reason):
    file = tmp_path / "patients.csv"
    file.write_text(body, encoding="utf-8")
    with pytest.raises(IntakeError, match=reason):
        list(records(file, file.name))


def test_record_bound_across_physical_lines(tmp_path):
    file = tmp_path / "patients.csv"
    file.write_text(HEADERS + '\nA,1990-01-01,"' + 'more\n' * 20 + '"\n')
    with pytest.raises(IntakeError, match="record_size"):
        list(records(file, file.name, Limits(record=50)))


def test_zip_layout_and_expanded_limit(tmp_path):
    archive = tmp_path / "input.zip"
    target = tmp_path / "files"
    target.mkdir()
    with zipfile.ZipFile(archive, "w") as payload:
        for name in ("patients", "conditions", "medications", "observations"):
            payload.writestr(f"folder/{name}.csv", "abc")
    unpack(archive, target)
    assert sorted(path.name for path in target.iterdir()) == [
        "conditions.csv", "medications.csv", "observations.csv", "patients.csv",
    ]
    with pytest.raises(IntakeError, match="archive_expansion"):
        unpack(archive, target, Limits(member=2))


def test_zip_rejects_unexpected_members(tmp_path):
    archive = tmp_path / "input.zip"
    with zipfile.ZipFile(archive, "w") as payload:
        for name in ("patients.csv", "conditions.csv", "medications.csv", "notes.txt"):
            payload.writestr(name, "abc")
    with pytest.raises(IntakeError, match="archive_layout"):
        unpack(archive, tmp_path)
