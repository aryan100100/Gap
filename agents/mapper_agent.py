import json
import logging

from langchain_core.messages import HumanMessage

from agents.model_utils import get_field_descriptions, get_llm, sanitize_json
from agents.csv_agent import format_samples_for_prompt

LOGGER = logging.getLogger(__name__)


def _build_fields_section(field_descriptions: dict[str, str]) -> str:
    lines = []
    for i, (name, desc) in enumerate(field_descriptions.items(), 1):
        lines.append(f"{i}. {name}\n   {desc}")
    return "\n\n".join(lines)


def map_all_fields(headers: list[str], column_samples: dict[str, list[str]]) -> dict:
    """
    Stage 2 — FieldMapperAgent.
    Proposes a CSV column mapping for each invoice field using Chain-of-Thought reasoning.
    Returns {field_name: {"reasoning": str, "from": [col] | null, "confidence": float}}.
    """
    field_descriptions = get_field_descriptions()
    fields_section = _build_fields_section(field_descriptions)
    samples_section = format_samples_for_prompt(column_samples)

    prompt = f"""You are a strict UAE PINT eInvoicing field mapper. Map CSV columns to invoice fields.

AVAILABLE CSV COLUMNS — the ONLY valid column names you may reference:
{json.dumps(headers, indent=2)}

SAMPLE VALUES PER COLUMN:
{samples_section}

INVOICE FIELDS TO MAP:
{fields_section}

RULES:
1. You may ONLY use column names from the "AVAILABLE CSV COLUMNS" list. Never invent or guess column names.
2. For every field, reason through three questions before deciding:
   (a) What data type and format does this field expect?
   (b) Which column name from the list clearly signals this content?
   (c) Do the sample values from that column confirm the match?
3. Map only when ALL THREE questions align. If any doubt exists — output null.
4. This is a UAE government financial compliance system. A wrong mapping (false positive) causes legal harm to the user. A missed mapping only lowers the score — harmless.
5. Do NOT map based on column name alone. Sample values must also confirm.

OUTPUT — strict JSON only, no markdown, no commentary:
{{
  "field_name": {{
    "reasoning": "(a) ... (b) ... (c) ...",
    "from": ["exact_column_name"] or null,
    "confidence": 1.0 or 0.0
  }},
  ...one entry for every invoice field listed above...
}}"""

    llm = get_llm(max_tokens=4096)
    LOGGER.info("FieldMapperAgent: invoking LLM")
    response = llm.invoke([HumanMessage(content=prompt)])
    raw = sanitize_json(response.content)
    LOGGER.debug("FieldMapperAgent raw response:\n%s", raw)

    mappings = json.loads(raw)
    proposed = sum(1 for v in mappings.values() if v and v.get("from"))
    LOGGER.info("FieldMapperAgent: proposed %d / %d mappings", proposed, len(mappings))
    return mappings
