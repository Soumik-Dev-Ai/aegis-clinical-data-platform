"""A1 deterministic per-person date shifting and invariance verification."""
import hmac
import json

MIN_SHIFT_DAYS = 30
MAX_SHIFT_DAYS = 365


def person_offset_days(key: bytes, scope: tuple[str, str], person: bytes) -> int:
    """Return a stable, nonzero offset in [-365..-30] U [30..365] for one scoped person."""
    seed = hmac.digest(key, json.dumps(["date-shift-v1", *scope]).encode("utf-8"), "sha256")
    digest = hmac.digest(seed, person, "sha256")
    raw = int.from_bytes(digest[:8], "big")
    span = MAX_SHIFT_DAYS - MIN_SHIFT_DAYS + 1
    magnitude = MIN_SHIFT_DAYS + (raw % span)
    return magnitude if (digest[8] & 1) == 0 else -magnitude


def shift_day(day: int | None, offset: int) -> int | None:
    """Shift an integer calendar-day ordinal while preserving NULL endpoints."""
    return None if day is None else day + offset


def shift_event_rows(
    rows: list[tuple[bytes, int, int | None, int | None]],
    *,
    key: bytes,
    scope: tuple[str, str],
) -> tuple[list[tuple[bytes, int, int | None, int | None]], dict[bytes, int]]:
    """Shift (person, start_day, stop_day, age) rows preserving original completed age."""
    offsets: dict[bytes, int] = {}
    shifted = []
    for person, start_day, stop_day, age in rows:
        off = offsets.get(person)
        if off is None:
            off = person_offset_days(key, scope, person)
            offsets[person] = off
        shifted.append((person, start_day + off, shift_day(stop_day, off), age))
    return shifted, offsets


def verify_shifted_equivalence(
    original_members: set[bytes],
    shifted_members: set[bytes],
    *,
    original_intervals: dict[bytes, tuple[int, ...]] | None = None,
    shifted_intervals: dict[bytes, tuple[int, ...]] | None = None,
) -> dict:
    """Verify exact member-set and optional interval equivalence across timelines."""
    members_match = original_members == shifted_members
    intervals_match = (
        True if original_intervals is None or shifted_intervals is None
        else original_intervals == shifted_intervals
    )
    return {
        "verified": members_match and intervals_match,
        "members_match": members_match,
        "intervals_match": intervals_match,
        "member_count_original": len(original_members),
        "member_count_shifted": len(shifted_members),
        "symmetric_diff_count": len(original_members ^ shifted_members),
    }
