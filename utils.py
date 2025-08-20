import boto3
import csv
import io
import json

def read_csv_as_string(file_path: str) -> str:
    """
    Reads a CSV file from local path or S3 and returns its content as a string.

    Args:
        file_path (str): Local file path or S3 URI (e.g., s3://bucket/key)

    Returns:
        str: Content of the CSV file as a string
    """
    if file_path.startswith("s3://"):
        # Parse bucket and key
        s3 = boto3.client("s3")
        path_parts = file_path.replace("s3://", "").split("/", 1)
        bucket, key = path_parts[0], path_parts[1]

        # Get object from S3
        response = s3.get_object(Bucket=bucket, Key=key)
        content = response['Body'].read().decode('utf-8')

    else:
        # Local file
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

    return content


def read_json_as_string(file_path: str) -> str:
    """
    Reads a JSON file from local disk or S3 and returns its content as a string.

    Args:
        file_path (str): Path to the JSON file. Supports local path or S3 URI (s3://bucket/key)

    Returns:
        str: JSON content as a string
    """
    if file_path.startswith("s3://"):
        # S3 file
        s3 = boto3.client("s3")
        bucket, key = file_path.replace("s3://", "").split("/", 1)
        response = s3.get_object(Bucket=bucket, Key=key)
        content_bytes = response['Body'].read()
        json_obj = json.loads(content_bytes.decode("utf-8"))
    else:
        # Local file
        with open(file_path, "r", encoding="utf-8") as f:
            json_obj = json.load(f)

    # Return as pretty-printed string
    return json.dumps(json_obj, indent=2)
