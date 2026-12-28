"""Opt-in scanner smoke tests using tiny interface fixtures and real signatures."""
import os
from pathlib import Path
import zipfile

import pytest

from aegis.contracts import FILES, IntakeError
from aegis.inspection import inspect_oci

HEADERS = {
    "patients.csv": "ID,BIRTHDATE",
    "conditions.csv": "PATIENT,START,CODE",
    "medications.csv": "PATIENT,START,CODE,DESCRIPTION",
    "observations.csv": "PATIENT,DATE,CODE,VALUE,UNITS",
}


@pytest.mark.skipif(not os.environ.get("AEGIS_LIVE_SCAN"), reason="Requires the qualified scanner image")
@pytest.mark.parametrize("archive", [False, True])
def test_container_scans_exact_files(tmp_path, archive):
    if archive:
        with zipfile.ZipFile(tmp_path / "archive.zip", "w", zipfile.ZIP_DEFLATED) as payload:
            for role, headers in HEADERS.items():
                payload.writestr(f"fixture/{role}", headers + "\n")
    else:
        for role, headers in HEADERS.items():
            (tmp_path / role).write_text(headers + "\n", encoding="utf-8")
    result = inspect_oci(
        tmp_path, os.environ["AEGIS_LIVE_SCAN"], Path(os.environ["AEGIS_SIGNATURES"]),
    )
    assert result["scanner"].startswith("ClamAV ")
    assert result["records"] == dict.fromkeys(FILES, 0)
    assert set(result["digests"]) == set(FILES)


@pytest.mark.skipif(not os.environ.get("AEGIS_LIVE_SCAN"), reason="Requires the qualified scanner image")
def test_container_fails_closed_without_signature_evidence(tmp_path):
    empty_signatures = tmp_path / "signatures"
    empty_signatures.mkdir()
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(IntakeError) as failure:
        inspect_oci(source, os.environ["AEGIS_LIVE_SCAN"], empty_signatures)
    assert failure.value.retryable
