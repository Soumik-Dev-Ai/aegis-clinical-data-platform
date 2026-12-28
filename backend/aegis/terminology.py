"""Offline clinical terminology validation, coverage, and catalog lookup."""
from hashlib import sha256
import json
from pathlib import Path

from .contracts import IntakeError
from .quality import CODE

BUILTIN_DRAFT = {
    "version": "challenge-terms-v1-draft",
    "diagnosis": {
        "44054006": {"system": "SNOMED_CT", "label": "Diabetes mellitus"},
    },
    "medications": {
        "861007": {"ingredients": ["metformin"], "label": "Metformin hydrochloride 500 mg oral tablet"},
        "861010": {"ingredients": ["metformin"], "label": "Metformin hydrochloride 850 mg oral tablet"},
        "861004": {"ingredients": ["metformin"], "label": "Metformin hydrochloride 1000 mg oral tablet"},
        "860975": {"ingredients": ["metformin"], "label": "Metformin hydrochloride 500 mg extended release oral tablet"},
        "860981": {"ingredients": ["metformin"], "label": "Metformin hydrochloride 750 mg extended release oral tablet"},
        "861819": {
            "ingredients": ["metformin", "sitagliptin"],
            "label": "Metformin hydrochloride 500 mg / sitagliptin 50 mg oral tablet",
        },
        "314076": {"ingredients": ["lisinopril"], "label": "Lisinopril 10 mg oral tablet"},
    },
    "observations": {
        "4548-4": {"system": "LOINC", "label": "Hemoglobin A1c/Hemoglobin.total in Blood", "unit": "%"},
    },
}

# Historical test vocabulary only. No alias outside the selected package is assumed.
for _term in BUILTIN_DRAFT["medications"].values():
    _term["aliases"] = ["/".join(_term["ingredients"])]
BUILTIN_DRAFT["medications"]["860975"]["aliases"].append("Metformin ER")


def package_digest(rules: dict) -> str:
    return sha256(json.dumps(rules, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def normalize_label(label: str) -> str:
    return " ".join((label or "").strip().lower().split())


def classify_medication_binding(
    rules: dict, system: str, code: str, label: str, *, trusted_systems: bool = False,
) -> str:
    """Positive means a supported ingredient set, independent of any study target."""
    sys_norm = (system or "").strip().lower()
    if sys_norm and sys_norm != "rxnorm":
        return "conflict"
    if not sys_norm and not trusted_systems:
        return "unknown"
    meds = rules.get("medications", {})
    code_norm = (code or "").strip()
    if not code_norm or code_norm not in meds:
        return "unknown"
    entry = meds[code_norm]
    norm_label = normalize_label(label)
    if norm_label and norm_label != normalize_label(entry["label"]) and not any(
        norm_label == normalize_label(a) for a in entry.get("aliases", ())
    ):
        return "conflict"
    return "positive" if entry["ingredients"] else "unknown"


def validate_package(rules: dict) -> dict:
    """Validate an immutable offline terminology package without inferring free text."""
    if not isinstance(rules, dict) or not set(rules) <= {"version", "diagnosis", "medications", "observations"}:
        raise ValueError("invalid_terminology_keys")
    version = rules.get("version")
    if not isinstance(version, str) or not 1 <= len(version) <= 40:
        raise ValueError("invalid_terminology_version")
    diag = rules.get("diagnosis", {})
    meds = rules.get("medications", {})
    obs = rules.get("observations", {})
    if not all(isinstance(section, dict) for section in (diag, meds, obs)):
        raise ValueError("invalid_terminology_section")
    for section in (diag, meds, obs):
        for key, term in section.items():
            if not isinstance(key, str) or not isinstance(term, dict):
                raise ValueError("invalid_terminology_term")
            aliases = term.get("aliases", [])
            if not isinstance(aliases, list) or not all(isinstance(a, str) and a.strip() for a in aliases):
                raise ValueError("invalid_terminology_aliases")
    for code, entry in diag.items():
        if (not CODE.fullmatch(code) or not isinstance(entry, dict) or
                entry.get("system") != "SNOMED_CT" or not isinstance(entry.get("label"), str) or
                not entry["label"].strip()):
            raise ValueError("invalid_diagnosis_term")
    for code, entry in meds.items():
        if (not CODE.fullmatch(code) or not isinstance(entry, dict) or
                set(entry) - {"label", "ingredients", "aliases", "system"} or
                entry.get("system", "RXNORM") not in ("rxnorm", "RXNORM", "RxNorm") or
                not isinstance(entry.get("ingredients"), list) or
                not all(isinstance(item, str) and item.strip() and item == normalize_label(item)
                        for item in entry["ingredients"]) or
                len(set(entry["ingredients"])) != len(entry["ingredients"]) or
                not isinstance(entry.get("label"), str) or not entry["label"].strip()):
            raise ValueError("invalid_medication_term")
    for code, entry in obs.items():
        if (not CODE.fullmatch(code) or not isinstance(entry, dict) or
                entry.get("system") != "LOINC" or not isinstance(entry.get("label"), str) or
                not entry["label"].strip() or not isinstance(entry.get("unit"), str) or
                not 1 <= len(entry["unit"]) <= 32):
            raise ValueError("invalid_observation_term")
    if "4548-4" in obs and obs["4548-4"]["unit"] != "%":
        raise ValueError("invalid_challenge_unit")
    return {"version": version, "diagnosis": diag, "medications": meds, "observations": obs}


def load_pinned_terminology(file_path: str, checksum: str) -> tuple[dict, str, bool]:
    """Load an operator-pinned terminology file or return the unapproved draft catalog."""
    if not file_path and not checksum:
        return BUILTIN_DRAFT, package_digest(BUILTIN_DRAFT), False
    try:
        path = Path(file_path)
        if not file_path or not checksum or path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != checksum:
            raise ValueError
        validated = validate_package(json.loads(raw))
        return validated, package_digest(validated), False
    except (ValueError, TypeError, RecursionError, OSError) as exc:
        raise IntakeError("terminology_configuration", retryable=True) from exc


def exposure_codes(rules: dict, *, ingredient: str | None = None, code: str | None = None) -> set[str]:
    meds = rules.get("medications", {})
    if code is not None:
        return {code} if code in meds else set()
    target = (ingredient or "").strip().lower()
    return {prod for prod, entry in meds.items() if target in entry["ingredients"]}


def assess_medication_coverage(rules: dict, med_codes: list[str]) -> dict:
    """Compute restricted coverage counts over snapshot medication rows without raw labels."""
    meds = rules.get("medications", {})
    total_rows = len(med_codes)
    positive_rows = negative_rows = unknown_rows = 0
    distinct_positive: set[str] = set()
    distinct_negative: set[str] = set()
    distinct_unknown: set[str] = set()
    for code in med_codes:
        entry = meds.get(code)
        if not entry or not entry["ingredients"]:
            unknown_rows += 1
            distinct_unknown.add(code)
        else:
            positive_rows += 1
            distinct_positive.add(code)
    total_bindings = len(distinct_positive) + len(distinct_negative) + len(distinct_unknown)
    verified_rows = positive_rows + negative_rows
    verified_bindings = len(distinct_positive) + len(distinct_negative)
    return {
        "total_rows": total_rows,
        "verified_rows": verified_rows,
        "positive_rows": positive_rows,
        "negative_rows": negative_rows,
        "unknown_rows": unknown_rows,
        "total_bindings": total_bindings,
        "verified_bindings": verified_bindings,
        "unknown_bindings": len(distinct_unknown),
        "critical_complete": total_rows > 0 and unknown_rows == 0,
    }


def search_concepts(rules: dict, domain: str, query: str = "", limit: int = 25) -> list[dict]:
    """Return approved catalog entries only, never patient frequencies."""
    aliases = {
        "diagnosis": "diagnosis", "condition": "diagnosis", "conditions": "diagnosis",
        "exposure": "exposure", "medication": "exposure", "medications": "exposure",
        "observation": "observation", "observations": "observation",
    }
    role = aliases.get((domain or "").strip().lower(), "")
    q = query.strip().lower()
    version = rules.get("version", "")
    items = []
    if role == "diagnosis":
        for code, entry in rules.get("diagnosis", {}).items():
            items.append({
                "domain": "diagnosis", "role": "diagnosis", "system": entry["system"],
                "code": code, "label": entry["label"], "version": version,
            })
    elif role == "exposure":
        seen_ing: set[str] = set()
        for code, entry in rules.get("medications", {}).items():
            for ing in entry["ingredients"]:
                if ing not in seen_ing:
                    seen_ing.add(ing)
                    items.append({
                        "domain": "exposure", "role": "exposure", "kind": "ingredient",
                        "ingredient": ing, "label": ing.title(), "version": version,
                    })
            items.append({
                "domain": "exposure", "role": "exposure", "kind": "product", "system": "RXNORM",
                "code": code, "label": entry["label"], "ingredients": entry["ingredients"], "version": version,
            })
    elif role == "observation":
        for code, entry in rules.get("observations", {}).items():
            items.append({
                "domain": "observation", "role": "observation", "system": entry["system"],
                "code": code, "label": entry["label"], "unit": entry["unit"], "version": version,
            })
    else:
        return []

    def rank(item):
        code = item.get("code", item.get("ingredient", "")).lower()
        label = item["label"].lower()
        if not q:
            return (0, "catalog", label, code)
        if code == q:
            return (0, "exact_code", label, code)
        if label == q:
            return (0, "exact_label", label, code)
        if code.startswith(q) or label.startswith(q):
            return (1, "prefix", label, code)
        if q in code or q in label:
            return (2, "contains", label, code)
        return None

    matched = [(r, item) for item in items if (r := rank(item)) is not None]
    matched.sort(key=lambda pair: (pair[0][0], pair[0][2], pair[0][3]))
    out = []
    for r, item in matched[: max(1, min(limit, 100))]:
        item["match_reason"] = r[1]
        out.append(item)
    return out
