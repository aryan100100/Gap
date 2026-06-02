import json
import logging

from langchain_core.messages import HumanMessage

from agents.model_utils import get_field_descriptions, get_llm, sanitize_json

LOGGER = logging.getLogger(__name__)


def validate_all_mappings(
    mapper_output: dict,
    headers: list[str],
    column_samples: dict[str, list[str]],
    model_class=None,
) -> dict:
    """
    Stage 3 — CriticAgent.
    Challenges every proposed mapping with two layers:

    Layer A (deterministic): auto-reject any mapping whose column does not exist
    in the CSV headers list — catches LLM hallucinations before spending tokens.

    Layer B (LLM): critique remaining mappings using a compliance auditor persona
    with an explicit anti-false-positive bias baked into the prompt.

    Returns {field_name: {"verdict": "APPROVED"|"REJECTED", "reason": str, "mapping": dict|null}}.
    """
    field_descriptions = get_field_descriptions(model_class)
    auto_rejected: dict[str, str] = {}
    needs_review: dict[str, dict] = {}

    for field, result in mapper_output.items():
        proposed_col = (
            result.get("from", [None])[0]
            if result and isinstance(result.get("from"), list) and result["from"]
            else None
        )

        if not proposed_col or proposed_col == "null":
            # Mapper itself said null — no review needed
            continue

        if proposed_col not in headers:
            # Layer A: column doesn't exist — auto-reject immediately
            LOGGER.warning(
                "CriticAgent auto-reject: field '%s' references non-existent column '%s'",
                field,
                proposed_col,
            )
            auto_rejected[field] = f"Column '{proposed_col}' does not exist in CSV headers"
        else:
            needs_review[field] = {
                "proposed_column": proposed_col,
                "sample_values": [v for v in column_samples.get(proposed_col, []) if v][:5],
                "mapper_reasoning": result.get("reasoning", ""),
            }

    # Layer B: LLM critique for fields that passed the deterministic check
    llm_verdicts: dict[str, dict] = {}
    if needs_review:
        review_items = []
        for field, data in needs_review.items():
            desc = field_descriptions.get(field, field)
            review_items.append(
                f'Field: "{field}"\n'
                f"Description: {desc}\n"
                f'Proposed column: "{data["proposed_column"]}"\n'
                f"Sample values: {json.dumps(data['sample_values'])}\n"
                f"Mapper reasoning: {data['mapper_reasoning']}"
            )

        review_block = "---".join(f"\n{item}\n" for item in review_items)
        prompt = f"""You are a UAE PINT eInvoicing compliance auditor. Your sole job is to catch incorrect field mappings before they reach the user.

CRITICAL CONTEXT:
- FALSE POSITIVE = you approve a wrong mapping → user believes their CSV is compliant → submits to UAE government → legal and financial penalties → CATASTROPHIC
- FALSE NEGATIVE = you reject a correct mapping → readiness score is slightly lower → HARMLESS
- Default stance: REJECT. Only APPROVE when you are certain beyond any reasonable doubt.

DOMAIN RULES — apply these before evaluating any mapping:
- buyer_address_line_1 / buyer_city / buyer_country_* fields must map to BILLING address columns, not delivery/shipping/dispatch columns. If the proposed column contains "delivery", "ship", "dispatch", or "consign" in its name → REJECT even if the values look correct.
- seller_electronic_address / buyer_electronic_address must be a Peppol Participant ID (format: scheme:identifier, e.g. "9915:ae.taxreg.123"). APPROVE if the sample values are Peppol IDs — the column name does not matter. REJECT only if the sample values are actual email addresses (user@domain.com format).
- payment_means_type_code must be a UNCL 4461 numeric code ("31", "42", "48", "97") or "ZZZ". Plain-text payment descriptions ("Wire Transfer", "Credit Card", "Due on Receipt") are not valid → REJECT.
- invoice_number must be an invoice identifier (e.g. "INV-001", "2025-00123"). Internal database IDs, UUIDs, or document reference codes are not invoice numbers → REJECT.
- tax_category_code / invoiced_item_tax_category_code must be a tax category code ("S", "Z", "E", "O"). TRN numbers, VAT registration numbers, or tax description strings are not valid → REJECT.
- payment_card_primary_account_number must be a full PAN (≥15 digits). Partial card numbers, last-4-digits, or masked values are not valid → REJECT.

For each proposed mapping below, evaluate ALL three of the following:
1. Does the column name unambiguously and specifically represent this invoice field? (Not just plausible — unambiguous.)
2. Do the sample values look exactly like valid data for this field? (Dates look like dates, amounts are numeric, names are readable strings — not codes or IDs.)
3. Is there any plausible alternative interpretation of this column that would make it wrong? If yes → REJECT.

MAPPINGS TO REVIEW:
{review_block}

OUTPUT — strict JSON only, no markdown:
{{
  "field_name": {{
    "verdict": "APPROVED" or "REJECTED",
    "reason": "one concise line explaining the decision"
  }},
  ...one entry per field listed above...
}}"""

        llm = get_llm()  # No token limit - uses model's full capacity
        LOGGER.info("CriticAgent: LLM reviewing %d proposed mappings", len(needs_review))
        response = llm.invoke([HumanMessage(content=prompt)])
        raw = sanitize_json(response.content)
        LOGGER.debug("CriticAgent raw response:\n%s", raw)
        llm_verdicts = json.loads(raw)

    # Assemble final validated results for ALL 31 fields
    validated: dict[str, dict] = {}
    for field in field_descriptions:
        mapper_result = mapper_output.get(field)
        proposed_col = (
            mapper_result.get("from", [None])[0]
            if mapper_result
            and isinstance(mapper_result.get("from"), list)
            and mapper_result["from"]
            else None
        )

        if field in auto_rejected:
            validated[field] = {
                "verdict": "REJECTED",
                "reason": auto_rejected[field],
                "mapping": None,
            }

        elif field in llm_verdicts:
            verdict = llm_verdicts[field].get("verdict", "REJECTED")
            validated[field] = {
                "verdict": verdict,
                "reason": llm_verdicts[field].get("reason", ""),
                "mapping": {"from": [proposed_col]} if verdict == "APPROVED" else None,
            }

        else:
            # No mapping was proposed for this field
            validated[field] = {
                "verdict": "REJECTED",
                "reason": "No mapping proposed",
                "mapping": None,
            }

    approved = sum(1 for v in validated.values() if v["verdict"] == "APPROVED")
    LOGGER.info("CriticAgent: APPROVED %d / %d fields", approved, len(validated))
    return validated
