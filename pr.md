---

## Pull Request Summary

Adds a local FastAPI server exposing the gap analyzer as an HTTP service (JSON and SSE streaming endpoints), upgrades the LLM backend from Claude 3 Haiku to Claude Haiku 4.5 via the `langchain-aws` cross-region inference profile, adds wall-clock latency tracking to the comparison tool, and fixes a broken install by adding the previously missing runtime dependencies.

---

### Changes Made

- `server.py` (new): FastAPI app with `POST /analyze` (JSON) and `POST /analyze/stream` (SSE) endpoints; all blocking agent calls offloaded via `asyncio.to_thread`; CORS configurable via `ALLOWED_ORIGINS` env var
- `agents/model_utils.py`: Migrated from `langchain_community.BedrockChat` to `langchain_aws.ChatBedrock`; model upgraded to `us.anthropic.claude-haiku-4-5-20251001-v1:0` (cross-region inference profile); temperature lowered from 0.3 to 0.0; module-level singleton boto3 client added to avoid creating a new connection per LLM call
- `compare.py`: Per-run wall-clock latency tracked via `time.perf_counter()`; `print_comparison` now prints latency and speedup ratio; multi-CSV runs emit a LATENCY SUMMARY table with per-CSV rows, totals, and averages
- `readme.md`: Full documentation prepended — architecture, setup, AWS SSO auth, env var table, API reference with request/response examples, CLI usage, verbose debug mode, Postman testing guide, linting
- `requirements.txt`: Added `langchain-aws`, `fastapi`, `uvicorn[standard]`, `pydantic` — a fresh install would previously fail without these
- `.gitignore`: Added `venv` entry

---

### Payload/Response Changes

#### POST /analyze (new endpoint)

**Request:**
```json
{ "file_content": "<raw CSV string>" }
```

**Response:**
```json
{ "summary": { "<field>": { "from": ["<csv_col>"] } | null }, "readiness_score": 74.19 }
```

Same shape as the existing Lambda response body — no change to the Lambda contract.

#### POST /analyze/stream (new endpoint)

SSE stream. Emits `progress` events (stages 1–4) followed by a single `result` event with the same `summary` + `readiness_score` payload, or an `error` event on failure.

---

### Breaking Changes

`langchain_community.BedrockChat` is replaced by `langchain_aws.ChatBedrock`. Any external code importing `BedrockChat` from `agents/model_utils.py` directly will need to update its import. The `get_llm()` function signature and return behaviour are unchanged.

The model ID change (`claude-3-haiku-20240307` → `claude-haiku-4-5`) requires the AWS account to have cross-region inference profile access enabled in Bedrock (`us.` prefix). Deployments without this access will receive a Bedrock `AccessDeniedException` at runtime.

---

### New Dependencies

**requirements.txt:**
- `langchain-aws` — replaces `langchain_community.BedrockChat` with the maintained `ChatBedrock` class
- `fastapi` — HTTP framework for `server.py`
- `uvicorn[standard]` — ASGI server for running FastAPI locally
- `pydantic` — request/response model validation in `server.py`; was an implicit transitive dependency before

---

### API Latency Impact

NA

---

### Testing Instructions

1. Start the server: `AWS_PROFILE=tca-dev uvicorn server:app --reload --port 8000` and send `POST http://localhost:8000/analyze` with body `{"file_content": "<csv string>"}` — expect `{"summary": {...}, "readiness_score": <float>}` and HTTP 200
2. Send the same request to `POST http://localhost:8000/analyze/stream` — expect an SSE stream with four `progress` events (stages 1–4) followed by a `result` event; verify no event loop blocking by sending two concurrent requests
3. Run `AWS_PROFILE=tca-dev python compare.py --csv /path/to/file.csv` — verify the per-CSV output now includes a Latency and Speed row, and that running with multiple CSVs prints a LATENCY SUMMARY table at the end

---
