import logging

from agents import critic_agent, csv_agent, mapper_agent, scorer_agent, validator_agent

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)


def analyze_csv_content(file_content: str, use_case: str = "UC1") -> tuple[dict, float, dict]:
    """
    Multi-agent pipeline: CSV → UAE PINT invoice readiness score.

    Stage 0 — ValidatorAgent   (LLM): confirm row 0 is a genuine header row
    Stage 1 — CSVParserAgent   (deterministic): extract headers and column samples
    Stage 2 — FieldMapperAgent (LLM + CoT):    propose column → field mappings
    Stage 3 — CriticAgent      (LLM + anti-FP bias): challenge every mapping
    Stage 4 — ScorerAgent      (deterministic): count only APPROVED mappings

    Raises on hard failure — caller is responsible for error handling.
    """
    from models import get_model_for_use_case
    model_class = get_model_for_use_case(use_case)
    LOGGER.info("Pipeline use_case=%s model=%s (%d fields)", use_case, model_class.__name__, len(model_class.model_fields))

    LOGGER.info("Pipeline Stage 0: CSV structure validation (LLM)")
    validator_agent.validate_csv_structure(file_content)

    LOGGER.info("Pipeline Stage 1: CSV parsing")
    headers = csv_agent.extract_headers(file_content)
    column_samples = csv_agent.get_column_samples(file_content)
    LOGGER.info("Found %d columns: %s", len(headers), headers)

    LOGGER.info("Pipeline Stage 2: Field mapping (LLM + CoT)")
    raw_mappings = mapper_agent.map_all_fields(headers, column_samples, model_class=model_class, use_case=use_case)

    LOGGER.info("Pipeline Stage 3: Critic validation (LLM + anti-FP bias)")
    validated = critic_agent.validate_all_mappings(raw_mappings, headers, column_samples, model_class=model_class)

    LOGGER.info("Pipeline Stage 4: Scoring")
    confidence_map = {f: v.get("confidence", 0.0) for f, v in raw_mappings.items()}
    summary, readiness_score, breakdown = scorer_agent.calculate_score(
        validated, confidence_map, column_samples, model_class
    )

    LOGGER.info("Pipeline complete — readiness score: %.2f%%", readiness_score)
    return summary, readiness_score, breakdown
