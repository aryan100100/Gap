from models import UAEStandardTaxInvoiceModel

TOTAL_FIELDS = len(UAEStandardTaxInvoiceModel.model_fields)  # 38 fields (updated from 31), derived dynamically


def calculate_score(validated: dict) -> tuple[dict, float]:
    """
    Stage 4 — ScorerAgent.
    Counts only APPROVED mappings. Returns (summary, readiness_score).
    summary: {field: {"from": [col], "reason": str} | {"verdict": "REJECTED", "reason": str}}
    readiness_score: 0.0 – 100.0
    """
    summary: dict = {}
    approved = 0

    for field, result in validated.items():
        reason = result.get("reason", "")
        if result.get("verdict") == "APPROVED" and result.get("mapping"):
            summary[field] = {**result["mapping"], "reason": reason}
            approved += 1
        else:
            summary[field] = {"verdict": "REJECTED", "reason": reason}

    readiness_score = round((approved / TOTAL_FIELDS) * 100, 2)
    return summary, readiness_score
