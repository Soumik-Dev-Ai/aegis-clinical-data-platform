"""Part 4 (A1 date shifting) and Part 5 (A2 aggregate-only AI summary) unit tests."""
import io
import json

from aegis.ai_summary import deterministic_summary, project_safe_summary, summarize_quality
from aegis.shifting import person_offset_days, shift_event_rows, verify_shifted_equivalence


def test_a1_date_shifting_invariance_and_nonzero_offset():
    p1, p2 = b"person-01", b"person-02"
    off1 = person_offset_days(b"secret", ("ws", "ds"), p1)
    off2 = person_offset_days(b"secret", ("ws", "ds"), p2)
    assert off1 != 0 and 30 <= abs(off1) <= 365
    assert off1 == person_offset_days(b"secret", ("ws", "ds"), p1)
    assert off1 != person_offset_days(b"secret", ("ws", "other-ds"), p1)
    assert off2 != 0

    rows = [
        (p1, 10000, None, 22),
        (p1, 10010, 10040, 22),
        (p2, 20000, 20005, 17),
    ]
    shifted, offsets = shift_event_rows(rows, key=b"secret", scope=("ws", "ds"))
    assert shifted[0][2] is None  # null stop preserved
    assert shifted[0][3] == 22 and shifted[2][3] == 17  # original age preserved
    # Exact calendar-day intervals preserved across shifted timeline.
    assert (shifted[1][1] - shifted[0][1]) == (rows[1][1] - rows[0][1])
    assert (shifted[1][2] - shifted[1][1]) == (rows[1][2] - rows[1][1])
    assert offsets[p1] == off1 and offsets[p2] == off2

    ok = verify_shifted_equivalence(
        {p1}, {p1}, original_intervals={p1: (10,)}, shifted_intervals={p1: (10,)},
    )
    assert ok["verified"] is True
    bad = verify_shifted_equivalence({p1}, {p2})
    assert bad["verified"] is False and bad["symmetric_diff_count"] == 2


def test_a2_projection_redacts_private_fields_and_falls_back_safely(monkeypatch):
    dirty = {
        "files": {"medications.csv": {"accepted": 100, "held": 7, "duplicate": 0, "rejected": 0}},
        "non_accepted_reasons": {"medications.csv:DT-003": 7, "bad\nkey": 999},
        "chronology_flags_dt004": {"medications.csv": 3},
        "review_holds": ["medications.csv:held", "DROP TABLE;"],
        "release": {"status": "suppressed", "distinct_patients": 4},
        "patient_id": "SECRET-123",
        "raw_rows": ["Alice,1980-01-01"],
    }
    proj = project_safe_summary(dirty)
    blob = json.dumps(proj)
    assert "SECRET-123" not in blob and "Alice" not in blob and "distinct_patients" not in blob
    assert "bad\nkey" not in proj["non_accepted_reasons"]
    assert "DROP TABLE;" not in proj["review_holds"]

    for aud in ("simple", "technical", "researcher"):
        assert deterministic_summary(proj, audience=aud)

    import aegis.ai_summary as _ai
    _ai._MODEL_CACHE.clear()
    _ai._FAILED_MODELS.clear()
    _ai._PREFERRED_MODEL.clear()
    monkeypatch.setattr(_ai, "_load_dotenv", lambda: None)
    for var in ("AEGIS_AI_API_KEY", "AEGIS_AI_PROVIDER_1_KEY", "AEGIS_AI_PROVIDER_2_KEY"):
        monkeypatch.delenv(var, raising=False)
    res_local = summarize_quality(dirty, audience="simple")
    assert res_local["source"] == "local_deterministic"

    # Mocked valid provider response -> accepted.
    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *_):
            return False

    monkeypatch.setenv("AEGIS_AI_API_KEY", "fake-test-key")
    good_body = json.dumps({"choices": [{"message": {"content": "100 records accepted and 7 held for review."}}]}).encode()
    models_body = json.dumps({"data": [{"id": "available-chat-model"}]}).encode()
    res_ai = summarize_quality(
        dirty, audience="simple",
        opener=lambda req, timeout=15: FakeResp(models_body if req.full_url.endswith("/models") else good_body),
    )
    assert res_ai["source"] == "ai_provider"

    # Hallucinated count (9999) -> rejected and falls back cleanly.
    bad_body = json.dumps({"choices": [{"message": {"content": "9999 patients were cured."}}]}).encode()
    res_fb = summarize_quality(
        dirty, audience="simple",
        opener=lambda req, timeout=15: FakeResp(models_body if req.full_url.endswith("/models") else bad_body),
    )
    assert res_fb["source"] == "local_fallback"

    # Provider timeout/error -> falls back cleanly.
    def boom(*_args, **_kwargs):
        raise TimeoutError("timed out")
    res_err = summarize_quality(dirty, audience="simple", opener=boom)
    assert res_err["source"] == "local_fallback"


def test_a3_sensitivity_and_safe_attrition():
    from aegis.sensitivity import run_threshold_sensitivity, safe_attrition_steps

    def pset(n: int) -> set[bytes]:
        return {f"p{i:04d}".encode() for i in range(n)}

    cohorts = {
        "5.5": pset(80),
        "5.7": pset(66),   # diff 14 >= 10 -> approved
        "5.8": pset(62),   # diff 4 < 10 -> suppressed!
        "6.5": pset(30),   # diff 36 >= 10 -> approved
        "9.9": pset(3),    # count 3 < 10 -> suppressed!
    }
    base = {"population": "distinct_patients", "observation": {"code": "4548-4", "value": "5.7"}}
    sens = run_threshold_sensitivity(lambda d: cohorts[d["observation"]["value"]], base, ["5.5", "5.7", "5.8", "6.5", "9.9"])
    assert [(r["value"], r["status"], r.get("count")) for r in sens] == [
        ("5.5", "approved", 80),
        ("5.7", "approved", 66),
        ("5.8", "suppressed", None),
        ("6.5", "approved", 30),
        ("9.9", "suppressed", None),
    ]

    attr = safe_attrition_steps([
        ("diagnosis", pset(382)),
        ("exposure", pset(215)),
        ("age_18_plus", pset(212)),   # diff 3 < 10 -> suppressed!
        ("hba1c_gt_5_7", pset(66)),
    ])
    assert [(r["step"], r["status"], r.get("count")) for r in attr] == [
        ("diagnosis", "approved", 382),
        ("exposure", "approved", 215),
        ("age_18_plus", "suppressed", None),
        ("hba1c_gt_5_7", "approved", 66),
    ]


def test_multi_provider_fallback_reprompt_and_chat_guardrail(monkeypatch):
    import aegis.ai_summary as _ai
    from aegis.ai_summary import answer_workspace_question

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *_):
            return False

    _ai._MODEL_CACHE.clear()
    _ai._FAILED_MODELS.clear()
    _ai._PREFERRED_MODEL.clear()
    monkeypatch.setattr(_ai, "_load_dotenv", lambda: None)
    for var in (
        "AEGIS_AI_API_KEY", "AEGIS_AI_BASE_URL", "AEGIS_AI_MODEL",
        "AEGIS_AI_PROVIDER_1_KEY", "AEGIS_AI_PROVIDER_1_URL", "AEGIS_AI_PROVIDER_1_MODEL",
        "AEGIS_AI_PROVIDER_2_KEY", "AEGIS_AI_PROVIDER_2_URL", "AEGIS_AI_PROVIDER_2_MODEL",
    ):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("AEGIS_AI_PROVIDER_1_KEY", "gsk_slot1_fake")
    monkeypatch.setenv("AEGIS_AI_PROVIDER_2_KEY", "AIza_slot2_fake")

    calls = []

    def fake_open(req, timeout=15):
        calls.append((req.method, req.full_url, json.loads(req.data.decode()) if req.data else None))
        if "groq.com" in req.full_url:
            raise TimeoutError("slot 1 unavailable")
        if req.full_url.endswith("/models"):
            return FakeResp(json.dumps({"data": [{"id": "text-embedding-004"}, {"id": "gemini-2.5-flash"}]}).encode())
        body = json.loads(req.data.decode())
        if len(body["messages"]) == 2:
            # First attempt returns wrong number 999 -> triggers Python re-prompt verification!
            return FakeResp(json.dumps({"choices": [{"message": {"content": "999 diabetes patients found."}}]}).encode())
        # Second attempt (re-prompted) returns exact Python-grounded number 66.
        return FakeResp(json.dumps({"choices": [{"message": {"content": "66 distinct diabetes patients matched; individual records are withheld."}}]}).encode())

    ctx = {
        "privacy_policy": "Counts below 10 are censored.",
        "quality_runs": [{"dataset": "clinical", "totals": {"accepted": 100, "held": 7, "duplicate": 0, "rejected": 0}, "reasons": {}}],
        "matched_cohort": {"term": "Diabetes", "dataset": "clinical", "status": "approved", "distinct_patients": 66},
    }
    reply = answer_workspace_question("diabetes patients list", ctx, language="English", opener=fake_open)
    assert reply["source"] == "ai_provider"
    assert reply["provider_slot"] == "provider_2"
    assert reply["model"] == "gemini-2.5-flash"
    assert reply["verified"] is True
    assert "66" in reply["answer"]
    assert any("Verification failed" in str(c[2]) for c in calls if c[2])
