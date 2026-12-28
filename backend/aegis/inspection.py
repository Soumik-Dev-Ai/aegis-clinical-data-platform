"""Run inspection in a disposable network-denied OCI container."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import subprocess
import uuid

from .contracts import FILES, IntakeError, Limits, POLICY


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def verify_digests(directory: Path, expected: dict[str, str]) -> None:
    for name, checksum in expected.items():
        if digest(directory / name) != checksum:
            raise IntakeError("object_integrity")


def supported_scanner(version: str) -> bool:
    match = re.fullmatch(r"ClamAV 1\.(4|5)\.(\d{1,5})(?:/\d{1,12}(?:/.*)?)?", version)
    return bool(match and int(match[2]) >= {"4": 7, "5": 5}[match[1]])


def inspect_oci(directory: Path, image: str, signatures: Path) -> dict:
    if not image or image.startswith("-") or not signatures.is_dir():
        raise IntakeError("inspection_unavailable", retryable=True)
    directory = directory.resolve()
    signatures = signatures.resolve()
    if any(char in str(path) for path in (directory, signatures) for char in ('"', ',')):
        raise IntakeError("inspection_unavailable", retryable=True)
    container = f"aegis-inspect-{uuid.uuid4().hex}"
    command = [
        "docker", "run", "--pull=never", "--rm", "--name", container,
        "--network=none", "--read-only", "--user=65532:65532",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--cpus=2",
        "--memory=4g", "--memory-swap=4g", "--pids-limit=64",
        "--log-driver=none", "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=3g",
        "--mount", f"type=bind,src={directory},dst=/input,readonly",
        "--mount", f"type=bind,src={signatures},dst=/signatures,readonly",
        image,
    ]
    try:
        completed = subprocess.run(command, capture_output=True, check=False, timeout=1200)
    except subprocess.TimeoutExpired as exc:
        try:
            subprocess.run(
                ["docker", "kill", container], capture_output=True, timeout=15, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
        raise IntakeError("inspection_timeout", retryable=True) from exc
    except OSError as exc:
        raise IntakeError("inspection_unavailable", retryable=True) from exc
    try:
        result = json.loads(completed.stdout)
        if type(result) is not dict:
            raise TypeError
    except (ValueError, TypeError) as exc:
        raise IntakeError("inspection_unavailable", retryable=True) from exc
    if result.get("status") == "blocked" and completed.returncode == 2:
        reasons = {
            "threat_detected", "archive_layout", "archive_format", "archive_expansion",
            "transfer_size", "headers", "column_count", "csv_structure", "record_size",
            "field_limit", "row_limit",
        }
        reason = result.get("reason")
        raise IntakeError(reason if isinstance(reason, str) and reason in reasons else "inspection_rejected")
    if result.get("status") == "pending" and completed.returncode == 3:
        reason = result.get("reason")
        raise IntakeError(
            reason if reason in ("scanner_version", "scanner_freshness", "inspection_incomplete", "inspection_timeout")
            else "inspection_incomplete",
            retryable=True,
        )
    scanner = result.get("scanner")
    if (completed.returncode or result.get("status") != "clear" or
            result.get("policy") != POLICY or not isinstance(result.get("digests"), dict) or
            set(result["digests"]) != set(FILES) or not isinstance(result.get("records"), dict) or
            set(result["records"]) != set(FILES) or not isinstance(scanner, str) or
            not re.fullmatch(r"ClamAV [0-9.]{1,20}/[0-9]{1,12}", scanner)):
        raise IntakeError("inspection_incomplete", retryable=True)
    if (any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
            for value in result["digests"].values()) or
            any(type(value) is not int or not 0 <= value <= Limits().rows
                for value in result["records"].values())):
        raise IntakeError("inspection_incomplete", retryable=True)
    if not supported_scanner(scanner):
        raise IntakeError("scanner_version", retryable=True)
    return {key: result[key] for key in ("status", "policy", "scanner", "digests", "records")}
