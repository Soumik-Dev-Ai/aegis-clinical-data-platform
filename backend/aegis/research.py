"""Typed cohort definition validation, evidence assessment, and dual evaluation."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json

from django.db.models import Min

from .normalize import exact_number
from .quality import CODE
from .terminology import exposure_codes

OPERATORS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "=": lambda a, b: a == b,
}


class DefinitionError(Exception):
    def __init__(self, reason: str, field: str = ""):
        super().__init__(reason)
        self.reason = reason
        self.field = field


def validate_definition(raw: dict) -> tuple[dict, str, str]:
    """Normalize and validate a typed research definition without scanning patient data."""
    if not isinstance(raw, dict):
        raise DefinitionError("invalid_definition")
    allowed_top = {"population", "diagnosis", "exposure", "age", "observation"}
    extra = set(raw) - allowed_top
    if extra:
        raise DefinitionError("unsupported_field", sorted(extra)[0])
    if raw.get("population", "distinct_patients") != "distinct_patients":
        raise DefinitionError("unsupported_population", "population")

    defn: dict = {"population": "distinct_patients"}
    predicates = 0

    if "diagnosis" in raw and raw["diagnosis"] is not None:
        diag = raw["diagnosis"]
        if not isinstance(diag, dict) or not set(diag) <= {"system", "code", "timing"}:
            raise DefinitionError("invalid_diagnosis", "diagnosis")
        code = str(diag.get("code", "")).strip()
        if diag.get("system") != "SNOMED_CT" or not CODE.fullmatch(code):
            raise DefinitionError("unsupported_diagnosis_code", "diagnosis.code")
        if diag.get("timing", "any") != "any":
            raise DefinitionError("unsupported_diagnosis_timing", "diagnosis.timing")
        defn["diagnosis"] = {"system": "SNOMED_CT", "code": code, "timing": "any"}
        predicates += 2

    if "exposure" in raw and raw["exposure"] is not None:
        exp = raw["exposure"]
        if not isinstance(exp, dict):
            raise DefinitionError("invalid_exposure", "exposure")
        if exp.get("occurrence", "first_recorded") != "first_recorded":
            raise DefinitionError("unsupported_occurrence", "exposure.occurrence")
        if "ingredient" in exp and set(exp) <= {"ingredient", "occurrence"}:
            ing = str(exp["ingredient"]).strip().lower()
            if not ing or len(ing) > 64:
                raise DefinitionError("invalid_ingredient", "exposure.ingredient")
            defn["exposure"] = {"ingredient": ing, "occurrence": "first_recorded"}
        elif "code" in exp and set(exp) <= {"system", "code", "occurrence"}:
            code = str(exp["code"]).strip()
            if exp.get("system") != "RXNORM" or not CODE.fullmatch(code):
                raise DefinitionError("unsupported_exposure_code", "exposure.code")
            defn["exposure"] = {"system": "RXNORM", "code": code, "occurrence": "first_recorded"}
        else:
            raise DefinitionError("invalid_exposure", "exposure")
        predicates += 2

    if "age" in raw and raw["age"] is not None:
        if "exposure" not in defn:
            raise DefinitionError("age_requires_exposure", "age")
        age = raw["age"]
        if not isinstance(age, dict) or set(age) != {"at", "min_years"}:
            raise DefinitionError("invalid_age", "age")
        years = age.get("min_years")
        if age.get("at") != "exposure" or type(years) is not int or not 0 <= years <= 130:
            raise DefinitionError("invalid_age_bound", "age.min_years")
        defn["age"] = {"at": "exposure", "min_years": years}
        predicates += 1

    if "observation" in raw and raw["observation"] is not None:
        obs = raw["observation"]
        allowed_obs = {
            "system", "code", "unit", "operator", "value",
            "relative_to", "min_days", "max_days", "min_events",
        }
        if not isinstance(obs, dict) or not set(obs) <= allowed_obs:
            raise DefinitionError("invalid_observation", "observation")
        code = str(obs.get("code", "")).strip()
        unit = str(obs.get("unit", "")).strip()
        op = obs.get("operator")
        if obs.get("system") != "LOINC" or not CODE.fullmatch(code):
            raise DefinitionError("unsupported_observation_code", "observation.code")
        if not unit or len(unit) > 32:
            raise DefinitionError("invalid_unit", "observation.unit")
        if op not in OPERATORS:
            raise DefinitionError("unsupported_operator", "observation.operator")
        raw_val = obs.get("value")
        if not isinstance(raw_val, str):
            raise DefinitionError("decimal_string_required", "observation.value")
        try:
            canonical_val = exact_number(raw_val)
            Decimal(canonical_val)
        except (ValueError, InvalidOperation) as exc:
            raise DefinitionError("invalid_decimal", "observation.value") from exc
        rel = obs.get("relative_to", "exposure" if "exposure" in defn else "any")
        if rel not in ("exposure", "any") or (rel == "exposure" and "exposure" not in defn):
            raise DefinitionError("invalid_time_anchor", "observation.relative_to")
        min_days = obs.get("min_days")
        max_days = obs.get("max_days")
        for key, bound in (("min_days", min_days), ("max_days", max_days)):
            if bound is not None and (type(bound) is not int or abs(bound) > 100_000):
                raise DefinitionError("invalid_day_bound", f"observation.{key}")
        if rel == "any" and (min_days is not None or max_days is not None):
            raise DefinitionError("window_requires_anchor", "observation.relative_to")
        if min_days is not None and max_days is not None and min_days > max_days:
            raise DefinitionError("contradictory_day_bounds", "observation")
        if obs.get("min_events", 1) != 1:
            raise DefinitionError("unsupported_min_events", "observation.min_events")
        defn["observation"] = {
            "system": "LOINC", "code": code, "unit": unit, "operator": op,
            "value": canonical_val, "relative_to": rel,
            "min_days": min_days, "max_days": max_days, "min_events": 1,
        }
        predicates += 5

    if not any(k in defn for k in ("diagnosis", "exposure", "observation")):
        raise DefinitionError("filter_required")
    if predicates > 12:
        raise DefinitionError("complexity_limit")

    semantic_hash = sha256(json.dumps(defn, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return defn, semantic_hash, explain_definition(defn)


def explain_definition(defn: dict) -> str:
    parts = ["Count distinct accepted patients"]
    if "diagnosis" in defn:
        d = defn["diagnosis"]
        parts.append(f"with {d['system']} {d['code']} on any recorded date")
    if "exposure" in defn:
        e = defn["exposure"]
        target = f"ingredient {e['ingredient']}" if "ingredient" in e else f"{e['system']} {e['code']}"
        clause = f"earliest recorded START of {target}"
        if "age" in defn:
            clause += f" at completed age >= {defn['age']['min_years']}"
        parts.append("and " + clause if len(parts) > 1 else clause)
    if "observation" in defn:
        o = defn["observation"]
        timing = ""
        if o["relative_to"] == "exposure":
            lo = o["min_days"]
            hi = o["max_days"]
            if lo is not None and hi is not None:
                timing = f" within {lo}..{hi} written calendar days after index exposure"
            elif lo is not None:
                timing = f" at least {lo} written calendar day(s) after index exposure"
            elif hi is not None:
                timing = f" at most {hi} written calendar day(s) after index exposure"
        clause = f"at least one {o['system']} {o['code']} measurement {o['operator']} {o['value']} {o['unit']}{timing}"
        parts.append("and " + clause if len(parts) > 1 else clause)
    return " ".join(parts) + "."


def assess_evidence(snapshot, defn: dict, terminology_rules: dict) -> tuple[str | None, list[str]]:
    """Return (blocking_domain_reason, warnings) for the snapshot and question (DEC-R25)."""
    from django.conf import settings
    from intake.models import SnapshotEvidenceGap, SnapshotEvent

    if (not snapshot.capabilities.get("dictionary_approved", False) and
            not getattr(settings, "AEGIS_ALLOW_DRAFT_TERMINOLOGY", False)):
        return "terminology_approval_required", []

    gaps = SnapshotEvidenceGap.objects.filter(snapshot=snapshot)
    if "age" in defn:
        if gaps.filter(role="patients.csv", reason__in=("PAT-002", "PAT-003", "DT-003")).exists():
            return "patient_age_evidence_unavailable", []
    if gaps.filter(role="patients.csv", reason="PAT-003").exists():
        return "patient_identity_evidence_unavailable", []

    if "diagnosis" in defn:
        dcode = defn["diagnosis"]["code"]
        if dcode not in terminology_rules.get("diagnosis", {}):
            return "unsupported_diagnosis_vocabulary", []
        if gaps.filter(role="conditions.csv", code__in=(dcode, "")).exists():
            return "diagnosis_evidence_unavailable", []

    if "exposure" in defn:
        exp = defn["exposure"]
        codes = exposure_codes(
            terminology_rules, ingredient=exp.get("ingredient"), code=exp.get("code"),
        )
        if not codes:
            return "exposure_vocabulary_unavailable", []
        if snapshot.coverage.get("unknown_rows", 0) > 0 or snapshot.coverage.get("conflicting_rows", 0) > 0:
            return "medication_coverage_incomplete", []
        # Any unresolved medication gap on a target, unknown, or blank code can alter earliest exposure.
        med_gaps = gaps.filter(role="medications.csv").values_list("code", "reason")
        meds_dict = terminology_rules.get("medications", {})
        for gcode, _ in med_gaps:
            if not gcode or gcode in codes or gcode not in meds_dict:
                return "exposure_evidence_unavailable", []

    if "observation" in defn:
        obs = defn["observation"]
        term_obs = terminology_rules.get("observations", {}).get(obs["code"])
        if not term_obs or term_obs["unit"] != obs["unit"]:
            return "observation_vocabulary_unavailable", []
        if gaps.filter(role="observations.csv", code__in=(obs["code"], "")).exists():
            return "observation_evidence_unavailable", []
        # Check if any stored observations for this code have incompatible units not caught by gap
        if SnapshotEvent.objects.filter(
            snapshot=snapshot, role="observations.csv", code=obs["code"],
        ).exclude(units=obs["unit"]).exists():
            return "observation_unit_evidence_unavailable", []

    return None, []


def evaluate_primary_sql(snapshot, defn: dict, terminology_rules: dict) -> set[bytes]:
    """Person-grain SQL evaluator over SnapshotPatient / SnapshotEvent."""
    from intake.models import SnapshotEvent, SnapshotPatient

    candidates: set[bytes] | None = None

    if "diagnosis" in defn:
        dcode = defn["diagnosis"]["code"]
        candidates = set(
            bytes(p) for p in SnapshotEvent.objects.filter(
                snapshot=snapshot, role="conditions.csv", code=dcode,
            ).values_list("person", flat=True).distinct()
        )
        if not candidates:
            return set()

    first_day_map: dict[bytes, int] = {}
    if "exposure" in defn:
        exp = defn["exposure"]
        codes = exposure_codes(
            terminology_rules, ingredient=exp.get("ingredient"), code=exp.get("code"),
        )
        if not codes:
            return set()
        med_qs = SnapshotEvent.objects.filter(
            snapshot=snapshot, role="medications.csv", code__in=codes,
        )
        if candidates is not None and len(candidates) <= 500:
            med_qs = med_qs.filter(person__in=candidates)
        # Step 1: Earliest START across ALL ages before filtering age (R01/R02).
        earliest = {
            bytes(row["person"]): row["first_day"]
            for row in med_qs.values("person").annotate(first_day=Min("start_day"))
            if candidates is None or bytes(row["person"]) in candidates
        }
        if not earliest:
            return set()

        if "age" in defn:
            min_age = defn["age"]["min_years"]
            age_qs = SnapshotEvent.objects.filter(
                snapshot=snapshot, role="medications.csv", code__in=codes,
            )
            if len(earliest) <= 500:
                age_qs = age_qs.filter(person__in=earliest.keys())
            passed: dict[bytes, int] = {}
            for person, sday, age in age_qs.values_list("person", "start_day", "age").iterator(chunk_size=5000):
                p = bytes(person)
                if earliest.get(p) == sday and age is not None and age >= min_age:
                    passed[p] = sday
            first_day_map = passed
        else:
            first_day_map = earliest
        candidates = set(first_day_map)
        if not candidates:
            return set()

    if "observation" in defn:
        obs = defn["observation"]
        cmp_fn = OPERATORS[obs["operator"]]
        threshold = Decimal(obs["value"])
        obs_qs = SnapshotEvent.objects.filter(
            snapshot=snapshot, role="observations.csv", code=obs["code"], units=obs["unit"],
        )
        if candidates is not None and len(candidates) <= 500:
            obs_qs = obs_qs.filter(person__in=candidates)
        lo = obs["min_days"]
        hi = obs["max_days"]
        matched: set[bytes] = set()
        for person, sday, val_text in obs_qs.values_list("person", "start_day", "value_text").iterator(chunk_size=5000):
            p = bytes(person)
            if (candidates is not None and p not in candidates) or p in matched:
                continue
            if obs["relative_to"] == "exposure":
                delta = sday - first_day_map[p]
                if (lo is not None and delta < lo) or (hi is not None and delta > hi):
                    continue
            try:
                if val_text and cmp_fn(Decimal(val_text), threshold):
                    matched.add(p)
            except InvalidOperation:
                continue
        return matched

    if candidates is not None:
        return candidates
    return set(
        bytes(p) for p in SnapshotPatient.objects.filter(snapshot=snapshot).values_list("person", flat=True)
    )


def evaluate_reference_python(snapshot, defn: dict, terminology_rules: dict) -> set[bytes]:
    """Independent row-streaming Python evaluator that shares no SQL aggregation with primary."""
    from django.db.models import Q
    from intake.models import SnapshotEvent, SnapshotPatient

    patients = {
        bytes(p) for p in SnapshotPatient.objects.filter(snapshot=snapshot).values_list("person", flat=True)
    }
    if not any(k in defn for k in ("diagnosis", "exposure", "observation")):
        return patients

    exp_codes = set()
    if "exposure" in defn:
        exp = defn["exposure"]
        exp_codes = exposure_codes(
            terminology_rules, ingredient=exp.get("ingredient"), code=exp.get("code"),
        )
    diag_code = defn["diagnosis"]["code"] if "diagnosis" in defn else None
    obs_def = defn.get("observation")

    # Pre-filter only the requested (role, code) slices so reference evaluation stays independent
    # of SQL aggregation while avoiding full-snapshot scans across millions of unrelated events.
    event_filter = Q()
    if diag_code:
        event_filter |= Q(role="conditions.csv", code=diag_code)
    if exp_codes:
        event_filter |= Q(role="medications.csv", code__in=exp_codes)
    if obs_def:
        event_filter |= Q(role="observations.csv", code=obs_def["code"], units=obs_def["unit"])
    if not event_filter:
        return set()

    events = SnapshotEvent.objects.filter(snapshot=snapshot).filter(event_filter).values_list(
        "role", "person", "start_day", "code", "value_text", "units", "age",
    )
    diag_people: set[bytes] = set()
    meds_by_person: dict[bytes, list[tuple[int, int | None]]] = defaultdict(list)
    obs_by_person: dict[bytes, list[tuple[int, str, str]]] = defaultdict(list)

    for role, person, sday, code, val_text, units, age in events.iterator(chunk_size=5000):
        p = bytes(person)
        if p not in patients:
            continue
        if role == "conditions.csv" and diag_code and code == diag_code:
            diag_people.add(p)
        elif role == "medications.csv" and exp_codes and code in exp_codes:
            meds_by_person[p].append((sday, age))
        elif role == "observations.csv" and obs_def and code == obs_def["code"] and units == obs_def["unit"]:
            obs_by_person[p].append((sday, val_text, units))

    result: set[bytes] = set()
    for p in patients:
        if diag_code and p not in diag_people:
            continue
        index_day = None
        if "exposure" in defn:
            rows = meds_by_person.get(p)
            if not rows:
                continue
            rows.sort(key=lambda item: item[0])
            index_day, index_age = rows[0]
            if "age" in defn and (index_age is None or index_age < defn["age"]["min_years"]):
                continue
        if obs_def:
            cmp_fn = OPERATORS[obs_def["operator"]]
            threshold = Decimal(obs_def["value"])
            lo, hi = obs_def["min_days"], obs_def["max_days"]
            ok = False
            for sday, val_text, _ in obs_by_person.get(p, ()):
                if obs_def["relative_to"] == "exposure":
                    delta = sday - index_day
                    if (lo is not None and delta < lo) or (hi is not None and delta > hi):
                        continue
                try:
                    if val_text and cmp_fn(Decimal(val_text), threshold):
                        ok = True
                        break
                except InvalidOperation:
                    continue
            if not ok:
                continue
        result.add(p)
    return result
