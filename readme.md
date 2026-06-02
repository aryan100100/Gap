# Gap Analyzer

AI-powered microservice that maps CSV columns to UAE PINT eInvoicing fields and produces a readiness score.

---

## Architecture

**v2 multi-agent pipeline (4 stages):**
1. **CSVParserAgent** (deterministic) — extract headers + sample values
2. **FieldMapperAgent** (LLM + CoT) — propose column → field mappings
3. **CriticAgent** (LLM + anti-false-positive bias) — validate every mapping
4. **ScorerAgent** (deterministic) — count approved mappings → readiness score

---

## Setup

```bash
# Create and activate virtual environment
python3.11 -m venv venv
source venv/bin/activate          # Linux/Mac
venv\Scripts\activate             # Windows

# Install dependencies
pip install -r requirements.txt

# Install AWS CLI (if not already installed)
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
unzip /tmp/awscliv2.zip -d /tmp && sudo /tmp/aws/install
```

---

## AWS Authentication (SSO)

```bash
# One-time SSO setup
aws configure sso
# SSO start URL: https://taxcomplianceagent.awsapps.com/start
# SSO region:    ap-south-1
# Default region: ap-south-1
# Profile name:  tca-dev

# Daily login (tokens expire every ~8 hours)
aws sso login --profile tca-dev

# Set profile for current terminal session
export AWS_PROFILE=tca-dev
```

---

## Running

### Local FastAPI server (recommended)

```bash
JWT_SECRET=local-dev-secret AWS_PROFILE=tca-dev uvicorn server:app --reload --port 8000
```


| Variable | Default | Description |
|---|---|---|
| `AWS_PROFILE` | — | AWS SSO profile name |
| `AWS_DEFAULT_REGION` | `ap-south-1` | AWS region for ECS, DynamoDB, Secrets Manager |
| `ALLOWED_ORIGINS` | `*` | Comma-separated allowed CORS origins |
| `DYNAMODB_TABLE_NAME` | `gap-analyzer-users` | DynamoDB table for user auth |
| `DYNAMODB_REGION` | `ap-south-1` | AWS region for DynamoDB |

> **Note:** Bedrock (Claude Haiku 4.5) is hardcoded to `us-east-1` in `agents/model_utils.py` since the model is only available in that region. All other AWS resources run in `ap-south-1`.

**Production example:**
```bash
ALLOWED_ORIGINS="https://app.taxcomplianceagent.com" uvicorn server:app --port 8000
```

### API Endpoints

**Dev (deployed):** `http://tca-ai-alb-dev-ap-south-1-<id>.ap-south-1.elb.amazonaws.com`
**Local:** `http://localhost:8000`

### Creating Users in DynamoDB

To seed a test user or register new users locally or in AWS environments, use the `create_user.py` script:

```bash
# Add a client user (default role)
AWS_PROFILE=tca-dev python create_user.py dev@local.test devpass

# Add an admin user
AWS_PROFILE=tca-dev python create_user.py admin@local.test adminpass --role admin
```

Available roles: `client` (default), `admin`.

| Method | Endpoint | Auth | Permission | Description |
|---|---|---|---|---|
| `GET` | `/health` | None | — | Health check — returns `{"status": "ok"}` |
| `POST` | `/token` | None | — | Exchange email+password for JWT token (valid 24h) |
| `POST` | `/analyze` | Bearer | `analysis:run` | Analyze CSV — synchronous JSON response |
| `POST` | `/analyze/stream` | Bearer | `analysis:run` | Analyze CSV — SSE streaming with progress |
| `POST` | `/analyze/upload/stream` | Bearer | `analysis:run` | Upload file directly (CSV/XLSX/XLS/ODS) — SSE stream |

**Get a token:**
```json
POST /token
{ "email": "dev@local.test", "password": "devpass" }

→ { "token": "eyJ...", "expires_in": "24h" }
```

All protected endpoints require:
```
Authorization: Bearer <token>
```

**`/analyze` and `/analyze/stream` request body:**
```json
{ "file_content": "<raw CSV string>" }
```

**`/analyze` response:**
```json
{
  "summary": {
    "invoice_number": { "from": ["Invoice Number"] },
    "buyer_name":     { "from": ["Customer Name"] },
    "seller_name":    null
  },
  "readiness_score": 74.19
}
```

**`/analyze/stream` SSE events:**
```
event: progress
data: {"stage": 1, "message": "Parsing CSV columns..."}

event: progress
data: {"stage": 2, "message": "Mapping fields (LLM)..."}

event: progress
data: {"stage": 3, "message": "Validating mappings (LLM critic)..."}

event: result
data: {"summary": {...}, "readiness_score": 74.19}
```

**Checking logs (deployed service):**
```bash
# Login first if SSO session expired
aws sso login --profile tca-dev

# Stream live container logs
aws logs tail /aws/ecs/gap-analyzer-dev-ap-south-1 --follow --profile tca-dev --region ap-south-1
```

### CLI testing

```bash
# Single CSV — v2 only (raw JSON)
AWS_PROFILE=tca-dev python runner.py v2 /path/to/file.csv

# Side-by-side v1 vs v2 comparison
AWS_PROFILE=tca-dev python compare.py --csv /path/to/file.csv

# Run all pre-configured test CSVs
AWS_PROFILE=tca-dev python compare.py
```

### Verbose debug output (see LLM chain of thought)

```bash
AWS_PROFILE=tca-dev python -c "
import logging
logging.basicConfig(level=logging.DEBUG, format='%(name)s — %(message)s')
from langchain_pipeline import analyze_csv_content
with open('path/to/file.csv') as f: content = f.read()
summary, score = analyze_csv_content(content)
print(f'Score: {score}%')
"
```

---

## Postman Testing

Pre-built request bodies for all test CSVs are in `data/postman_bodies.json`.

1. Open `data/postman_bodies.json`
2. Copy the `{ "file_content": "..." }` block for the CSV you want
3. Paste into Postman → Body → raw → JSON
4. `POST http://localhost:8000/analyze` or `/analyze/stream`

---

## Linting

```bash
pip install ruff
ruff check .          # check for issues
ruff check . --fix    # auto-fix
ruff format .         # format code
```

---

## Fields Marked as not required for now.   

### Required when invoice are outside UAE, as this can be dirived as well. 
IBT-006     Tax accounting currency
BTUAE-04    Currency exchange rate
IBT-006     Tax Accounting Currency 

### Seller information: 
IBT-030 – Seller Legal Registration Identifier
    An identifier issued by an official registrar that identifies the Seller as a legal entity or person.
IBT-030-1 – Scheme Identifier (for Seller Legal Registration Identifier)
    This field identifies the type of identifier used in IBT-030.
    It tells the system how to interpret the value in seller_legal_registration_identifier.
BTUAE-15 – Seller Legal Registration Identifier Type
    This field indicates the type of identifier used in IBT-030 (Seller Legal Registration Identifier) — for example, whether it’s a trade license, Emirates ID, etc.
BTUAE-12 – Authority Name
    This field identifies which authority issued the seller’s Commercial/Trade License (TL) — typically when the seller legal registration identifier type (BTUAE-15) is TL.
BTUAE-18 – Passport Issuing Country Code
    This field identifies the country that issued the seller’s passport, used as a legal registration identifier (IBT-030) when the seller is identified by passport.

IBT-031 – Seller Tax Identifier
    This field captures the Tax Registration Number (TRN) of the seller — i.e., the VAT number issued by the Federal Tax Authority (FTA) in the UAE.
    - Required for UAE.


## Setting to some default values: 
    invoice_type_code: Literal["380", "381", "386", "383"] = Field(
        default="380",
        alias="IBT-003",
        description=(
            "Invoice type code from UNTDID 1001: "
            "380 = Commercial invoice, "
            "381 = Credit note, "
            "386 = Corrective invoice, "
            "383 = Debit note"
        )
    )
    business_process: Literal["urn:peppol:bis:billing"] = Field(
        ..., alias="IBT-023",
        description="Identifies the process as Peppol BIS Billing. Fixed for all PINT documents."
    )
    specification_identifier: Literal["urn:peppol:pint:billing-1@ae-1"] = Field(
        ..., alias="IBT-024",
        description="UAE-specific PINT profile identifier for standard tax invoices."
    )
    seller_tax_scheme_identifier: str = Field(
        default="TRN", alias="IBT-031-1",
        description=(
            "Scheme identifier for the Seller's Tax Identifier (IBT-031). "
            "Must be 'TRN' for UAE VAT numbers as per UAE eInvoicing requirements."
        )
    )
    tax_scheme_code: str = Field(
        default="VAT",
        description=(
            "Tax scheme code associated with the tax identifier. "
            "Must be 'VAT' as mandated by UAE eInvoicing. "
            "Applies when a tax identifier is provided. Default is 'VAT'."
        ),
        alias="IBT-048-1"
    )

### Derived Field(Can be derived manually)
    Can be derived from multiple boolean flags (binary string construction)
    invoice_transaction_type_code: constr(regex=r"^[01]{8}$") = Field(
        default="00000000", alias="BTUAE-02",
        description=(
            "8-digit binary string for UAE-specific transaction type flags. "
            "Position 1 = Free Trade Zone, "
            "2 = Deemed Supply, "
            "3 = Margin Scheme, "
            "4 = Summary Invoice, "
            "5 = Continuous Supply, "
            "6 = Disclosed Agent Billing, "
            "7 = Supply through E-Commerce, "
            "8 = Exports. "
            "Each digit must be 0 (not applicable) or 1 (applicable). "
            "Example: '00000001' means Exports only."
        )
    )

    Can be extracted from the prefix of `seller_electronic_address` (e.g., "9915" from "9915:xxx")
    scheme_identifier: str = Field(
        ..., 
        description=(
            "Identification scheme for the seller's electronic address. "
            "Must be selected from the ISO/IEC 6523 ICD list. "
            "Examples: '9915' (UAE TRN-based), '0088' (GLN), '0002' (DUNS), '0190' (GS1). "
            "If the electronic address is '9915:ae.taxreg.100123456700003', then the scheme identifier is '9915'."
        ),
        alias="IBT-034-1"
    )

    Same logic as above for buyer
    buyer_electronic_address_scheme: str = Field(
        ..., 
        description=(
            "Scheme identifier for the buyer's electronic address (IBT-049). "
            "Must be selected from the CEF EAS (Electronic Address Scheme) code list. "
            "Examples: '9915' (UAE TRN), '0088' (GLN), '0002' (DUNS), '0190' (GS1). "
            "If the buyer's electronic address is '9915:ae.taxreg.100123456700003', then the scheme identifier must be '9915'."
        ),
        alias="IBT-049-1"
    )
    
    IBT-112 - IBT-113 + IBT-114
    amount_due_for_payment: float = Field(
        ..., 
        description=(
            "The outstanding amount requested to be paid. "
            "Must not have more than 2 decimal places. "
            "Calculated as: total amount with tax (ibt-112) minus paid amount (ibt-113) plus rounding amount (ibt-114)."
        ),
        alias="IBT-115"
    )
    
    (IBT-129 * IBT-146 / IBT-149) + charges - allowances
    invoice_line_net_amount: float = Field(
        ..., 
        description=(
            "Total net amount of the invoice line before tax. "
            "Must equal: (invoiced quantity × item net price ÷ item price base quantity) + "
            "sum of line charges − sum of line allowances."
        ),
        alias="IBT-131"
    )

    IBT-148 - IBT-147
    item_net_price: float = Field(
        ..., 
        description="The price of an item, exclusive of tax, after subtracting item price discount. Must not be negative. Must equal gross price (IBT-148) minus price discount (IBT-147).",
        alias="IBT-146"
    )

    IBT-116 * IBT-119 / 100
    tax_category_tax_amount: float = Field(
        ..., 
        description=(
            "The total tax amount for a given tax category. "
            "In tax breakdown (IBG-23), if tax category code (IBT-118) is 'Standard Rate', "
            "this must equal taxable amount (IBT-116) × tax rate (IBT-119) ÷ 100."
        ),
        alias="IBT-117"
    )

    Should match `invoice_currency_code`
    price_currency_code: str = Field(
        ..., 
        description="Currency code for the price. Must be equal to the invoice document currency (IBT-005). Example: 'aed'.",
        alias="SB-AUTO-106"
    )

    Should match `invoice_currency_code`
    net_price_currency_code: str = Field(
        ..., 
        description="Currency code for item net price. Must equal the invoice document currency (IBT-005). Example: 'aed'.",
        alias="SB-AUTO-102"
    )
# gap-analyser-agent
