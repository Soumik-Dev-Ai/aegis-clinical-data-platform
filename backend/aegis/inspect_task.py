"""Container entry point. stdout carries only sanitized inspection evidence."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile

from .archive import unpack
from .contracts import FILES, IntakeError, POLICY
from .csv_profile import records
from .inspection import digest, supported_scanner

SIGNATURES = Path("/signatures")


def scanner_version() -> str:
    version = subprocess.run(
        ["clamscan", f"--database={SIGNATURES}", "--version"],
        capture_output=True, text=True, check=True, timeout=15,
    ).stdout.strip()
    match = re.fullmatch(r"ClamAV ([0-9.]+)/(\d+)/(.*)", version)
    if not match:
        raise IntakeError("scanner_freshness", retryable=True)
    if not supported_scanner(version):
        raise IntakeError("scanner_version", retryable=True)
    now = datetime.now(timezone.utc)
    published = datetime.strptime(match[3], "%a %b %d %H:%M:%S %Y").replace(tzinfo=timezone.utc)
    updated = datetime.fromtimestamp((SIGNATURES / "update.ok").stat().st_mtime, timezone.utc)
    if not (timedelta() <= now - published <= timedelta(hours=48) and
            timedelta() <= now - updated <= timedelta(hours=24)):
        raise IntakeError("scanner_freshness", retryable=True)
    return f"ClamAV {match[1]}/{match[2]}"


def scan(paths: list[Path]) -> None:
    result = subprocess.run(
        [
            "clamscan", f"--database={SIGNATURES}", "--max-filesize=600M",
            "--max-scansize=1200M", "--alert-exceeds-max=yes",
            "--heuristic-alerts=yes", "--alert-encrypted=yes",
            "--max-recursion=4", "--max-files=10", "--max-scantime=600000",
            "--", *(str(path) for path in paths),
        ],
        capture_output=True, text=True, check=False, timeout=660,
    )
    if result.returncode == 1:
        if "Heuristics.Limits.Exceeded" in result.stdout:
            raise IntakeError("inspection_incomplete", retryable=True)
        raise IntakeError("threat_detected")
    scanned = re.search(r"^Scanned files:\s+(\d+)\s*$", result.stdout, re.MULTILINE)
    if (result.returncode or result.stderr.strip() or not scanned or
            int(scanned[1]) != len(paths) or
            not re.search(r"^Infected files:\s+0\s*$", result.stdout, re.MULTILINE)):
        raise IntakeError("inspection_incomplete", retryable=True)


def _parser_timeout(*_):
    raise IntakeError("inspection_timeout", retryable=True)


def inspect(directory: Path) -> dict:
    # This module runs only inside the Linux inspection image.
    signal.signal(signal.SIGALRM, _parser_timeout)
    scanner = scanner_version()
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        extracted = Path(folder)
        source_archive = directory / "archive.zip"
        paths = []
        signal.alarm(900)
        if source_archive.is_file():
            unpack(source_archive, extracted)
            paths.append(source_archive)
            directory = extracted
        paths.extend(directory / role for role in FILES)
        remaining = signal.alarm(0)
        scan(paths)
        signal.alarm(max(1, remaining))
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
        return {
            "status": "clear", "policy": POLICY, "scanner": scanner,
            "digests": {role: digest(directory / role) for role in FILES},
            "records": {
                role: sum(1 for _ in records(directory / role, role)) for role in FILES
            },
        }


def main() -> int:
    try:
        print(json.dumps(inspect(Path("/input"))))
        return 0
    except IntakeError as exc:
        print(json.dumps({
            "status": "pending" if exc.retryable else "blocked", "reason": exc.reason,
        }))
        return 3 if exc.retryable else 2
    except (OSError, ValueError, subprocess.SubprocessError, MemoryError):
        print(json.dumps({"status": "pending", "reason": "inspection_incomplete"}))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
