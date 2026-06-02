from models import FIELD_CATEGORIES, GREEN_CONFIDENCE_THRESHOLD


def _classify_color(verdict: str, confidence: float, sample_values: list[str]) -> str:
    if verdict != "APPROVED":
        return "red"
    has_data = any(v.strip() for v in (sample_values or []))
    if confidence >= GREEN_CONFIDENCE_THRESHOLD and has_data:
        return "green"
    return "yellow"


def calculate_score(
    validated: dict,
    confidence_map: dict[str, float],
    column_samples: dict[str, list[str]],
    model_class,
) -> tuple[dict, float, dict]:
    """
    Stage 4 — ScorerAgent.
    Counts APPROVED mappings (green + yellow both count). Returns (summary, readiness_score, breakdown).
    summary: {field: {"from": [col], "reason": str, "confidence": float, "color": str}
                    | {"verdict": "REJECTED", "reason": str, "color": "red"}}
    breakdown: {category: {"score": float, "approved": int, "total": int, "fields": [...]}}
    readiness_score: 0.0 – 100.0
    """
    summary: dict = {}
    approved = 0
    total_fields = len(validated)

    field_color: dict[str, str] = {}
    field_from: dict[str, list[str]] = {}

    for field, result in validated.items():
        confidence = confidence_map.get(field, 0.0)
        verdict = result.get("verdict", "REJECTED")

        if verdict == "APPROVED" and result.get("mapping"):
            col_names: list[str] = result["mapping"].get("from", [])
            samples = column_samples.get(col_names[0], []) if col_names else []
            color = _classify_color("APPROVED", confidence, samples)
            summary[field] = {
                **result["mapping"],
                "reason": result.get("reason", ""),
                "confidence": confidence,
                "color": color,
            }
            approved += 1
            field_color[field] = color
            field_from[field] = col_names
        else:
            summary[field] = {"verdict": "REJECTED", "reason": result.get("reason", ""), "color": "red"}
            field_color[field] = "red"

    readiness_score = round((approved / total_fields) * 100, 2) if total_fields else 0.0

    model_field_names = set(model_class.model_fields.keys())
    breakdown: dict = {}
    for category, category_fields in FIELD_CATEGORIES.items():
        active_fields = [f for f in category_fields if f in model_field_names]
        total = len(active_fields)
        approved_fields = []
        for f in active_fields:
            if field_color.get(f) in ("green", "yellow"):
                approved_fields.append({
                    "field": f,
                    "from": field_from.get(f, []),
                    "color": field_color[f],
                })
        cat_approved = len(approved_fields)
        cat_score = round((cat_approved / total) * 100, 2) if total else 0.0
        breakdown[category] = {
            "score": cat_score,
            "approved": cat_approved,
            "total": total,
            "fields": approved_fields,
        }

    return summary, readiness_score, breakdown
