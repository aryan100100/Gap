import logging

import boto3

from langchain_pipeline import analyze_csv_content

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)


def lambda_handler(event, context):
    LOGGER.info("Lambda invoked with event: %s", event)

    s3_file = event.get("s3filesource")
    file_content = event.get("file_content")

    if s3_file:
        if not s3_file.startswith("s3://"):
            return _error(400, "s3filesource must start with 's3://'")
        parts = s3_file.replace("s3://", "").split("/", 1)
        if len(parts) != 2 or not parts[1]:
            return _error(400, "Invalid s3filesource. Expected format: s3://bucket/key")
        bucket, key = parts
        obj = boto3.client("s3").get_object(Bucket=bucket, Key=key)
        file_content = obj["Body"].read().decode("utf-8")

    if not file_content or not file_content.strip():
        return _error(400, "CSV file not provided")

    use_case = event.get("use_case", "UC1") or "UC1"

    try:
        summary, readiness_score, breakdown = analyze_csv_content(file_content, use_case=use_case)
    except Exception as e:
        LOGGER.error("Pipeline failed: %s", e, exc_info=True)
        return _error(500, f"Analysis failed: {str(e)}")

    return {
        "statusCode": 200,
        "body": {"summary": summary, "readiness_score": readiness_score, "breakdown": breakdown},
        "headers": {"Content-Type": "application/json"},
    }


def _error(status_code: int, message: str) -> dict:
    LOGGER.error("Returning %d: %s", status_code, message)
    return {
        "statusCode": status_code,
        "body": {"error": message},
        "headers": {"Content-Type": "application/json"},
    }
