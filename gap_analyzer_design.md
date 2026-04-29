# Gap Analyzer — Multi-Agent Redesign

## Problem Statement

The current prototype has critical accuracy failures that are unacceptable for a financial compliance system with UAE government implications:

1. **Brittle header extraction** — `handler.py` reads headers from `file_content.split('\n')[1]` (hardcoded line index 1). This only works if the CSV has a leading blank line (making headers land on index 1). For standard CSVs where headers are on index 0, the code reads the first *data* row as headers — causing every LLM-proposed column name to fail validation and the score to drop to zero. `langchain_pipeline.py` has the same assumption, sending `splitlines()[1:10]` to the LLM and telling it "the first row is the column names" — which is the first data row for standard CSVs, so the LLM maps against data values instead of column names.
2. **No semantic validation** — The LLM can map a column named `"date"` to `buyer_name` and the system accepts it as long as the column name string exists in the CSV.
3. **Silent JSON failures** — If Claude returns malformed JSON or wraps it in markdown code fences, `json.loads()` silently fails, returns score=0 with no error surfaced to the caller.
4. **Wrong denominator** — `total_fields = 31` is hardcoded. `models.py` also has exactly 31 fields, so the number is correct, but deriving it dynamically (`len(__fields__)`) is safer — if the model ever changes, the denominator stays in sync automatically.
5. **Single-prompt cognitive overload** — One prompt asks Claude to map all 29 fields simultaneously, causing instruction neglect, contextual drift, and hallucinated column names.
6. **No critique layer** — There is nothing to challenge the mapper's output. Confident but wrong mappings pass directly into the score.
7. **Unhandled S3 URI edge cases** — A URI with no `/` after the bucket name causes an unhandled `ValueError`.

**The core risk:** A user sees 100% readiness on a structurally wrong CSV, submits it as a UAE PINT-compliant invoice, and faces government penalties. Accuracy failures in this direction (false positives) are catastrophic. Accuracy failures in the other direction (false negatives, i.e. a valid mapping being rejected) only lower the score — harmless.

---

## Design Philosophy

> **Conservative by default. Uncertain = null. Null = not counted.**

The system must be structurally biased toward rejection. Every proposed mapping must survive two independent LLM evaluations before it contributes to the score. A missed mapping costs readiness points. A wrong mapping costs legal compliance.

---

## Design Patterns Applied

| Pattern | Application |
|---|---|
| **Prompt Chaining** | Break monolithic call into 4 sequential single-purpose stages. Each stage has one job, structured JSON output, and passes only what the next stage needs. |
| **Reflection (Producer-Critic)** | `FieldMapperAgent` proposes → `CriticAgent` challenges. Critic uses a separate system prompt and persona ("compliance auditor") so it approaches the mapper's output with no shared bias. |
| **Guardrails** | Anti-false-positive instruction baked into the Critic prompt. Explicit asymmetry communicated: false positive = legal harm, false negative = harmless score reduction. |
| **Chain-of-Thought (CoT)** | Mapper required to reason step-by-step before each mapping decision: (1) what data type does the field expect? (2) which column name matches? (3) do sample values confirm? |
| **Exception Handling** | All failures surface as explicit errors. No `except: pass`. Handler returns structured error responses. Pipeline raises on hard failures. |
| **Structured Output** | Temperature=0 for both LLM agents (determinism over creativity). JSON sanitization strips markdown code fences before parse. |

---

## Architecture

### Pipeline Overview

```
Lambda Event (s3filesource or file_content)
        │
        ▼
  handler.py  ──── I/O only (S3 fetch, event parse, HTTP response)
        │
        ▼
  langchain_pipeline.analyze_csv_content()  ──── orchestrator
        │
        ├── Stage 1: CSVParserAgent      (deterministic, no LLM)
        │     • Skips leading blank lines, reads first non-empty line as headers
        │     • Uses csv.reader for quoted-comma safety
        │     • Extracts column samples (up to 5 values per column)
        │
        ├── Stage 2: FieldMapperAgent    (LLM — proposer)
        │     • Claude 3 Haiku, temperature=0
        │     • Given: CSV column names + sample values per column
        │     • For each of 29 invoice fields: reason step-by-step, then map or null
        │     • Output: {field: {reasoning, from, confidence}} per field
        │
        ├── Stage 3: CriticAgent         (LLM — challenger)
        │     • Claude 3 Haiku, temperature=0, different system persona
        │     • Deterministic pre-check: auto-reject if proposed column ∉ CSV headers
        │     • LLM checks: column name semantics + sample value fit + ambiguity
        │     • Anti-false-positive bias baked into prompt
        │     • Output: {field: {verdict: APPROVED|REJECTED, reason}}
        │
        └── Stage 4: ScorerAgent         (deterministic, no LLM)
              • Counts only APPROVED fields
              • Denominator: len(UAEStandardTaxInvoiceModel.__fields__) = 31 (dynamic, stays correct if model changes)
              • Returns summary dict (null for rejected fields) + readiness score
```

### File Structure

```
gap_analyzer/main/
├── handler.py                  (refactored — I/O only)
├── langchain_pipeline.py       (refactored — pipeline orchestrator)
├── agents/
│   ├── __init__.py
│   ├── model_utils.py          (shared: field descriptions, JSON sanitizer, LLM factory)
│   ├── csv_agent.py            (Stage 1: deterministic CSV parsing)
│   ├── mapper_agent.py         (Stage 2: proposes mappings with CoT)
│   ├── critic_agent.py         (Stage 3: validates mappings, anti-FP bias)
│   └── scorer_agent.py         (Stage 4: deterministic scoring)
├── models.py                   (unchanged)
├── utils.py                    (unchanged)
```

---

## Stage-by-Stage Design

### Stage 1 — CSVParserAgent (`agents/csv_agent.py`)

**Responsibility:** Reliably extract column headers and sample values from raw CSV content.

**Why no LLM:** This is deterministic. Using an LLM here would add cost and introduce failure modes for a task that Python handles perfectly.

**Key fixes vs. current:**
- Skips leading blank lines, reads first non-empty line as headers — handles both CSV formats correctly
- Uses `csv.reader` (handles quoted commas like `"Smith, John"` correctly)
- Returns column samples as `{col: [val1, val2, ...]}` for use by mapper and critic

**Output contract:**
```python
headers: list[str]                        # ["InvoiceNo", "Date", "Amount", ...]
column_samples: dict[str, list[str]]      # {"InvoiceNo": ["INV-001", "INV-002"], ...}
```

---

### Stage 2 — FieldMapperAgent (`agents/mapper_agent.py`)

**Responsibility:** For each invoice field, propose which CSV column maps to it — or null.

**Pattern:** Chain-of-Thought prompting. The LLM must reason before deciding.

**Key prompt rules:**
1. Column names provided as explicit JSON array — no ambiguity about what's available
2. Sample values per column shown alongside names — both must confirm the mapping
3. Per-field reasoning required before the mapping decision
4. Temperature=0 for determinism
5. Explicit stakes framing: "100% certain or null"

**Prompt reasoning structure enforced per field:**
```
(a) What data type/format does this field expect?
(b) Which column name clearly indicates this content?
(c) Do the sample values confirm this?
→ If all three align: map. Otherwise: null.
```

**Output contract:**
```json
{
  "invoice_number": {
    "reasoning": "The field expects a unique invoice identifier. Column 'InvoiceNo' clearly indicates this. Sample values 'INV-001', 'INV-002' confirm alphanumeric IDs.",
    "from": ["InvoiceNo"],
    "confidence": 1.0
  },
  "buyer_name": {
    "reasoning": "No column name clearly represents a buyer's legal name. 'CustomerCode' is an ID not a name.",
    "from": null,
    "confidence": 0.0
  }
}
```

---

### Stage 3 — CriticAgent (`agents/critic_agent.py`)

**Responsibility:** Challenge every proposed mapping. Default stance: reject.

**Pattern:** Producer-Critic (Reflection). Different system persona from the mapper: "compliance auditor" not "field mapper." This prevents shared cognitive bias.

**Two-layer validation:**

**Layer A — Deterministic (no LLM):**
- If the proposed column name is not in `headers` list → auto-reject immediately
- This catches LLM hallucinations before spending tokens on critique

**Layer B — LLM critique:**
- Does the column name unambiguously represent this invoice field?
- Do the sample values look like valid data for this field? (dates look like dates, amounts are numeric, names are not codes)
- Is there any plausible alternative interpretation that would make it wrong?

**Anti-false-positive framing in prompt:**
```
FALSE POSITIVE = "approved" when wrong → user submits non-compliant invoice → legal/financial penalties → CATASTROPHIC
FALSE NEGATIVE = "rejected" when correct → lower readiness score → HARMLESS
If any doubt exists → REJECT.
```

**Output contract:**
```json
{
  "invoice_number": {"verdict": "APPROVED", "reason": "Column name and values confirm unique invoice IDs"},
  "buyer_name":     {"verdict": "REJECTED", "reason": "No mapping proposed"},
  "seller_city":    {"verdict": "REJECTED", "reason": "Sample values '12345', '67890' look like postal codes, not city names"}
}
```

---

### Stage 4 — ScorerAgent (`agents/scorer_agent.py`)

**Responsibility:** Deterministic score calculation from validated mappings.

**Key fixes vs. current:**
- Denominator derived dynamically: `len(UAEStandardTaxInvoiceModel.__fields__)` — currently 31, stays correct automatically if model ever changes
- Counts only fields with `verdict == "APPROVED"` — not just non-null
- Returns clean summary (null for all non-approved fields)

**Output contract:**
```python
summary: dict          # {field: {"from": [col]} | null}
readiness_score: float # 0.0 – 100.0
```

---

## Prompt Design Decisions

### Why temperature=0?

The original used `temperature=0.3`. For a compliance mapping task, creative variation is harmful. We want the most deterministic, consistent output the model can produce. Temperature=0 (or as close as the API allows) is correct here.

### Why show sample values to the mapper AND the critic?

Column names alone are insufficient. A column named `"ref"` could be an invoice reference, a customer reference, or an internal code. Sample values like `"INV-2024-001"` vs `"CUST-4512"` vs `"REF_XYZ"` distinguish these cases unambiguously.

### Why a separate critic persona?

From the Producer-Critic pattern: a critic with the same system prompt as the mapper will exhibit the same biases. The mapper is instructed to "propose mappings." If the same agent reviews its own work, it will defend its proposals. The critic is given a completely different identity: "compliance auditor whose job is to catch incorrect mappings." This structural separation creates genuine tension.

### Why enforce CoT reasoning in the mapper?

Single-step answers ("map this field to that column") are fragile. Requiring the model to articulate its reasoning before committing to a mapping:
1. Forces consideration of data types and sample values
2. Makes reasoning visible for debugging
3. Causes the model to self-correct mid-reasoning ("wait, those values don't look like dates...")

---

## What Does NOT Change

- `models.py` — unchanged (29 fields, existing descriptions)
- `utils.py` — unchanged (not used by Lambda, kept for dev tooling)
- LLM model — still Claude 3 Haiku via AWS Bedrock (`anthropic.claude-3-haiku-20240307-v1:0`)
- AWS infrastructure — still Lambda + S3 + Bedrock
- Response format — same `{summary, readiness_score}` shape
- No new features, no new endpoints, no new invoice fields

---

## Accuracy Improvement Summary

| Bug / Weakness | Current Behavior | After Redesign |
|---|---|---|
| Header row index | Hardcoded `lines[1]` — works only if CSV has a leading blank line; breaks for standard CSVs (score → 0) | Skips leading blank lines, reads first non-empty line as headers |
| Score denominator | Hardcoded 31 (correct, but brittle) | Dynamic `len(__fields__)` stays in sync if model changes |
| Silent JSON failure | `except: pass` → score=0, no error | Raises exception → handler returns 500 with message |
| Hallucinated columns | LLM can invent column names, pass validation | Critic auto-rejects any column not in `headers` list |
| Semantic validation | Only checks column name exists in CSV | Critic checks name semantics AND sample value fit |
| Critique layer | None — mapper output goes straight to score | Dedicated CriticAgent challenges every mapping |
| Cognitive overload | 29 fields in one prompt → instruction neglect | CoT reasoning enforced per-field before each decision |
| JSON markdown wrapping | `json.loads("```json...```")` throws | Sanitizer strips code fences before parse |
| S3 URI edge case | Unhandled `ValueError` | Explicit validation with structured 400 response |
| Temperature | 0.3 (creative) | 0.0 (deterministic) |

---

## LLM Call Budget

| Stage | LLM Calls | Model | Notes |
|---|---|---|---|
| CSVParserAgent | 0 | — | Pure Python |
| FieldMapperAgent | 1 | Claude 3 Haiku | Maps all 29 fields, CoT per field |
| CriticAgent | 0–1 | Claude 3 Haiku | 0 if all mappings are auto-rejected; 1 otherwise |
| ScorerAgent | 0 | — | Pure Python |
| **Total** | **1–2** | — | vs. 1 in current (but with real validation) |

---

## References

- Gulli, Antonio. *Agentic Design Patterns: A Hands-On Guide to Building Intelligent Systems*. Springer, 2024. Patterns referenced: Prompt Chaining, Reflection (Producer-Critic), Guardrails, Chain-of-Thought Reasoning, Exception Handling and Recovery, Structured Output.
