import csv
import io


def extract_headers(file_content: str) -> list[str]:
    """
    Extract column headers from the first non-empty line of the CSV.
    Handles both formats:
      - Standard CSV: headers on line 0
      - CSVs with a leading blank line: headers on line 1
    Uses csv.reader to correctly handle quoted commas (e.g. "Smith, John").
    """
    non_empty_lines = [line for line in file_content.splitlines() if line.strip()]
    if not non_empty_lines:
        raise ValueError("CSV content is empty")
    reader = csv.reader(io.StringIO(non_empty_lines[0]))
    headers = [h.strip() for h in next(reader)]
    if not headers or all(h == "" for h in headers):
        raise ValueError("No column headers found in CSV")
    return headers


def get_column_samples(file_content: str, n: int = 5) -> dict[str, list[str]]:
    """
    Return up to n sample values per column as {column_name: [val1, val2, ...]}.
    Skips leading blank lines before passing to DictReader so headers are
    always on the first row the reader sees.
    """
    stripped = "\n".join(line for line in file_content.splitlines() if line.strip())
    reader = csv.DictReader(io.StringIO(stripped))
    samples: dict[str, list[str]] = {}
    for i, row in enumerate(reader):
        if i >= n:
            break
        for col, val in row.items():
            col = col.strip() if col else col
            samples.setdefault(col, []).append(str(val).strip() if val else "")
    return samples


def format_samples_for_prompt(column_samples: dict[str, list[str]]) -> str:
    """Format column samples as a readable block for LLM prompts."""
    lines = []
    for col, values in column_samples.items():
        non_empty = [v for v in values if v][:3]
        sample_str = " | ".join(f'"{v}"' for v in non_empty) if non_empty else "(no data)"
        lines.append(f'  "{col}": {sample_str}')
    return "\n".join(lines)
