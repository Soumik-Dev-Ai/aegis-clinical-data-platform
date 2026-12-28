import json
from types import SimpleNamespace

import pytest

from aegis.contracts import IntakeError
from aegis.inspection import inspect_oci


@pytest.mark.parametrize("version,allowed", [
    ("1.4.6", False), ("1.4.7", True), ("1.5.4", False), ("1.5.5", True), ("1.6.0", False),
])
def test_clear_requires_reviewed_engine(monkeypatch, tmp_path, version, allowed):
    from aegis.contracts import FILES, POLICY
    evidence = {"status": "clear", "policy": POLICY, "scanner": f"ClamAV {version}/123",
                "digests": dict.fromkeys(FILES, "a" * 64), "records": dict.fromkeys(FILES, 1)}
    monkeypatch.setattr("aegis.inspection.subprocess.run", lambda *args, **kwargs:
                        SimpleNamespace(stdout=json.dumps(evidence).encode(), returncode=0))
    if allowed:
        assert inspect_oci(tmp_path, "example:local", tmp_path) == evidence
    else:
        with pytest.raises(IntakeError, match="scanner_version") as failure:
            inspect_oci(tmp_path, "example:local", tmp_path)
        assert failure.value.retryable


def test_container_failure_is_pending(monkeypatch, tmp_path):
    monkeypatch.setattr("aegis.inspection.subprocess.run", lambda *args, **kwargs:
                        SimpleNamespace(stdout=b"", returncode=125))
    with pytest.raises(IntakeError, match="inspection_unavailable") as failure:
        inspect_oci(tmp_path, "example:local", tmp_path)
    assert failure.value.retryable


def test_incomplete_verdict_cannot_clear(monkeypatch, tmp_path):
    def incomplete(command, **kwargs):
        assert "--network=none" in command
        assert "--read-only" in command
        assert "--cap-drop=ALL" in command
        assert "--pull=never" in command
        assert all("docker.sock" not in part for part in command)
        return SimpleNamespace(stdout=json.dumps({"status": "clear"}).encode(), returncode=0)
    monkeypatch.setattr("aegis.inspection.subprocess.run", incomplete)
    with pytest.raises(IntakeError, match="inspection_incomplete"):
        inspect_oci(tmp_path, "example:local", tmp_path)
