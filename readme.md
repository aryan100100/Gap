# Gap Analyzer

A pipeline that maps CSV invoices to JSON using Google's Gemini LLM.

## Setup

1. **Get an API Key**
   Go to [Google AI Studio](https://aistudio.google.com/app/apikey) and create a free API key.

2. **Set the API Key**
   Export the key in your terminal so the script can use it:
   ```bash
   export GEMINI_API_KEY="your_api_key_here"
   ```

3. **Install Dependencies**
   Create a virtual environment and install the requirements:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

## Running the Pipeline

Run the handler script against a sample CSV:

```bash
python3 -c "
import json, logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
from handler import lambda_handler

with open('almost_right.csv') as f:
    content = f.read()

result = lambda_handler({'file_content': content}, None)
body = result['body']
print(f'Score: {body[\"readiness_score\"]}%')
for cat, data in body.get('breakdown', {}).items():
    print(f'  {cat}: {data[\"approved\"]}/{data[\"total\"]} ({data[\"score\"]}%)')
"
```
