"""Controlled stress case using only the existing in-test rows."""
import os
from time import perf_counter

import pytest

from aegis.csv_profile import records
from aegis.normalize import normalize
from test_normalize import sample


@pytest.mark.skipif(os.environ.get("AEGIS_VOLUME_TEST") != "1", reason="Opt-in disk and throughput check")
def test_disk_backed_ordinals_at_volume(tmp_path):
    counts = sample(tmp_path)
    name = "observations.csv"
    path = tmp_path / name
    header, example, _ = path.read_text().splitlines()
    with path.open("w", encoding="utf-8", newline="") as file:
        file.write(header + ",ENCOUNTER\n")
        for index in range(100_000):
            file.write(f"{example},{index}\n")
            if index % 20 == 0:
                file.write(f"{example},{index}\n")
    before = perf_counter()
    counts[name] = sum(1 for _ in records(path, name))
    parsed = perf_counter()
    output = tmp_path / "private"
    output.mkdir()
    report = normalize(tmp_path, output, scope=("load", "test"), key=b"test-only",
                       inspected_counts=counts, trusted_systems=True)
    finished = perf_counter()
    assert counts[name] == 105_000
    assert report["files"][name] == {"accepted": 100_000, "duplicate": 5_000, "held": 0, "rejected": 0}
    print(f"CSV pass {parsed - before:.3f}s, normalize {finished - parsed:.3f}s, "
          f"artifact {(output / 'candidate.sqlite3').stat().st_size} bytes")
    try:
        import psutil
    except ImportError:
        return
    memory = psutil.Process().memory_info()
    if hasattr(memory, "peak_wset"):
        print(f"Peak test process working set {memory.peak_wset} bytes")
