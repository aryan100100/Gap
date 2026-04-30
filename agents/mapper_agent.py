import json
import logging

from langchain_core.messages import HumanMessage

from agents.csv_agent import format_samples_for_prompt
from agents.model_utils import get_field_descriptions, get_llm, sanitize_json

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

DOMAIN RULES — apply before selecting any column:
6. buyer_address_line_1 / buyer_city / buyer_country_* → prefer columns containing "billing" in their name over columns containing "delivery", "ship", "dispatch", or "consign". If only delivery/shipping columns exist, output null.
7. seller_electronic_address / buyer_electronic_address → must be a Peppol Participant ID column (values like "9915:ae.taxreg.123" or "0088:1234567890123"). Never map to an email address column.
8. payment_means_type_code → must map to a column whose values are UNCL 4461 codes ("31", "42", "48", "97", "ZZZ"). Never map to plain-text payment descriptions like "Wire Transfer" or "Due on Receipt".
9. invoice_number → must be an invoice identifier column (values like "INV-001", "2025-00123"). Do not map to internal database IDs, UUIDs, or document reference codes.
10. tax_category_code / invoiced_item_tax_category_code → values must be tax category codes ("S", "Z", "E", "O"). TRN numbers or tax description strings are not valid.
11. payment_card_primary_account_number → values must be a full PAN (≥15 digits). Partial card numbers or last-4-digit values are not valid.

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
