"""Bounded streaming CSV parser shared by inspection and trusted processing."""
import csv
from pathlib import Path

from .contracts import FILES, IntakeError, Limits


class RecordLines:
    """Cap bytes across the physical lines consumed for one logical record."""

    def __init__(self, stream, maximum):
        self.stream = stream
        self.maximum = maximum
        self.used = 0
        self.first = True

    def __iter__(self):
        return self

    def __next__(self):
        line = self.stream.readline(self.maximum - self.used + 1)
        if not line:
            self.used = 0
            raise StopIteration
        self.used += len(line)
        if self.used > self.maximum:
            raise IntakeError("record_size")
        encoding = "utf-8-sig" if self.first else "utf-8"
        self.first = False
        return line.decode(encoding)


def records(path: Path, role: str, limits: Limits = Limits()):
    """Yield a stable ordinal, the original cells and their named bindings."""
    if path.stat().st_size > limits.member:
        raise IntakeError("transfer_size")
    try:
        with path.open("rb") as source:
            lines = RecordLines(source, limits.record)
            reader = csv.reader(lines, strict=True)
            headers = next(reader, [])
            _check_cells(headers, limits)
            # Fold ASCII only. Source identifiers and code punctuation are preserved.
            names = [header.strip(" \t\r\n\v\f").upper() for header in headers]
            if (not all(header.isascii() for header in headers) or
                    "" in names or len(names) != len(set(names)) or
                    not set(FILES[role]).issubset(names)):
                raise IntakeError("headers")
            lines.used = 0
            for ordinal, row in enumerate(reader, 1):
                if ordinal > limits.rows:
                    raise IntakeError("row_limit")
                _check_cells(row, limits)
                if row and len(row) != len(names):
                    raise IntakeError("column_count")
                yield ordinal, row, dict(zip(names, row))
                lines.used = 0
    except (csv.Error, UnicodeError) as exc:
        raise IntakeError("csv_structure") from exc


def _check_cells(cells, limits):
    if len(cells) > limits.columns or any(
        len(value.encode("utf-8")) > limits.field for value in cells
    ):
        raise IntakeError("field_limit")
    if any("\x00" in cell for cell in cells):
        raise IntakeError("csv_structure")
