import boto3
from langchain_community.chat_models import BedrockChat

from models import UAEStandardTaxInvoiceModel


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


def get_llm(max_tokens: int = 4096) -> BedrockChat:
    return BedrockChat(
        model_id="anthropic.claude-3-haiku-20240307-v1:0",
        region_name="us-east-1",
        client=boto3.client("bedrock-runtime", region_name="us-east-1"),
        model_kwargs={"temperature": 0.0, "max_tokens": max_tokens},
    )
