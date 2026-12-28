"""A3 deterministic single-parameter sensitivity and safe attrition with disclosure checks."""
from .disclosure import PLATFORM_FLOOR, is_safe_cell


def run_threshold_sensitivity(
    evaluate_fn,
    base_defn: dict,
    thresholds: list[str],
    *,
    floor: int = PLATFORM_FLOOR,
    prior_sets: list[set[bytes]] | None = None,
) -> list[dict]:
    """Vary one observation threshold at a time, withholding unsafe cells and differences."""
    if "observation" not in base_defn or not thresholds:
        raise ValueError("observation_required")
    effective_floor = max(PLATFORM_FLOOR, floor)
    seen_sets: list[set[bytes]] = list(prior_sets or [])
    results = []
    for value in thresholds:
        variant = {
            **base_defn,
            "observation": {**base_defn["observation"], "value": str(value)},
        }
        cohort = evaluate_fn(variant)
        if is_safe_cell(cohort, seen_sets, effective_floor):
            seen_sets.append(cohort)
            results.append({"value": str(value), "status": "approved", "count": len(cohort)})
        else:
            results.append({
                "value": str(value),
                "status": "suppressed",
                "message": "Result withheld under the applicable privacy policy.",
            })
    return results


def safe_attrition_steps(
    steps: list[tuple[str, set[bytes]]],
    *,
    floor: int = PLATFORM_FLOOR,
) -> list[dict]:
    """Return cumulative distinct-patient attrition with bidirectional difference suppression."""
    effective_floor = max(PLATFORM_FLOOR, floor)
    accepted: list[set[bytes]] = []
    out = []
    for name, cohort in steps:
        if is_safe_cell(cohort, accepted, effective_floor):
            accepted.append(cohort)
            out.append({"step": name, "status": "approved", "count": len(cohort)})
        else:
            out.append({
                "step": name,
                "status": "suppressed",
                "message": "Result withheld under the applicable privacy policy.",
            })
    return out
