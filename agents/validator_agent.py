import csv
import io
import json
import logging

from langchain_core.messages import HumanMessage

from agents.model_utils import get_llm, sanitize_json

LOGGER = logging.getLogger(__name__)


class CSVValidationError(ValueError):
    """Raised when the uploaded file fails structural validation."""

    def __init__(self, reason: str, suggestion: str = ""):
        self.reason = reason
        self.suggestion = suggestion
        super().__init__(reason)


def _extract_first_rows(file_content: str, n: int = 4) -> list[list[str]]:
    """Return the first n non-empty rows as lists of string cells."""
    lines = [line for line in file_content.splitlines() if line.strip()]
    rows = []
    reader = csv.reader(io.StringIO("\n".join(lines[:20])))
    for i, row in enumerate(reader):
        if i >= n:
            break
        rows.append([cell.strip() for cell in row])
    return rows


def _format_rows_for_prompt(rows: list[list[str]]) -> str:
    """Format rows as a readable table for the LLM."""
    lines = []
    for i, row in enumerate(rows):
        label = "Row 0 (candidate header)" if i == 0 else f"Row {i} (data)"
        cells = " | ".join(f'"{c}"' if c else '""' for c in row[:10])
        lines.append(f"  {label}: {cells}")
    return "\n".join(lines)


def validate_csv_structure(file_content: str) -> None:
    """
    Stage 0 — ValidatorAgent.

    Uses an LLM to confirm that row 0 of the CSV is a genuine header row
    (column names that describe the data below), not a data row, report title,
    merged section header, or empty filler row.

    Raises CSVValidationError with a user-facing reason + suggestion if the
    file structure is not what the pipeline expects.
    """
    rows = _extract_first_rows(file_content, n=4)

    if not rows:
        raise CSVValidationError(
            reason="The uploaded file appears to be empty.",
            suggestion="Please upload a CSV or Excel file with at least one header row and one data row.",
        )

    if len(rows) == 1:
        raise CSVValidationError(
            reason="The file contains only one row and no data rows.",
            suggestion="Please upload a file with a header row followed by at least one row of invoice data.",
        )

    formatted = _format_rows_for_prompt(rows)
    num_cols = len(rows[0])

    prompt = f"""You are a data file inspector. Your job is to determine whether the FIRST ROW of a CSV file is a proper header row (column names) or something else.

Here are the first {len(rows)} rows of the uploaded file ({num_cols} columns):

{formatted}

A valid header row:
- Contains human-readable column names that DESCRIBE the data in the rows below (e.g. "Invoice Number", "Customer Name", "Tax Amount", "Date")
- Is NOT raw data (actual invoice values, amounts, dates, IDs)
- Is NOT a report title or section heading (e.g. "Monthly Report - May 2025", "CONFIDENTIAL")
- Is NOT a merged multi-row header where row 0 is a group label and row 1 contains the real column names
- Is NOT entirely empty or filled with placeholder values like "Column1", "Column2"
- May contain some empty cells in a valid header row — this alone does not disqualify it

Edge cases to handle carefully:
- Numeric column names like "2024", "Q1", "1", "2" CAN be valid headers in financial/pivot tables
- Arabic or non-Latin column names are valid headers
- Short abbreviations like "TRN", "VAT", "QTY", "UOM" are valid headers
- A column named "Sr No", "S.No.", "#", "Row" or "Index" is a filler/index column — acceptable if the rest of the row are real headers
- If row 0 looks like actual invoice data (e.g. real amounts, real dates, real customer names as values not labels) it is NOT a header row

Respond ONLY with a JSON object. No markdown, no explanation outside the JSON.

{{
  "is_valid_header": true or false,
  "confidence": "high" | "medium" | "low",
  "reason": "one sentence explaining your verdict",
  "suggestion": "one sentence telling the user what to fix (only if is_valid_header is false, else empty string)"
}}"""

    llm = get_llm()
    LOGGER.debug("ValidatorAgent prompt:\n%s", prompt)

    response = llm.invoke([HumanMessage(content=prompt)])
    raw = sanitize_json(response.content)

    LOGGER.debug("ValidatorAgent raw response: %s", raw)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        LOGGER.warning("ValidatorAgent: failed to parse LLM response as JSON: %s", raw)
        raise CSVValidationError(
            reason="Could not validate the file structure (LLM response parse error).",
            suggestion="Please ensure your file has a clear header row in row 0.",
        ) from exc

    is_valid = result.get("is_valid_header", True)
    confidence = result.get("confidence", "high")
    reason = result.get("reason", "")
    suggestion = result.get("suggestion", "")

    LOGGER.info(
        "ValidatorAgent verdict: is_valid_header=%s confidence=%s reason=%s",
        is_valid,
        confidence,
        reason,
    )

    if not is_valid:
        raise CSVValidationError(reason=reason, suggestion=suggestion)

    if confidence == "low":
        LOGGER.warning(
            "ValidatorAgent: low confidence on header detection — proceeding but results may be unreliable. Reason: %s",
            reason,
        )
