---

## 🔧 **Pull Request Summary**

**`feat: multi-agent pipeline for zero false-positive UAE PINT field mapping`**

Replaces the single-LLM prototype with a 4-stage multi-agent pipeline (CSV parsing → CoT mapper → compliance critic → scorer) to eliminate false positives in invoice field mapping.

---

### ✅ **Changes Made**

- **`agents/`** (new): 5-file package — `csv_agent`, `mapper_agent`, `critic_agent`, `scorer_agent`, `model_utils`
- **`langchain_pipeline.py`**: Replaced single prompt with 4-stage orchestration pipeline
- **`handler.py`**: Stripped to I/O only; errors now surfaced explicitly (no `except: pass`)
- **`v1/`** (new): Original prototype preserved for side-by-side comparison via `compare.py`

---

### 📦 **Payload/Response Changes**

No change to the Lambda event schema or response shape — `{summary, readiness_score}` output is identical.

---

### ⚠️ **Breaking Changes**

`langchain_pipeline.analyze_csv_content()` now returns `tuple[dict, float]` instead of `str`. Any caller invoking it directly (outside `handler.py`) will break.

---

### 🔗 **New Dependencies**

NA — no new packages; existing `langchain`, `langchain-community`, `boto3` unchanged.

---

### 🕒 **API Latency Impact**

Lambda execution time increases from ~1 LLM call to ~2 LLM calls (mapper + critic). Expect ~2× Bedrock latency (~4–8s → ~8–16s per invocation).

---

### 🧪 **Testing Instructions**

1. `AWS_PROFILE=<profile> python compare.py` — runs v1 vs v2 side-by-side on both test CSVs
2. Verify all non-null fields in v2 output reference column names present in the CSV header row
3. Verify `buyer_electronic_address` and `seller_electronic_address` are `null` for CSVs with only email columns

---
