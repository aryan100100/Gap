import os

from pydantic import BaseModel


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
        start = 1
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip() == "```":
                end = i
                break
        text = "\n".join(lines[start:end])

    text = text.strip()

    # Find JSON boundaries if response has extra text
    if not text.startswith("{"):
        start_idx = text.find("{")
        if start_idx != -1:
            text = text[start_idx:]

    if not text.endswith("}"):
        end_idx = text.rfind("}")
        if end_idx != -1:
            text = text[:end_idx + 1]

    return text


def get_llm():
    """
    Get LLM using Google Gemini via free-tier API key.
    Set GEMINI_API_KEY environment variable before running.
    Free tier model: gemini-2.0-flash (fast, generous free quota).
    """
    from langchain_google_genai import ChatGoogleGenerativeAI

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY environment variable is not set.\n"
            "Get a free key at: https://aistudio.google.com/app/apikey\n"
            "Then set it: export GEMINI_API_KEY=your_key_here"
        )

    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
        temperature=0,
        max_output_tokens=16384,
        response_mime_type="application/json",
    )
