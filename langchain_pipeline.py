import logging

from agents import critic_agent, csv_agent, mapper_agent, scorer_agent

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)


def analyze_csv_content(file_content: str) -> tuple[dict, float]:
    """
    Multi-agent pipeline: CSV → UAE PINT invoice readiness score.

    Stage 1 — CSVParserAgent   (deterministic): extract headers and column samples
    Stage 2 — FieldMapperAgent (LLM + CoT):    propose column → field mappings
    Stage 3 — CriticAgent      (LLM + anti-FP bias): challenge every mapping
    Stage 4 — ScorerAgent      (deterministic): count only APPROVED mappings

    Raises on hard failure — caller is responsible for error handling.
    """
    LOGGER.info("Pipeline Stage 1: CSV parsing")
    headers = csv_agent.extract_headers(file_content)
    column_samples = csv_agent.get_column_samples(file_content)
    LOGGER.info("Found %d columns: %s", len(headers), headers)

    LOGGER.info("Pipeline Stage 2: Field mapping (LLM + CoT)")
    raw_mappings = mapper_agent.map_all_fields(headers, column_samples)

    LOGGER.info("Pipeline Stage 3: Critic validation (LLM + anti-FP bias)")
    validated = critic_agent.validate_all_mappings(raw_mappings, headers, column_samples)

    LOGGER.info("Pipeline Stage 4: Scoring")
    summary, readiness_score = scorer_agent.calculate_score(validated)

    LOGGER.info("Pipeline complete — readiness score: %.2f%%", readiness_score)
    return summary, readiness_score
