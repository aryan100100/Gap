# test_lambda.py
from handler import lambda_handler

with open(
    "/home/nehan/Desktop/Work/gap_analyzer/file_with_synonyms_columns_missing_data - final_testing_csv_with_synonym_headers.csv"
) as f:
    content = f.read()

result = lambda_handler({"file_content": content}, None)
print("Readiness score:", result["body"]["readiness_score"])
