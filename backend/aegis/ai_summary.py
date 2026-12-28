"""A2 aggregate-only plain-language quality summary and assistant with multi-provider fallback.

Strictly excludes patient IDs, raw rows, dates, labels, and suppressed (<10) counts.
Supports two undisclosed provider slots plus legacy AEGIS_AI_API_KEY fallback:
  AEGIS_AI_PROVIDER_1_KEY / _URL / _MODEL
  AEGIS_AI_PROVIDER_2_KEY / _URL / _MODEL
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time
from urllib import error, request

AUDIENCES = ("simple", "technical", "researcher")
_SAFE_FILE_KEYS = ("accepted", "rejected", "duplicate", "held")
_REASON_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
_NUM_RE = re.compile(r"\b\d+\b")
_MODEL_CACHE: dict[tuple[str, str], tuple[float, list[str]]] = {}
_FAILED_MODELS: dict[tuple[str, str], float] = {}
_PREFERRED_MODEL: dict[tuple[str, str], str] = {}
_PARAM_RE = re.compile(r"\b(\d+(?:\.\d+)?)b\b")
_EXCLUDED_MODEL_TOKENS = (
    "embed", "whisper", "tts", "dall-e", "imagen", "moderation", "rerank", "audio", "realtime",
    "guard", "safety", "safeguard", "cosmos", "video", "nvclip", "gliner", "pii", "starcoder",
    "orpheus", "riva", "decider", "calibration", "retriever", "minimax", "lightning", "reasoning",
)


def _load_dotenv() -> None:
    """Populate blank/unset AI env vars from workspace .env using stdlib only."""
    for base in Path(__file__).resolve().parents[:4]:
        env_path = base / ".env"
        if not env_path.is_file():
            continue
        try:
            for raw in env_path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                if key.startswith("AEGIS_AI_") and val.strip() and not os.environ.get(key):
                    os.environ[key] = val.strip().strip('"').strip("'")
        except OSError:
            pass
        break


def project_safe_summary(report: dict) -> dict:
    """Allowlist aggregate-only metrics suitable for local or optional AI phrasing."""
    files_out = {}
    for role, counts in (report.get("files") or {}).items():
        if role in ("patients.csv", "conditions.csv", "medications.csv", "observations.csv"):
            files_out[role] = {
                k: int(counts[k]) for k in _SAFE_FILE_KEYS
                if k in counts and isinstance(counts[k], int)
            }
    reasons_out = {}
    for key, val in (report.get("non_accepted_reasons") or {}).items():
        if isinstance(key, str) and _REASON_RE.fullmatch(key) and isinstance(val, int):
            reasons_out[key] = val
    dt004_out = {}
    for key, val in (report.get("chronology_flags_dt004") or {}).items():
        if key in ("patients.csv", "conditions.csv", "medications.csv", "observations.csv") and isinstance(val, int):
            dt004_out[key] = val
    holds_out = [
        h for h in (report.get("review_holds") or [])
        if isinstance(h, str) and _REASON_RE.fullmatch(h)
    ]
    release_status = str((report.get("release") or {}).get("status", "pending"))
    if release_status not in ("approved", "suppressed", "pending", "blocked", "review_required"):
        release_status = "pending"
    return {
        "files": files_out,
        "non_accepted_reasons": reasons_out,
        "chronology_flags_dt004": dt004_out,
        "review_holds": holds_out,
        "release_status": release_status,
    }


def deterministic_summary(projection: dict, audience: str = "simple") -> str:
    """Generate a guaranteed-accurate plain-English summary with zero API calls."""
    if audience not in AUDIENCES:
        audience = "simple"
    files = projection.get("files", {})
    reasons = projection.get("non_accepted_reasons", {})
    total_accepted = sum(f.get("accepted", 0) for f in files.values())
    total_held = sum(f.get("held", 0) for f in files.values())
    total_rejected = sum(f.get("rejected", 0) for f in files.values())
    total_dup = sum(f.get("duplicate", 0) for f in files.values())

    if audience == "simple":
        parts = [
            f"The system safely processed {total_accepted} clean records, "
            f"set aside {total_held} records for review, removed {total_dup} exact duplicates, "
            f"and rejected {total_rejected} invalid records."
        ]
        if total_held:
            parts.append("Records set aside for review involve date or coding checks and do not leak patient details.")
        status = projection.get("release_status", "pending")
        if status == "suppressed":
            parts.append("The final count was withheld automatically to protect patient privacy.")
        elif status == "approved":
            parts.append("Aggregate counts cleared privacy checks.")
        return " ".join(parts)

    if audience == "technical":
        reason_text = ", ".join(f"{k}={v}" for k, v in sorted(reasons.items())) or "none"
        holds = ", ".join(projection.get("review_holds", [])) or "none"
        return (
            f"accepted={total_accepted}; held={total_held}; duplicate={total_dup}; "
            f"rejected={total_rejected}; reasons=[{reason_text}]; holds=[{holds}]; "
            f"release={projection.get('release_status', 'pending')}."
        )

    dt004 = sum(projection.get("chronology_flags_dt004", {}).values())
    return (
        f"Data readiness summary: {total_accepted} accepted, {total_dup} duplicate, "
        f"{total_rejected} rejected, {total_held} held ({dt004} post-death chronology flags DT-004). "
        f"Release state: {projection.get('release_status', 'pending')}. "
        f"Verify whether held records affect your target exposure, diagnosis, or outcome window before interpreting results."
    )


def _allowed_numbers(payload: dict, extra: set[str] | None = None) -> set[str]:
    nums = set(_NUM_RE.findall(json.dumps(payload))) | {"10"}
    files = payload.get("files", {})
    if isinstance(files, dict):
        for k in _SAFE_FILE_KEYS:
            nums.add(str(sum(f.get(k, 0) for f in files.values() if isinstance(f, dict))))
    if isinstance(payload.get("chronology_flags_dt004"), dict):
        nums.add(str(sum(payload["chronology_flags_dt004"].values())))
    if extra:
        nums |= extra
    return nums


def _infer_endpoint(api_key: str, explicit_url: str) -> tuple[str, str]:
    """Return (kind, base_url) using explicit URL when given or key prefix detection."""
    url = explicit_url.strip().rstrip("/")
    if url:
        kind = "anthropic" if "anthropic" in url.lower() else "openai_compat"
        return kind, url
    if api_key.startswith("sk-ant-"):
        return "anthropic", "https://api.anthropic.com/v1"
    if api_key.startswith("nvapi-"):
        return "openai_compat", "https://integrate.api.nvidia.com/v1"
    if api_key.startswith("AIza"):
        return "openai_compat", "https://generativelanguage.googleapis.com/v1beta/openai"
    if api_key.startswith("gsk_"):
        return "openai_compat", "https://api.groq.com/openai/v1"
    if api_key.startswith("sk-or-"):
        return "openai_compat", "https://openrouter.ai/api/v1"
    return "openai_compat", "https://api.openai.com/v1"


def _configured_slots() -> list[dict]:
    _load_dotenv()
    slots: list[dict] = []
    for slot_id, prefix in (("provider_1", "AEGIS_AI_PROVIDER_1"), ("provider_2", "AEGIS_AI_PROVIDER_2")):
        key = os.environ.get(f"{prefix}_KEY", "").strip()
        if not key:
            continue
        kind, url = _infer_endpoint(key, os.environ.get(f"{prefix}_URL", ""))
        slots.append({"id": slot_id, "key": key, "kind": kind, "url": url, "model": os.environ.get(f"{prefix}_MODEL", "").strip()})
    legacy_key = os.environ.get("AEGIS_AI_API_KEY", "").strip()
    if legacy_key:
        kind, url = _infer_endpoint(legacy_key, os.environ.get("AEGIS_AI_BASE_URL", ""))
        slots.append({"id": "default", "key": legacy_key, "kind": kind, "url": url, "model": os.environ.get("AEGIS_AI_MODEL", "").strip()})
    return slots


def _score_model(model_id: str) -> tuple[int, float, str]:
    """Rank available provider models generically without hardcoding model names."""
    low = model_id.lower()
    if any(t in low for t in _EXCLUDED_MODEL_TOKENS):
        return (99, 9999.0, low)
    tier = 1
    if any(t in low for t in ("instruct", "-it", "chat", "mini", "flash", "instant", "fast")):
        tier = 0
    m = _PARAM_RE.search(low)
    size_b = float(m.group(1)) if m else 24.0
    # Prefer balanced 12B-35B general models before tiny <=8B or huge 100B+ models.
    return (tier, abs(size_b - 20.0), low)


def _looks_corrupt(text: str, language: str = "auto") -> bool:
    """Reject repetitive token loops, raw prompt leakage, or wrong-script replies."""
    low = text.lower()
    if any(marker in low for marker in ("privacy_policy", "verified aggregate json", "matched_cohort", "quality_runs")):
        return True
    chunks = [text[i:i + 18] for i in range(0, max(0, len(text) - 18), 9)]
    for ch in chunks:
        if len(ch.strip()) >= 12 and text.count(ch) >= 3:
            return True
    if language.strip().lower() in ("hindi", "hi") and re.search(r"[\u0600-\u06FF]{4,}", text):
        return True
    return False


def _discover_models(slot: dict, fetch, timeout: int) -> list[str]:
    if slot["model"]:
        return [slot["model"]]
    cache_key = (slot["url"], sha256(slot["key"].encode()).hexdigest()[:12])
    cached = _MODEL_CACHE.get(cache_key)
    now = time.monotonic()
    if cached and (now - cached[0]) < 300:
        models = [m for m in cached[1] if (now - _FAILED_MODELS.get((slot["url"], m), 0.0)) > 120]
    else:
        headers = (
            {"x-api-key": slot["key"], "anthropic-version": "2023-06-01", "User-Agent": "Aegis/1.0"}
            if slot["kind"] == "anthropic"
            else {"Authorization": f"Bearer {slot['key']}", "User-Agent": "Aegis/1.0"}
        )
        req = request.Request(f"{slot['url']}/models", method="GET", headers=headers)
        models = []
        try:
            with fetch(req, timeout=min(timeout, 8)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw = [str(item.get("id", "")).strip() for item in data.get("data", []) if isinstance(item, dict)]
            candidates = [
                m for m in raw
                if m and _score_model(m)[0] < 99 and (now - _FAILED_MODELS.get((slot["url"], m), 0.0)) > 120
            ]
            candidates.sort(key=_score_model)
            models = candidates[:3]
            if models:
                _MODEL_CACHE[cache_key] = (now, models)
        except (error.URLError, TimeoutError, ValueError, KeyError, TypeError, OSError):
            models = []
    preferred = _PREFERRED_MODEL.get(cache_key)
    if preferred and preferred in models:
        return [preferred] + [m for m in models if m != preferred]
    return models


def _call_provider(slot: dict, model: str, messages: list[dict], fetch, timeout: int) -> str:
    if slot["kind"] == "anthropic":
        system_txt = "\n".join(m["content"] for m in messages if m["role"] == "system")
        turns = [m for m in messages if m["role"] != "system"]
        payload = json.dumps({"model": model, "max_tokens": 1000, "temperature": 0, "system": system_txt, "messages": turns}).encode("utf-8")
        headers = {"x-api-key": slot["key"], "anthropic-version": "2023-06-01", "Content-Type": "application/json", "User-Agent": "Aegis/1.0"}
        endpoint = f"{slot['url']}/messages"
    else:
        payload = json.dumps({"model": model, "temperature": 0, "max_tokens": 1000, "messages": messages}).encode("utf-8")
        headers = {"Authorization": f"Bearer {slot['key']}", "Content-Type": "application/json", "User-Agent": "Aegis/1.0"}
        endpoint = f"{slot['url']}/chat/completions"
    req = request.Request(endpoint, data=payload, method="POST", headers=headers)
    with fetch(req, timeout=min(timeout, 4)) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if slot["kind"] == "anthropic":
        blocks = data.get("content") or []
        raw_text = blocks[0].get("text") if blocks and isinstance(blocks[0], dict) else None
    else:
        raw_text = data["choices"][0]["message"].get("content")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("empty_response")
    return raw_text.strip()


def _verified_ai_rewrite(
    *,
    system_prompt: str,
    user_prompt: str,
    allowed_nums: set[str],
    fallback_text: str,
    language: str = "auto",
    timeout: int = 15,
    opener=None,
) -> dict:
    """Try configured slots in order, verifying & re-prompting any ungrounded integers."""
    slots = _configured_slots()
    if not slots:
        return {"source": "local_deterministic", "model": None, "slot": None, "verified": True, "text": fallback_text}
    fetch = opener or request.urlopen
    for slot in slots:
        for model in _discover_models(slot, fetch, timeout):
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
            try:
                text = _call_provider(slot, model, messages, fetch, timeout)
                if not text or len(text) > 1500 or _looks_corrupt(text, language):
                    raise ValueError("invalid_output")
                bad = sorted(set(_NUM_RE.findall(text)) - allowed_nums)
                if bad:
                    messages.append({"role": "assistant", "content": text})
                    messages.append({
                        "role": "user",
                        "content": (
                            f"Verification failed: numbers {bad} do not exist in the verified data. "
                            f"Rewrite accurately using ONLY numbers present in the JSON."
                        ),
                    })
                    text = _call_provider(slot, model, messages, fetch, timeout)
                    if not text or len(text) > 1500 or _looks_corrupt(text, language):
                        raise ValueError("invalid_output")
                    if not (set(_NUM_RE.findall(text)) <= allowed_nums):
                        raise ValueError("ungrounded_number")
                _PREFERRED_MODEL[(slot["url"], sha256(slot["key"].encode()).hexdigest()[:12])] = model
                return {"source": "ai_provider", "model": model, "slot": slot["id"], "verified": True, "text": text}
            except (error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError, OSError):
                _FAILED_MODELS[(slot["url"], model)] = time.monotonic()
                continue
    return {"source": "local_fallback", "model": None, "slot": None, "verified": True, "text": fallback_text}


def summarize_quality(
    report: dict,
    *,
    audience: str = "simple",
    language: str = "en",
    timeout: int = 15,
    opener=None,
) -> dict:
    """Return aggregate-only quality summary using multi-provider fallback + numeric verification."""
    if audience not in AUDIENCES:
        audience = "simple"
    lang = (language or "en").strip()[:32] or "en"
    projection = project_safe_summary(report)
    fallback = deterministic_summary(projection, audience=audience)
    allowed = _allowed_numbers(projection, extra={"2", "3"})
    prompt = (
        f"Rewrite these aggregate clinical intake quality counts into 2-3 clear sentences "
        f"for a {audience} reader in language '{lang}'. Use ONLY the exact numbers provided. "
        f"Do not infer clinical outcomes, patient IDs, or treatment effects.\n\n"
        f"{json.dumps(projection, sort_keys=True)}"
    )
    res = _verified_ai_rewrite(
        system_prompt="You explain aggregate data quality metrics accurately and concisely.",
        user_prompt=prompt,
        allowed_nums=allowed,
        fallback_text=fallback,
        language=lang,
        timeout=timeout,
        opener=opener,
    )
    out = {"source": res["source"], "audience": audience, "language": lang, "verified": res["verified"],
           "summary": res["text"], "projection": projection}
    if res["model"]:
        out["model"] = res["model"]
    if res["slot"]:
        out["provider_slot"] = res["slot"]
    return out


def deterministic_chat_answer(question: str, context: dict) -> str:
    """Strictly factual aggregate answer with zero LLM dependency."""
    q = question.lower()
    parts: list[str] = []
    if any(k in q for k in ("censor", "withheld", "suppressed", "privacy", "security", "hide", "hidden", "why")):
        parts.append(
            "Counts below 10 distinct patients and individual patient records are censored automatically "
            "by the disclosure policy to prevent re-identification."
        )
    if any(k in q for k in ("delete", "reject", "held", "hold", "clean", "duplicate", "dt-004", "error", "quality", "reason")):
        runs = context.get("quality_runs") or []
        if runs:
            latest = runs[0]
            totals = latest.get("totals") or {}
            reasons = ", ".join(f"{k}={v}" for k, v in sorted((latest.get("reasons") or {}).items())) or "none recorded"
            parts.append(
                f"Latest dataset quality ({latest.get('dataset', 'dataset')}): {totals.get('accepted', 0)} accepted, "
                f"{totals.get('held', 0)} held, {totals.get('duplicate', 0)} duplicate, "
                f"{totals.get('rejected', 0)} rejected (reasons: {reasons})."
            )
    matched = context.get("matched_cohort")
    if isinstance(matched, dict):
        if matched.get("status") == "approved":
            parts.append(
                f"Aggregate match for '{matched.get('term', 'query')}' in {matched.get('dataset', 'snapshot')}: "
                f"{matched['distinct_patients']} distinct patients (individual patient rows are never listed)."
            )
        elif matched.get("status") == "suppressed":
            parts.append(
                f"Cohort count for '{matched.get('term', 'query')}' is suppressed because fewer than 10 distinct patients matched."
            )
    reports = context.get("recent_reports") or []
    if not parts and reports:
        summary_bits = [
            f"{r.get('dataset')}: {r['count']} distinct patients"
            if r.get("status") == "approved" else f"{r.get('dataset')}: withheld (<10)"
            for r in reports[:3]
        ]
        parts.append("Recent research results: " + "; ".join(summary_bits) + ".")
    if not parts:
        runs = context.get("quality_runs") or []
        if runs:
            t = runs[0].get("totals") or {}
            parts.append(
                f"Workspace summary for {runs[0].get('dataset', 'latest dataset')}: {t.get('accepted', 0)} accepted records, "
                f"{t.get('held', 0)} held, {t.get('rejected', 0)} rejected, {t.get('duplicate', 0)} duplicates."
            )
        else:
            parts.append("No verified workspace runs are available yet. Individual patient rows are never exposed.")
    return " ".join(parts)


def answer_workspace_question(
    question: str,
    context: dict,
    *,
    language: str = "auto",
    timeout: int = 15,
    opener=None,
) -> dict:
    """Answer user questions using ONLY Python-grounded aggregate workspace facts."""
    lang = (language or "auto").strip()[:32] or "auto"
    fallback = deterministic_chat_answer(question, context)
    allowed = _allowed_numbers(context)
    # Also permit explicit integers typed by the user in their own prompt? No — keep strict: ONLY verified data integers!
    prompt = (
        f"Answer the user's question clearly for a non-technical reader in language setting '{lang}' "
        f"(match the user's question language when 'auto').\n"
        f"RULES:\n"
        f"1. Use ONLY the verified aggregate JSON below. Never invent numbers.\n"
        f"2. NEVER list patient IDs or individual rows. If asked for a patient list, state aggregate counts (>=10) or explain privacy censorship.\n"
        f"3. For rejected/deleted/held data or censored results (<10), clearly explain why using the JSON reasons.\n\n"
        f"User question: {question.strip()[:500]}\n\n"
        f"Verified aggregate JSON:\n{json.dumps(context, sort_keys=True)}"
    )
    res = _verified_ai_rewrite(
        system_prompt="You are Aegis, an aggregate-only clinical data assistant. Never fabricate counts or reveal patient records.",
        user_prompt=prompt,
        allowed_nums=allowed,
        fallback_text=fallback,
        language=lang,
        timeout=timeout,
        opener=opener,
    )
    return {
        "answer": res["text"],
        "source": res["source"],
        "model": res["model"],
        "provider_slot": res["slot"],
        "verified": res["verified"],
        "language": lang,
    }
