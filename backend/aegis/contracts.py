"""C1 input profile and safe error vocabulary."""
from dataclasses import dataclass

FILES = {
    "patients.csv": ("ID", "BIRTHDATE"),
    "conditions.csv": ("PATIENT", "START", "CODE"),
    "medications.csv": ("PATIENT", "START", "CODE", "DESCRIPTION"),
    "observations.csv": ("PATIENT", "DATE", "CODE", "VALUE", "UNITS"),
}

SYSTEMS = {
    "conditions.csv": ("snomed_ct", "snomed ct", "snomed-ct"),
    "medications.csv": ("rxnorm",),
    "observations.csv": ("loinc",),
}

MIB = 1024 * 1024
PART_BYTES = 8 * MIB
POLICY = "sandbox-v1"
RULESET = "clinical-intake-v2"


@dataclass(frozen=True)
class Limits:
    member: int = 384 * MIB
    total: int = 512 * MIB
    ratio: int = 100
    field: int = 65536
    record: int = MIB
    columns: int = 128
    rows: int = 10_000_000


class IntakeError(Exception):
    def __init__(self, reason: str, *, retryable: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.retryable = retryable
