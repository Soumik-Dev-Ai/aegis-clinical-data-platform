# Aegis

**Continuing work?** Read the [live checkpoint](tasks/todo.md), [latest journal](tasks/journal.md), [five-part roadmap](doc/21-roadmap.md) and [agent instructions](tasks/agent-prompt.md). Use the [implementation plan](tasks/plan.md), [test register](tasks/acceptance.md) and [15 approved decisions](doc/decisions/014-clinical-questions.md). The [independent review](tasks/independent-judge-review.md) describes the original-data publication failure. Prior ZIPs and historical completion claims are unsuitable as a release baseline.

[All documentation](doc/README.md) · [Full-stack E2E, AI, load & cloud report](doc/31-full-stack-e2e-and-cloud-deployment.md) · [Clinical question contract](doc/30-clinical-questions.md) · [Earlier integration and setup](doc/27-core-integration.md) · [React client](frontend/README.md) · [Django service](backend/README.md). Use authorized synthetic inputs only.

[AI quality analysis design](doc/28-ai-quality.md) covers the optional A2 aggregate-only quality summary. AI research-impact explanations remain out of scope (F1).

## Quickstart & Environment Configuration

Copy the secret-free template [`.env.example`](.env.example) to `.env` for local runs, or configure the same variables in your cloud host's secret manager. Never commit `.env` or real API keys.

```powershell
# One-command reproducible CLI (no API key or Docker required)
.venv\Scripts\python.exe run_demo.py --data-dir "clinical data"
.venv\Scripts\python.exe run_demo.py --bad-inputs
.venv\Scripts\python.exe run_demo.py --data-dir "clinical data" --shift-dates --explain
```

See [SUBMISSION.md](SUBMISSION.md) for the one-page design summary and [PROPOSAL.md](PROPOSAL.md) for the full project proposal, tech stack rationale, innovations, and future roadmap.

### Feature & Required API Key Matrix

| Feature | Requires AI API key? | Env vars needed | Behavior when unconfigured |
|---|---|---|---|
| One-command ingestion, normalization, inventory & count (`run_demo.py`) | No | None | Runs fully offline |
| 4 bad-input safety demos (`--bad-inputs`) | No | None | Runs fully offline |
| Dual SQL/Python set verification & n-way disclosure control (`floor >= 10`) | No | Django/DB vars (service mode) | Runs deterministically |
| A1 per-person date shifting & equivalence check (`--shift-dates`) | No | None (uses ephemeral/configured key) | Runs deterministically |
| Local plain-language quality summary (`--explain`, `/runs/{id}/summary`) | No | None | Uses built-in offline deterministic summary |
| **A2 AI-phrased quality summary & Assistant (`/runs/{id}/summary`, `/chat`)** | **Yes** | `AEGIS_AI_PROVIDER_1_KEY`, `AEGIS_AI_PROVIDER_2_KEY` (optional `_URL`, `_MODEL`) | Automatically verifies/falls back to deterministic engine |
| Live isolated ClamAV `1.5.5` container scan (worker only) | No | `AEGIS_INSPECTION_IMAGE`, `AEGIS_SIGNATURES` | Worker preflight fails closed |
| Cloud PostgreSQL + RLS web/worker deployment | No | `AEGIS_SECRET_KEY`, `AEGIS_LINKAGE_KEY`, `AEGIS_DB_*`, `AEGIS_HOSTS`, `AEGIS_STORAGE` | Readiness endpoint returns `503 unavailable` |

*(If you run this project on your own local machine and want AI-phrased summaries and multilingual aggregate chat in addition to the built-in deterministic engine, copy `.env.example` to `.env` and add up to two API keys under `AEGIS_AI_PROVIDER_1_KEY` and `AEGIS_AI_PROVIDER_2_KEY`.)*
