import json
from langchain_pipeline import analyze_csv_content
import boto3

def lambda_handler(event, context):
    print("this is value of event", event)

    s3_file = event.get("s3filesource")
    file_content = event.get("file_content")

    if s3_file:
        if not s3_file.startswith("s3://"):
            raise ValueError("s3filesource must start with s3://")
        s3_parts = s3_file.replace("s3://", "").split("/", 1)
        bucket, key = s3_parts
        s3 = boto3.client("s3")
        obj = s3.get_object(Bucket=bucket, Key=key)
        file_content = obj["Body"].read().decode("utf-8")
        

    if not file_content:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": "CSV file not provided",
                "s3_file": s3_file,
                "file_content": file_content
            }),
            "headers": {"Content-Type": "application/json"}
        }

    summary = analyze_csv_content(file_content)
    print("-------summary from llm ------", summary)
    readiness_score = 0
    total_fields = 31

    available_headers_1 = file_content.split('\n')
    available_headers_2 = available_headers_1[1]
    available_headers_3 = available_headers_2.split(',')
    
    print('------this is list of available_headers fetched -  ', available_headers_1, available_headers_2, available_headers_3)

    try:
        summary = json.loads(summary)
        total_field_mapped_successfully = 0
        for key, value in summary.items():
            
            if (
                value and value.get('from') and isinstance(value.get('from'), list) and len(value['from']) > 0 and 
                value['from'][0] and value['from'][0] != 'null' and value['from'][0] in available_headers_3
            ):
                print(value, key)
            else:
                summary[key] = None
        for _, value in summary.items():
            if value and value != 'null':
                total_field_mapped_successfully += 1
        readiness_score = (total_field_mapped_successfully*100)/total_fields
        print("readiness score calculated till now - ", readiness_score)

    except Exception as e:
        print('-----Error calculating the readiness -----', e)
        pass
    return {
        "statusCode": 200,
        "body": {"summary": summary, "readiness_score": readiness_score},
        "headers": {"Content-Type": "application/json"}
    }
