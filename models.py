"""
UAE PINT AE eInvoicing — per-use-case Pydantic models.

Each of the 16 UAE PINT use cases has its own model containing exactly the
mandatory fields for that use case. Field definitions are declared once and
composed into models via create_model(), so descriptions stay in sync.

Sources:
  - UAE Electronic Invoice Mandatory Fields V1.0, 23 Feb 2026 (MoF PDF)
  - UAE PINT AE Field Reference & Validation Rules (PINT-AE Confluence spec)
"""

from pydantic import BaseModel, Field, create_model

# ---------------------------------------------------------------------------
# 1. All field definitions — (type, FieldInfo) tuples for create_model()
# ---------------------------------------------------------------------------

_F: dict[str, tuple] = {
    # ── Invoice Details ──────────────────────────────────────────────────────
    "invoice_number": (str, Field(..., description=(
        "A unique identification of the Invoice. "
        "Examples: 'INV-001', '2025-00123', 'S-2026-001'. "
        "Must not be an internal database ID, UUID, or document reference code. "
        "MoF field #1."
    ))),
    "invoice_issue_date": (str, Field(..., description=(
        "The date when the Invoice was issued. "
        "Expected format ISO 8601 YYYY-MM-DD, but also accept M/D/YYYY or D-M-YYYY variants. "
        "Do not use posting date, payment date, delivery date, or due date. "
        "MoF field #2."
    ))),
    "invoice_type_code": (str, Field(..., description=(
        "A code specifying the functional type of the Invoice. "
        "Tax Invoice: '380'. Commercial Invoice (out of scope of VAT): '480'. "
        "Credit Note: '381'. Self-Billing Invoice: '389'. "
        "MoF field #3."
    ))),
    "invoice_currency_code": (str, Field(..., description=(
        "The currency in which all Invoice amounts are given, except the total tax amount in accounting currency. "
        "Must be an ISO 4217 3-letter currency code. Examples: 'AED', 'aed', 'USD', 'EUR'. "
        "Scan ALL columns whose sample values are 3-letter currency codes, regardless of column name. "
        "MoF field #4."
    ))),
    "invoice_transaction_type_code": (str, Field(..., description=(
        "A sequence of 8 binary flags (XXXXXXXX) identifying special invoice transaction types. "
        "Each position is '1' (applicable) or '0' (not applicable): "
        "Pos 1: Free Trade Zone | Pos 2: Deemed Supply | Pos 3: Margin Scheme | "
        "Pos 4: Summary Invoice | Pos 5: Continuous Supply | Pos 6: Disclosed Agent Billing | "
        "Pos 7: Supply through e-commerce | Pos 8: Exports. "
        "Example: '00000000' (standard), '00000001' (export). "
        "MoF field #5."
    ))),
    "payment_due_date": (str, Field(..., description=(
        "The date when the payment is due. "
        "Expected format ISO 8601 YYYY-MM-DD, but also accept M/D/YYYY or D-M-YYYY variants. "
        "Look for columns named 'due date', 'payment due', 'due by', 'pay by'. "
        "MoF field #6."
    ))),
    "business_process_type": (str, Field(..., description=(
        "Identifies the business process context. "
        "Standard billing: 'urn:peppol:bis:billing'. "
        "Self-billing: 'urn:peppol:bis:selfbilling'. "
        "MoF field #7."
    ))),
    "specification_identifier": (str, Field(..., description=(
        "Identification of the specification containing the full rule set. "
        "Standard billing: 'urn:peppol:pint:billing-1@ae-1'. "
        "Self-billing: 'urn:peppol:pint:selfbilling-1@ae-1'. "
        "MoF field #8."
    ))),
    "payment_means_type_code": (str, Field(..., description=(
        "An identifier indicating how a payment is expected to be or has been settled. "
        "Based on UNCL 4461 code list. Valid codes: '30' (credit transfer), '42' (payment to bank account), "
        "'48' (bank card), '54' (credit card), '55' (debit card), '97' (not defined), 'ZZZ' (mutually defined). "
        "Do NOT map to plain-text descriptions like 'Wire Transfer', 'Credit Card', or 'Due on Receipt'. "
        "MoF field #9."
    ))),
    # ── Seller Details ───────────────────────────────────────────────────────
    "seller_name": (str, Field(..., description=(
        "The full formal name by which the Seller is registered in the national registry of legal entities "
        "or as a taxable person or otherwise trades as a person or persons. "
        "MoF field #10."
    ))),
    "seller_electronic_address": (str, Field(..., description=(
        "The Seller's electronic address — the Tax Identification Number (TIN) as a Peppol Participant ID. "
        "Format: scheme:identifier, e.g. '0235:1234567890', '9915:ae.taxreg.100123456700003'. "
        "Map if sample values look like Peppol IDs (colon-separated scheme:value). "
        "Do NOT map plain email addresses (user@domain.com format). "
        "MoF field #11."
    ))),
    "seller_electronic_identifier": (str, Field(..., description=(
        "The identification scheme of the Seller's electronic address. "
        "For UAE businesses this is the fixed value '0235'. "
        "MoF field #12."
    ))),
    "seller_legal_registration_identifier": (str, Field(..., description=(
        "An identifier issued by an official registrar that identifies the Seller as a legal entity. "
        "Examples: trade license number, Emirates ID number, passport number, cabinet decision number. "
        "MoF field #13."
    ))),
    "seller_legal_registration_identifier_type": (str, Field(..., description=(
        "The nature of the Seller's commercial registration number. "
        "Valid values: 'TL' (Commercial/Trade license), 'EID' (Emirates ID), "
        "'PAS' (Passport), 'CD' (Cabinet Decision). "
        "MoF field #14."
    ))),
    "seller_tax_identifier": (str, Field(..., description=(
        "The Seller's tax identifier. For UAE sellers registered for tax, this is the "
        "Tax Registration Number (TRN) — 15 digits, e.g. '100123456700003'. "
        "For sellers without a TRN, provide the Tax Identification Number (TIN) — 10 digits. "
        "MoF field #15."
    ))),
    "seller_tax_scheme_code": (str, Field(..., description=(
        "The scheme of the Seller's tax identifier. "
        "Use 'VAT' when TRN is provided, '!VAT' when only TIN is provided, "
        "'IVAT' for commercial invoices out of scope (invoice type 480). "
        "Default value: 'VAT'. MoF field #16."
    ))),
    "seller_address_line_1": (str, Field(..., description=(
        "The main address line of the Seller's address. "
        "Typically street name, building number, or P.O. Box. "
        "MoF field #17."
    ))),
    "seller_city": (str, Field(..., description=(
        "The common name of the city, town or village where the Seller address is located. "
        "Examples: 'Dubai', 'Abu Dhabi', 'Sharjah'. "
        "MoF field #18."
    ))),
    "seller_country_subdivision": (str, Field(..., description=(
        "The subdivision of the Seller's country — region, county, state, or province. "
        "For UAE: emirate name or code (Dubai/dxb, Abu Dhabi/auh, Sharjah/shj, "
        "Ajman/ajm, Fujairah/fuj, Ras Al Khaimah/rak, Umm Al Quwain/uaq). "
        "MoF field #19."
    ))),
    "seller_country_code": (str, Field(..., description=(
        "A code identifying the Seller's country. For UAE: 'AE'. "
        "Must be ISO 3166-1 Alpha-2 code. Examples: 'AE', 'IN', 'US'. "
        "MoF field #20."
    ))),
    # ── Buyer Details ────────────────────────────────────────────────────────
    "buyer_name": (str, Field(..., description=(
        "The full name of the Buyer. "
        "Examples: 'ABC Trading LLC', 'Ministry of Finance'. "
        "MoF field #21."
    ))),
    "buyer_electronic_address": (str, Field(..., description=(
        "The Buyer's electronic address to which the invoice is delivered. "
        "Must be a valid Peppol Participant ID. Format: scheme:identifier, "
        "e.g. '0235:9876543210', '9915:ae.taxreg.987654321'. "
        "Map if sample values look like Peppol IDs. Do NOT map plain email addresses. "
        "MoF field #22."
    ))),
    "buyer_electronic_identifier": (str, Field(..., description=(
        "An identifier of the Buyer — the electronic address scheme. "
        "For UAE buyers, fixed value '0235'. "
        "MoF field #23."
    ))),
    "buyer_tax_identifier": (str, Field(..., description=(
        "The Buyer's tax identifier. For UAE buyers registered for tax, this is the "
        "Tax Registration Number (TRN) — 15 digits, e.g. '100987654300003'. "
        "For buyers without a TRN, provide the Tax Identification Number (TIN). "
        "MoF field #24."
    ))),
    "buyer_tax_scheme_code": (str, Field(..., description=(
        "The scheme of the Buyer's tax identifier. "
        "Use 'VAT' when TRN is provided, '!VAT' when only TIN is provided. "
        "Default value: 'VAT'. MoF field #25."
    ))),
    "buyer_legal_registration_identifier": (str, Field(..., description=(
        "An identifier issued by an official registrar that identifies the Buyer as a legal entity. "
        "Used for commercial invoices (UC14, invoice type 480). "
        "Examples: trade license number, Emirates ID, passport number. "
        "Replaces buyer_tax_identifier for out-of-scope commercial invoices. "
        "MoF Section 4.2, field #24."
    ))),
    "buyer_legal_registration_identifier_type": (str, Field(..., description=(
        "The nature of the Buyer's commercial registration number. "
        "Used for commercial invoices (UC14, invoice type 480). "
        "Valid values: 'TL' (Commercial/Trade license), 'EID' (Emirates ID), "
        "'PAS' (Passport), 'CD' (Cabinet Decision). "
        "MoF Section 4.2, field #25."
    ))),
    "buyer_address_line_1": (str, Field(..., description=(
        "The main address line of the Buyer's address. "
        "Prefer columns containing 'billing' over 'delivery', 'ship', 'dispatch', or 'consign'. "
        "If only delivery/shipping columns exist, output null. "
        "MoF field #26."
    ))),
    "buyer_city": (str, Field(..., description=(
        "The common name of the city, town or village where the Buyer's address is located. "
        "Examples: 'Dubai', 'Abu Dhabi', 'Sharjah'. "
        "MoF field #27."
    ))),
    "buyer_country_subdivision": (str, Field(..., description=(
        "The subdivision of the Buyer's country — region, county, state, or province. "
        "For UAE buyers: emirate name or ISO 3166-2 code. "
        "MoF field #28."
    ))),
    "buyer_country_code": (str, Field(..., description=(
        "A code identifying the Buyer's country. "
        "Must be ISO 3166-1 Alpha-2 code. Examples: 'AE', 'IN', 'US'. "
        "MoF field #29."
    ))),
    # ── Document Totals ──────────────────────────────────────────────────────
    "sum_of_invoice_line_net_amount": (float, Field(..., description=(
        "Sum of all Invoice line net amounts in the Invoice. "
        "This is the subtotal before tax (invoice net total). "
        "MoF field #30."
    ))),
    "invoice_total_amount_without_tax": (float, Field(..., description=(
        "The total amount of the Invoice without tax. MoF field #31."
    ))),
    "invoice_total_tax_amount": (float, Field(..., description=(
        "The total tax amount for the Invoice. MoF field #32."
    ))),
    "invoice_total_amount_with_tax": (float, Field(..., description=(
        "The total amount of the Invoice with tax (gross total). MoF field #33."
    ))),
    "amount_due_for_payment": (float, Field(..., description=(
        "The outstanding amount that is requested to be paid. MoF field #34."
    ))),
    # ── Tax Breakdown ────────────────────────────────────────────────────────
    "tax_category_taxable_amount": (float, Field(..., description=(
        "Sum of all taxable amounts subject to a specific tax category code and tax category rate "
        "(if the tax category rate is applicable). MoF field #35."
    ))),
    "tax_category_tax_amount": (float, Field(..., description=(
        "The total tax amount for a given tax category. MoF field #36."
    ))),
    "tax_category_code": (str, Field(..., description=(
        "Coded identification of a tax category. "
        "Valid values: 'S' (Standard rate), 'Z' (Zero rated), 'E' (Exempt), "
        "'O' (Outside scope), 'AE' (Reverse charge). "
        "Must be a single-letter code. Do not map to TRN numbers, VAT numbers, or description strings. "
        "MoF field #37."
    ))),
    "tax_category_rate": (float, Field(..., description=(
        "The tax rate as a percentage that applies for the relevant tax category. "
        "Example: 5.0 for 5% VAT, 0.0 for zero-rated. MoF field #38."
    ))),
    # ── Invoice Line ─────────────────────────────────────────────────────────
    "invoice_line_identifier": (str, Field(..., description=(
        "A unique identifier for the individual line within the Invoice. "
        "Can be numeric or text. Examples: '1', '001', 'LINE-A'. MoF field #39."
    ))),
    "invoiced_quantity": (float, Field(..., description=(
        "The quantity of items (goods or services) charged in the Invoice line. "
        "Must be a positive number. MoF field #40."
    ))),
    "invoiced_quantity_unit_of_measure_code": (str, Field(..., description=(
        "The unit of measure that applies to the invoiced quantity. "
        "Common codes per UN/ECE Rec 20: 'EA' or 'C62' (each/unit), 'KGM' or 'KG' (kilogram), "
        "'MTR' (metre), 'LTR' (litre), 'HUR' (hour), 'DAY' (day). "
        "Must be a standard code, not a full word like 'kilograms'. MoF field #41."
    ))),
    "invoice_line_net_amount": (float, Field(..., description=(
        "The total amount of the Invoice line before tax. MoF field #42."
    ))),
    "item_net_price": (float, Field(..., description=(
        "The price of an item, exclusive of tax, after subtracting item price discount. MoF field #43."
    ))),
    "item_gross_price": (float, Field(..., description=(
        "The unit price, exclusive of tax, before subtracting item price discount. Must not be negative. "
        "MoF field #44."
    ))),
    "item_price_base_quantity": (float, Field(..., description=(
        "The number of item units to which the price applies. Must be a positive number above zero. "
        "Example: If price is per pack of 10, base quantity is 10. MoF field #45."
    ))),
    "invoiced_item_tax_category_code": (str, Field(..., description=(
        "The tax category code for the invoiced item. "
        "Valid values: 'S' (Standard rate), 'Z' (Zero rated), 'E' (Exempt), "
        "'O' (Outside scope), 'AE' (Reverse charge). "
        "Must be a single-letter code. Do not map to TRN numbers or description strings. "
        "MoF field #46."
    ))),
    "invoiced_item_tax_rate": (float, Field(..., description=(
        "The tax rate as a percentage that applies to the invoiced item. "
        "Example: 5.0 for 5% VAT. MoF field #47."
    ))),
    "vat_line_amount_in_aed": (float, Field(..., description=(
        "The VAT amount for each line item expressed in AED (UAE Dirham). "
        "UAE-specific mandatory field (BTAE-08). MoF field #48."
    ))),
    "invoice_line_amount_in_aed": (float, Field(..., description=(
        "The total amount payable for each line item expressed in AED (UAE Dirham). "
        "UAE-specific mandatory field (BTAE-10). MoF field #49."
    ))),
    "item_name": (str, Field(..., description=(
        "A name for the item. Must be a human-readable string, not a product code, SKU, or date. "
        "Examples: 'Premium Widget', 'Industrial Motor', 'Consulting Services'. MoF field #50."
    ))),
    "item_description": (str, Field(..., description=(
        "A description for the item. Extended detail beyond item name. "
        "Examples: 'High-quality widget for industrial use', 'Grade A copper wire 2.5mm'. "
        "MoF field #51."
    ))),
    # ── UC-specific fields (not in the base 51) ──────────────────────────────
    "invoicing_period_start_date": (str, Field(..., description=(
        "The start date of the invoicing/billing period. "
        "Required for Summary Invoice (UC6) and Continuous Supplies (UC7). "
        "Expected format: ISO 8601 YYYY-MM-DD. IBT-073."
    ))),
    "invoicing_period_end_date": (str, Field(..., description=(
        "The end date of the invoicing/billing period. Must be >= start date. "
        "Required for Summary Invoice (UC6) and Continuous Supplies (UC7). "
        "Expected format: ISO 8601 YYYY-MM-DD. IBT-074."
    ))),
    "principal_identifier": (str, Field(..., description=(
        "Tax Registration Number (TRN) of the Principal in a disclosed agent billing arrangement. "
        "Required when BTAE-02 position 6 = 1 (Disclosed Agent Billing). "
        "Must be a 15-digit UAE TRN and must differ from the seller's own TRN. BTAE-14."
    ))),
    "credit_note_reason_code": (str, Field(..., description=(
        "The reason code for issuing the credit note. Mandatory for all credit notes. "
        "Valid codes: 'DL8.61.1.A' (Supply cancelled), 'DL8.61.1.B' (Tax treatment changed), "
        "'DL8.61.1.C' (Consideration altered), 'DL8.61.1.D' (Goods/services returned), "
        "'DL8.61.1.E' (Tax charged in error), 'VD' (Volume discount). BTAE-03."
    ))),
    "preceding_invoice_reference": (str, Field(..., description=(
        "The invoice number of the original invoice being corrected or credited. "
        "Mandatory for credit notes (except when reason code is 'VD'). "
        "Must match the invoice_number of the preceding invoice. IBT-025."
    ))),
}

# ---------------------------------------------------------------------------
# 2. Field group lists
# ---------------------------------------------------------------------------

_BASE = [
    "invoice_number", "invoice_issue_date", "invoice_type_code", "invoice_currency_code",
    "invoice_transaction_type_code", "business_process_type", "specification_identifier",
    "seller_name", "seller_electronic_address", "seller_electronic_identifier",
    "seller_legal_registration_identifier", "seller_legal_registration_identifier_type",
    "seller_tax_identifier", "seller_tax_scheme_code",
    "seller_address_line_1", "seller_city", "seller_country_subdivision", "seller_country_code",
    "buyer_name", "buyer_electronic_address", "buyer_electronic_identifier",
    "buyer_address_line_1", "buyer_city", "buyer_country_subdivision", "buyer_country_code",
    "sum_of_invoice_line_net_amount", "invoice_total_amount_without_tax",
    "invoice_total_tax_amount", "invoice_total_amount_with_tax", "amount_due_for_payment",
    "tax_category_taxable_amount", "tax_category_tax_amount", "tax_category_code", "tax_category_rate",
    "invoice_line_identifier", "invoiced_quantity", "invoiced_quantity_unit_of_measure_code",
    "invoice_line_net_amount", "item_net_price", "item_gross_price", "item_price_base_quantity",
    "invoiced_item_tax_category_code", "item_name", "item_description",
]  # 44 universal fields

_PAYMENT   = ["payment_due_date", "payment_means_type_code"]
_BUYER_TAX = ["buyer_tax_identifier", "buyer_tax_scheme_code"]
_BUYER_LGL = ["buyer_legal_registration_identifier", "buyer_legal_registration_identifier_type"]
_LINE_TAX  = ["invoiced_item_tax_rate"]
_AED       = ["vat_line_amount_in_aed", "invoice_line_amount_in_aed"]
_PERIOD    = ["invoicing_period_start_date", "invoicing_period_end_date"]
_PRINCIPAL = ["principal_identifier"]
_CREDIT    = ["credit_note_reason_code", "preceding_invoice_reference"]

# ---------------------------------------------------------------------------
# 3. Model factory
# ---------------------------------------------------------------------------

def _make(name: str, groups: list[list[str]]) -> type[BaseModel]:
    field_names: list[str] = []
    for g in groups:
        field_names.extend(g)
    return create_model(name, **{k: _F[k] for k in field_names})

# ---------------------------------------------------------------------------
# 4. 16 Use Case models
# ---------------------------------------------------------------------------

# UC1 — Standard Tax Invoice (380 / 00000000 / S)  →  51 fields
UC1StandardTaxInvoice = _make("UC1StandardTaxInvoice",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC2 — Reverse Charge (380 / 00000000 / AE)  →  51 fields
# Same field set as UC1; buyer TRN is strictly required, tax amount must be 0.
UC2ReverseCharge = _make("UC2ReverseCharge",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC3 — Zero Rated Supplies (380 / 00000000 / Z)  →  51 fields
# Same field set as UC1; tax rate and tax amount must be 0.
UC3ZeroRated = _make("UC3ZeroRated",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC4 — Deemed Supply (380 / 01000000 / S)  →  49 fields
# payment_due_date and payment_means_type_code become optional — excluded.
UC4DeemedSupply = _make("UC4DeemedSupply",
    [_BASE, _BUYER_TAX, _LINE_TAX, _AED])

# UC5 — Disclosed Agent Billing (380 / 00000100 / S)  →  52 fields
# Adds principal_identifier (BTAE-14).
UC5DisclosedAgentBilling = _make("UC5DisclosedAgentBilling",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _PRINCIPAL])

# UC6 — Summary Tax Invoice (380 / 00010000 / S/Z/E)  →  53 fields
# Adds billing period start/end dates.
UC6SummaryInvoice = _make("UC6SummaryInvoice",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _PERIOD])

# UC7 — Continuous Supplies (380 / 00001000 / S/Z/E)  →  53 fields
# Adds billing period start/end dates.
UC7ContinuousSupply = _make("UC7ContinuousSupply",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _PERIOD])

# UC8 — Free Trade Zone (380 / 10000000 / Z/S)  →  51 fields
UC8FreeTradeZone = _make("UC8FreeTradeZone",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC9 — Supply Through E-commerce (380 / 00000010 / S/Z)  →  51 fields
UC9Ecommerce = _make("UC9Ecommerce",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC10 — Exports (380 / 00000001 / Z)  →  49 fields
# buyer_tax_identifier and buyer_tax_scheme_code not required for exports.
UC10Exports = _make("UC10Exports",
    [_BASE, _PAYMENT, _LINE_TAX, _AED])

# UC11 — Margin Scheme (380 / 00100000 / S)  →  51 fields
UC11MarginScheme = _make("UC11MarginScheme",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC12 — Standard Tax Credit Note (381 / 00000000)  →  53 fields
# Adds credit_note_reason_code (BTAE-03) and preceding_invoice_reference (IBT-025).
UC12CreditNote = _make("UC12CreditNote",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _CREDIT])

# UC13 — Disclosed Agent Billing Credit Note (381 / 00000100)  →  54 fields
UC13AgentCreditNote = _make("UC13AgentCreditNote",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _PRINCIPAL, _CREDIT])

# UC14 — Commercial Invoice / Out of Scope (480)  →  49 fields
# MoF Section 4.2: buyer uses legal registration (not tax ID); no AED line amounts.
UC14CommercialInvoice = _make("UC14CommercialInvoice",
    [_BASE, _PAYMENT, _BUYER_LGL, _LINE_TAX])

# UC15 — Self-billing Invoice (389 / 00000000)  →  51 fields
# Same fields as UC1; business_process_type and specification_identifier use selfbilling URNs.
UC15SelfBilling = _make("UC15SelfBilling",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED])

# UC16 — Self-billing Tax Credit Note (381 / 00000000)  →  53 fields
UC16SelfBillingCreditNote = _make("UC16SelfBillingCreditNote",
    [_BASE, _PAYMENT, _BUYER_TAX, _LINE_TAX, _AED, _CREDIT])

# ---------------------------------------------------------------------------
# 5. Registry and lookup
# ---------------------------------------------------------------------------

USE_CASE_REGISTRY: dict[str, type[BaseModel]] = {
    "UC1":  UC1StandardTaxInvoice,
    "UC2":  UC2ReverseCharge,
    "UC3":  UC3ZeroRated,
    "UC4":  UC4DeemedSupply,
    "UC5":  UC5DisclosedAgentBilling,
    "UC6":  UC6SummaryInvoice,
    "UC7":  UC7ContinuousSupply,
    "UC8":  UC8FreeTradeZone,
    "UC9":  UC9Ecommerce,
    "UC10": UC10Exports,
    "UC11": UC11MarginScheme,
    "UC12": UC12CreditNote,
    "UC13": UC13AgentCreditNote,
    "UC14": UC14CommercialInvoice,
    "UC15": UC15SelfBilling,
    "UC16": UC16SelfBillingCreditNote,
}

USE_CASE_NAMES: dict[str, str] = {
    "UC1":  "UAE Standard Tax Invoice",
    "UC2":  "Reverse Charge",
    "UC3":  "Zero Rated Supplies",
    "UC4":  "Deemed Supply",
    "UC5":  "Disclosed Agent Billing",
    "UC6":  "Summary Tax Invoice",
    "UC7":  "Continuous Supplies",
    "UC8":  "Supply Involving Free Trade Zone",
    "UC9":  "Supply Through E-commerce",
    "UC10": "Exports",
    "UC11": "Margin Scheme",
    "UC12": "Standard Tax Credit Note",
    "UC13": "Disclosed Agent Billing Credit Note",
    "UC14": "Commercial Invoice (Out of Scope of VAT)",
    "UC15": "Self-billing Invoice",
    "UC16": "Self-billing Tax Credit Note",
}


def get_model_for_use_case(use_case: str) -> type[BaseModel]:
    """Return the Pydantic model for the given use case ID (e.g. 'UC1').
    Defaults to UC1 (Standard Tax Invoice) if the ID is unrecognised or omitted."""
    return USE_CASE_REGISTRY.get((use_case or "UC1").upper(), UC1StandardTaxInvoice)


# Backward-compat alias — existing imports of UAEStandardTaxInvoiceModel still work.
UAEStandardTaxInvoiceModel = UC1StandardTaxInvoice


# ── Scoring constants ─────────────────────────────────────────────────────────

GREEN_CONFIDENCE_THRESHOLD = 0.75

FIELD_CATEGORIES: dict[str, list[str]] = {
    "invoice_details": [
        "invoice_number", "invoice_issue_date", "invoice_type_code",
        "invoice_currency_code", "invoice_transaction_type_code",
        "payment_due_date", "business_process_type", "specification_identifier",
        "payment_means_type_code",
        # UC6/UC7 — Summary / Continuous supplies
        "invoicing_period_start_date", "invoicing_period_end_date",
        # UC12/UC13/UC16 — Credit notes
        "credit_note_reason_code", "preceding_invoice_reference",
    ],
    "seller_details": [
        "seller_name", "seller_electronic_address", "seller_electronic_identifier",
        "seller_legal_registration_identifier", "seller_legal_registration_identifier_type",
        "seller_tax_identifier", "seller_tax_scheme_code", "seller_address_line_1",
        "seller_city", "seller_country_subdivision", "seller_country_code",
        # UC5/UC13 — Disclosed Agent Billing
        "principal_identifier",
    ],
    "buyer_details": [
        "buyer_name", "buyer_electronic_address", "buyer_electronic_identifier",
        "buyer_tax_identifier", "buyer_tax_scheme_code",
        "buyer_legal_registration_identifier", "buyer_legal_registration_identifier_type",
        "buyer_address_line_1", "buyer_city", "buyer_country_subdivision", "buyer_country_code",
    ],
    "document_totals": [
        "sum_of_invoice_line_net_amount", "invoice_total_amount_without_tax",
        "invoice_total_tax_amount", "invoice_total_amount_with_tax", "amount_due_for_payment",
    ],
    "tax_breakdown": [
        "tax_category_taxable_amount", "tax_category_tax_amount",
        "tax_category_code", "tax_category_rate",
    ],
    "invoice_line": [
        "invoice_line_identifier", "invoiced_quantity",
        "invoiced_quantity_unit_of_measure_code", "invoice_line_net_amount",
        "item_net_price", "item_gross_price", "item_price_base_quantity",
        "invoiced_item_tax_category_code", "invoiced_item_tax_rate",
        "vat_line_amount_in_aed", "invoice_line_amount_in_aed",
        "item_name", "item_description",
    ],
}
