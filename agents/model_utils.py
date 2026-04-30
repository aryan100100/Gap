import boto3
from langchain_aws import ChatBedrock

from models import UAEStandardTaxInvoiceModel

_bedrock_client = None


def _get_bedrock_client():
    global _bedrock_client
    if _bedrock_client is None:
        _bedrock_client = boto3.client("bedrock-runtime", region_name="us-east-1")
    return _bedrock_client


def get_field_descriptions() -> dict[str, str]:
    return {
        name: (info.description or name)
        for name, info in UAEStandardTaxInvoiceModel.model_fields.items()
    }


def sanitize_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
        text = "\n".join(lines[1:end])
    return text.strip()


def get_llm(max_tokens: int = 4096) -> ChatBedrock:
    return ChatBedrock(
        model_id="us.anthropic.claude-haiku-4-5-20251001-v1:0",
        region_name="us-east-1",
        client=_get_bedrock_client(),
        model_kwargs={"temperature": 0.0, "max_tokens": max_tokens},
    )
