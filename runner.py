"""
Subprocess runner — invoked by compare.py to isolate v1 and v2 in separate processes.
Usage: python runner.py <v1|v2> <csv_path>
"""

import json
import os
import sys
import warnings

warnings.filterwarnings("ignore")

version = sys.argv[1]
csv_path = sys.argv[2]
use_case = sys.argv[3] if len(sys.argv) > 3 else "UC1"

ROOT = os.path.dirname(os.path.abspath(__file__))

if version == "v1":
    # Insert v1 dir first so 'langchain_pipeline' resolves to v1/langchain_pipeline.py
    sys.path.insert(0, os.path.join(ROOT, "v1"))
else:
    sys.path.insert(0, ROOT)

from handler import lambda_handler  # noqa: E402

with open(csv_path, encoding="utf-8") as f:
    content = f.read()

result = lambda_handler({"file_content": content, "use_case": use_case}, None)
body = result.get("body", {})

# Normalise: always output {summary, readiness_score} or {error}
if result.get("statusCode") == 200:
    out = {"summary": body.get("summary", {}), "readiness_score": body.get("readiness_score", 0), "breakdown": body.get("breakdown", {})}
else:
    out = {"error": body.get("error", "unknown"), "summary": {}, "readiness_score": 0}

print(json.dumps(out))
