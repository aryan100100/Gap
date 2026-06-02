import os

import boto3
from langchain_aws import ChatBedrock
from pydantic import BaseModel

_bedrock_client = None


def _get_bedrock_client():
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client("bedrock-runtime", region_name=os.getenv("BEDROCK_REGION", "us-east-1"))
    return _bedrock_client


def get_field_descriptions(model_class: type[BaseModel] | None = None) -> dict[str, str]:
    if model_class is None:
        from models import UC1StandardTaxInvoice
        model_class = UC1StandardTaxInvoice
    return {
        name: (info.description or name)
        for name, info in model_class.model_fields.items()
    }


def sanitize_json(text: str) -> str:
    """
    Remove markdown code fences and extract clean JSON from LLM response.
    Handles both ```json and ``` fences.
    """
    text = text.strip()

    # Remove markdown code fences
    if text.startswith("```"):
        lines = text.split("\n")
        # Skip first line (```json or ```)
        start = 1
        # Find closing ``` or use end of text
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip() == "```":
                end = i
                break
        text = "\n".join(lines[start:end])

    # Trim whitespace
    text = text.strip()

    # Find JSON boundaries if response has extra text
    if not text.startswith("{"):
        # Try to find first {
        start_idx = text.find("{")
        if start_idx != -1:
            text = text[start_idx:]

    if not text.endswith("}"):
        # Try to find last }
        end_idx = text.rfind("}")
        if end_idx != -1:
            text = text[:end_idx + 1]

    return text


def get_llm() -> ChatBedrock:
    """
    Get LLM with no token limit (uses model's maximum context).
    Claude Haiku 4.5 supports up to 200K tokens output.
    """
    return ChatBedrock(
        model_id="us.anthropic.claude-haiku-4-5-20251001-v1:0",
        region_name="us-east-1",
        client=_get_bedrock_client(),
        model_kwargs={"temperature": 0.0, "max_tokens": 8096},
    )
