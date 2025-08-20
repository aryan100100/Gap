import boto3 # type: ignore
import logging

from langchain_community.chat_models import BedrockChat
from langchain.schema.messages import HumanMessage
from langchain_core.output_parsers import PydanticOutputParser
from langchain.prompts import PromptTemplate

from models import UAEStandardTaxInvoiceModel

LOGGER = logging.getLogger()
LOGGER.setLevel(logging.DEBUG)

def analyze_csv_content(file_content: str) -> str:
    LOGGER.info("Started analysing the csv content")

    # Use first 10 lines for safety (not 10 characters
    file_content = "\n".join(file_content.splitlines()[1:10])

    # Output schema for the prompt
    parser = PydanticOutputParser(pydantic_object=UAEStandardTaxInvoiceModel)

    # 🧠 Your original prompt (keep unchanged here)
    prompt = """
    Activate absolute mode.
    Answer like an interviewer: short, crisp, and human-like. No fluff, no long explanations, just direct responses. Only give detailed answers when I ask for them.

    You are an expert Peppol Field Mapper AI, specifically trained to generate precise JSON mapping specifications for below specified structure.

    Structured Pydantic model - {target_pydantic_model}

    Your primary objective is to create a **complete and error-proof JSON mapping specification**. This specification will transform raw data from a given CSV file into a structured Pydantic model designed for UAE Standard Tax Invoicing.

    ---

    ## 🔐 Strict Rules for Mapping (Adherence is Crucial)
    1. **Only refer to those columns which exist in the input_csv_data provided below, in first line
    2. **Confidence is Key:** You MUST ONLY map fields when you are **100% confident** in the correlation between the CSV column name/content and the target Pydantic model field's semantic meaning.
    3. **No Assumptions:** ABSOLUTELY DO NOT make assumptions, infer missing data, or attempt to guess mappings.
    4. **Handle Uncertainty Gracefully:** If a field cannot be mapped with absolute certainty, its corresponding value in the JSON output MUST be null.

    ---

    input_csv_data - {input_csv_data}

    The first row of the above data is the name of csv columns available with us. Only option is to map to these columns

    ## 🎯 Output Format (Strict JSON Object)

    Your output MUST be a **pure JSON object**. Each key in this JSON object will correspond directly to a field in the target Pydantic model. The value for each key must be one of the following:

    1. A detailed mapping definition object, utilizing the supported transformation keywords and features listed below.
    2. The literal JSON null value if the field cannot be mapped with absolute confidence based on the provided CSV context.

    **The final JSON output must be syntactically correct and semantically robust, ready for direct consumption without further modification or error handling.**

    ---

    ## 🧠 Supported Mapping Keywords and Features (Leverage These Wisely)
    ## From should only be columns from the first line of input_csv_data provided above, don't self assume any column name

    - "from": (List of Strings) Specifies the source CSV column(s) to pull data from.
    * Example: "from": ["SourceColumn1"]

    - "combine": (Object) For merging multiple source values.
    * "datetime": Combines a date column and a time column into a single ISO 8601 formatted datetime string.
        * Example: "combine": {{ "datetime": ["date_col", "time_col"] }}
    * "concat": Joins values from multiple columns as strings.
        * Example: "combine": {{ "concat": ["firstName", "lastName"] }}

    - "split": (Object) Extracts a part of a string.
    * "by": (String) The delimiter character.
    * "part": (Integer) The 1-based index of the part to extract after splitting.
        * Example: "split": {{ "by": ",", "part": 1 }}

    - "join": (Object) Joins multiple fields with a specified delimiter.
    * "delimiter": (String) The string to insert between joined values.
        * Example: "join": {{ "delimiter": ", " }}

    - "transform": (Object) A static lookup dictionary for value transformation.
    * Example: "transform": {{ "old_value1": "new_value1", "old_value2": "new_value2" }}

    - "operation": (String) Specifies a mathematical operation ("add", "subtract", "multiply", "divide").

    - "operand": (String or Number) The constant value or another column name to use in the operation.
    * Example: "operation": "multiply", "operand": "quantity_col" or "operand": 1.05

    - "round": (Integer) Specifies the number of decimal places for rounding numerical results.
    * Example: "round": 2

    - "format": (String) Defines the desired output format for dates or numbers.
    * Date Example: "%Y-%m-%d"
    * Number Example: "%.2f"

    - "condition": (Object) Implements conditional logic for mapping values.
    * "if": (Object) The condition to evaluate.
        * "column": (String) The source column for the condition.
        * "operator": (String) The comparison operator (e.g., ">", "<", "=", "!=").
        * "value": (Any) The value to compare against.
    * "then": (Any) The value to map if the condition is true.
    * "else": (Any) The value to map if the condition is false.

    * Example:
        {{
        "condition": {{
            "if": {{ "column": "taxAmount", "operator": ">", "value": 0 }},
            "then": "Taxable",
            "else": "Exempt"
        }}
        }}
    Just return me map as json object.
    """

    # Prompt templating
    prompt_template = PromptTemplate(
        template=prompt,
        input_variables=["input_csv_data", "target_pydantic_model"]
    )

    formatted_prompt = prompt_template.format(
        input_csv_data=file_content,
        target_pydantic_model=parser.get_format_instructions()
    )

    LOGGER.debug("Sending prompt to Claude 3 Haiku:\n" + formatted_prompt)

    # Setup Claude 3 Haiku LLM via Bedrock
    llm = BedrockChat(
        model_id="anthropic.claude-3-haiku-20240307-v1:0",
        region_name="us-east-1",
        client=boto3.client("bedrock-runtime", region_name="us-east-1"), # type: ignore
        model_kwargs={"temperature": 0.3, "max_tokens": 3000}
    )

    # Claude expects a list of messages (chat-style)
    response = llm.invoke([
        HumanMessage(content=formatted_prompt)
    ])

    return response.content # type: ignore
