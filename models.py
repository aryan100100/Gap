from pydantic import BaseModel, Field


class UAEStandardTaxInvoiceModel(BaseModel):
    """
    UAE PINT-AE mandatory fields for an electronic Tax Invoice.
    Source: UAE Electronic Invoice Mandatory Fields V1.0, 23 February 2026 (MoF).
    Total: 51 mandatory fields (Section 4.1 — Tax Invoice).
    """

    # ============================================================================
    # INVOICE DETAILS (MoF #1–9)
    # ============================================================================

    invoice_number: str = Field(
        ...,
        description=(
            "A unique identification of the Invoice. "
            "Examples: 'INV-001', '2025-00123', 'S-2026-001'. "
            "Must not be an internal database ID, UUID, or document reference code. "
            "MoF field #1."
        ),
    )

    invoice_issue_date: str = Field(
        ...,
        description=(
            "The date when the Invoice was issued. "
            "Expected format ISO 8601 YYYY-MM-DD, but also accept M/D/YYYY or D-M-YYYY variants. "
            "Do not use posting date, payment date, delivery date, or due date. "
            "MoF field #2 (Invoice date)."
        ),
    )

    invoice_type_code: str = Field(
        ...,
        description=(
            "A code specifying the functional type of the Invoice. "
            "Valid values: '380' (Tax Invoice), '480' (Out of scope of VAT). "
            "MoF field #3."
        ),
    )

    invoice_currency_code: str = Field(
        ...,
        description=(
            "The currency in which all Invoice amounts are given, except the total tax amount in accounting currency. "
            "Must be an ISO 4217 3-letter currency code. Examples: 'AED', 'aed', 'USD', 'EUR'. "
            "Scan ALL columns whose sample values are 3-letter currency codes, regardless of column name. "
            "MoF field #4 (Invoice currency Code)."
        ),
    )

    invoice_transaction_type_code: str = Field(
        ...,
        description=(
            "A sequence of 8 binary flags (XXXXXXXX) identifying special invoice transaction types. "
            "Each position is '1' (applicable) or '0' (not applicable): "
            "Pos 1: Free Trade Zone | Pos 2: Deemed Supply | Pos 3: Margin Scheme | "
            "Pos 4: Summary Invoice | Pos 5: Continuous Supply | Pos 6: Disclosed Agent Billing | "
            "Pos 7: Supply through e-commerce | Pos 8: Exports. "
            "Example: '00000000' (standard), '00000001' (export). "
            "MoF field #5."
        ),
    )

    payment_due_date: str = Field(
        ...,
        description=(
            "The date when the payment is due. "
            "Expected format ISO 8601 YYYY-MM-DD, but also accept M/D/YYYY or D-M-YYYY variants. "
            "Look for columns named 'due date', 'payment due', 'due by', 'pay by'. "
            "MoF field #6."
        ),
    )

    business_process_type: str = Field(
        ...,
        description=(
            "Identifies the business process context. Predefined value: 'urn:peppol:bis:billing'. "
            "MoF field #7."
        ),
    )

    specification_identifier: str = Field(
        ...,
        description=(
            "Identification of the specification containing the full rule set. "
            "Predefined value: 'urn:peppol:pint:billing-1@ae-1'. "
            "MoF field #8."
        ),
    )

    payment_means_type_code: str = Field(
        ...,
        description=(
            "An identifier indicating how a payment is expected to be or has been settled. "
            "Based on UNCL 4461 code list. Valid codes: '30' (credit transfer), '42' (payment to bank account), "
            "'48' (bank card), '54' (credit card), '55' (debit card), '97' (not defined), 'ZZZ' (mutually defined). "
            "Do NOT map to plain-text descriptions like 'Wire Transfer', 'Credit Card', or 'Due on Receipt'. "
            "MoF field #9."
        ),
    )

    # ============================================================================
    # SELLER DETAILS (MoF #10–20)
    # ============================================================================

    seller_name: str = Field(
        ...,
        description=(
            "The full formal name by which the Seller is registered in the national registry of legal entities "
            "or as a taxable person or otherwise trades as a person or persons. "
            "MoF field #10."
        ),
    )

    seller_electronic_address: str = Field(
        ...,
        description=(
            "The Seller's electronic address — the Tax Identification Number (TIN) as a Peppol Participant ID. "
            "Format: scheme:identifier, e.g. '0235:1234567890', '9915:ae.taxreg.100123456700003'. "
            "Map if sample values look like Peppol IDs (colon-separated scheme:value). "
            "Do NOT map plain email addresses (user@domain.com format). "
            "MoF field #11."
        ),
    )

    seller_electronic_identifier: str = Field(
        ...,
        description=(
            "The identification scheme of the Seller's electronic address. "
            "For UAE businesses this is the fixed value '0235'. "
            "MoF field #12."
        ),
    )

    seller_legal_registration_identifier: str = Field(
        ...,
        description=(
            "An identifier issued by an official registrar that identifies the Seller as a legal entity. "
            "Examples: trade license number, Emirates ID number, passport number, cabinet decision number. "
            "MoF field #13."
        ),
    )

    seller_legal_registration_identifier_type: str = Field(
        ...,
        description=(
            "The nature of the Seller's commercial registration number. "
            "Valid values: 'TL' (Commercial/Trade license), 'EID' (Emirates ID), "
            "'PAS' (Passport), 'CD' (Cabinet Decision). "
            "MoF field #14."
        ),
    )

    seller_tax_identifier: str = Field(
        ...,
        description=(
            "The Seller's tax identifier. For UAE sellers registered for tax, this is the "
            "Tax Registration Number (TRN) — 15 digits, e.g. '100123456700003'. "
            "For sellers without a TRN, provide the Tax Identification Number (TIN) — 10 digits. "
            "MoF field #15."
        ),
    )

    seller_tax_scheme_code: str = Field(
        ...,
        description=(
            "The scheme of the Seller's tax identifier. Default value: 'VAT'. "
            "MoF field #16."
        ),
    )

    seller_address_line_1: str = Field(
        ...,
        description=(
            "The main address line of the Seller's address. "
            "Typically street name, building number, or P.O. Box. "
            "MoF field #17."
        ),
    )

    seller_city: str = Field(
        ...,
        description=(
            "The common name of the city, town or village where the Seller address is located. "
            "Examples: 'Dubai', 'Abu Dhabi', 'Sharjah'. "
            "MoF field #18."
        ),
    )

    seller_country_subdivision: str = Field(
        ...,
        description=(
            "The subdivision of the Seller's country — region, county, state, or province. "
            "For UAE: emirate name or code (Dubai/dxb, Abu Dhabi/auh, Sharjah/shj, "
            "Ajman/ajm, Fujairah/fuj, Ras Al Khaimah/rak, Umm Al Quwain/uaq). "
            "MoF field #19."
        ),
    )

    seller_country_code: str = Field(
        ...,
        description=(
            "A code identifying the Seller's country. For UAE: 'AE'. "
            "Must be ISO 3166-1 Alpha-2 code. Examples: 'AE', 'IN', 'US'. "
            "MoF field #20."
        ),
    )

    # ============================================================================
    # BUYER DETAILS (MoF #21–29)
    # ============================================================================

    buyer_name: str = Field(
        ...,
        description=(
            "The full name of the Buyer. "
            "Examples: 'ABC Trading LLC', 'Ministry of Finance'. "
            "MoF field #21."
        ),
    )

    buyer_electronic_address: str = Field(
        ...,
        description=(
            "The Buyer's electronic address to which the invoice is delivered. "
            "Must be a valid Peppol Participant ID. Format: scheme:identifier, "
            "e.g. '0235:9876543210', '9915:ae.taxreg.987654321'. "
            "Map if sample values look like Peppol IDs. "
            "Do NOT map plain email addresses. "
            "MoF field #22."
        ),
    )

    buyer_electronic_identifier: str = Field(
        ...,
        description=(
            "An identifier of the Buyer — the electronic address scheme. "
            "For UAE buyers, fixed value '0235'. "
            "MoF field #23."
        ),
    )

    buyer_tax_identifier: str = Field(
        ...,
        description=(
            "The Buyer's tax identifier. For UAE buyers registered for tax, this is the "
            "Tax Registration Number (TRN) — 15 digits, e.g. '100987654300003'. "
            "For buyers without a TRN, provide the Tax Identification Number (TIN). "
            "MoF field #24."
        ),
    )

    buyer_tax_scheme_code: str = Field(
        ...,
        description=(
            "The scheme of the Buyer's tax identifier. Default value: 'VAT'. "
            "MoF field #25."
        ),
    )

    buyer_address_line_1: str = Field(
        ...,
        description=(
            "The main address line of the Buyer's address. "
            "Prefer columns containing 'billing' over 'delivery', 'ship', 'dispatch', or 'consign'. "
            "If only delivery/shipping columns exist, output null. "
            "MoF field #26."
        ),
    )

    buyer_city: str = Field(
        ...,
        description=(
            "The common name of the city, town or village where the Buyer's address is located. "
            "Examples: 'Dubai', 'Abu Dhabi', 'Sharjah'. "
            "MoF field #27."
        ),
    )

    buyer_country_subdivision: str = Field(
        ...,
        description=(
            "The subdivision of the Buyer's country — region, county, state, or province. "
            "For UAE buyers: emirate name or ISO 3166-2 code. "
            "MoF field #28."
        ),
    )

    buyer_country_code: str = Field(
        ...,
        description=(
            "A code identifying the Buyer's country. "
            "Must be ISO 3166-1 Alpha-2 code. Examples: 'AE', 'IN', 'US'. "
            "MoF field #29."
        ),
    )

    # ============================================================================
    # DOCUMENT TOTALS (MoF #30–34)
    # ============================================================================

    sum_of_invoice_line_net_amount: float = Field(
        ...,
        description=(
            "Sum of all Invoice line net amounts in the Invoice. "
            "This is the subtotal before tax (invoice net total). "
            "MoF field #30."
        ),
    )

    invoice_total_amount_without_tax: float = Field(
        ...,
        description=(
            "The total amount of the Invoice without tax. "
            "MoF field #31."
        ),
    )

    invoice_total_tax_amount: float = Field(
        ...,
        description=(
            "The total tax amount for the Invoice. "
            "MoF field #32."
        ),
    )

    invoice_total_amount_with_tax: float = Field(
        ...,
        description=(
            "The total amount of the Invoice with tax (gross total). "
            "MoF field #33."
        ),
    )

    amount_due_for_payment: float = Field(
        ...,
        description=(
            "The outstanding amount that is requested to be paid. "
            "MoF field #34."
        ),
    )

    # ============================================================================
    # TAX BREAKDOWN (MoF #35–38)
    # ============================================================================

    tax_category_taxable_amount: float = Field(
        ...,
        description=(
            "Sum of all taxable amounts subject to a specific tax category code and tax category rate "
            "(if the tax category rate is applicable). "
            "MoF field #35."
        ),
    )

    tax_category_tax_amount: float = Field(
        ...,
        description=(
            "The total tax amount for a given tax category. "
            "MoF field #36."
        ),
    )

    tax_category_code: str = Field(
        ...,
        description=(
            "Coded identification of a tax category. "
            "Valid values: 'S' (Standard rate), 'Z' (Zero rated), 'E' (Exempt), "
            "'O' (Outside scope), 'AE' (Reverse charge). "
            "Must be a single-letter code. Do not map to TRN numbers, VAT numbers, or description strings. "
            "MoF field #37."
        ),
    )

    tax_category_rate: float = Field(
        ...,
        description=(
            "The tax rate as a percentage that applies for the relevant tax category. "
            "Example: 5.0 for 5% VAT, 0.0 for zero-rated. "
            "MoF field #38."
        ),
    )

    # ============================================================================
    # INVOICE LINE (MoF #39–51)
    # ============================================================================

    invoice_line_identifier: str = Field(
        ...,
        description=(
            "A unique identifier for the individual line within the Invoice. "
            "Can be numeric or text. Examples: '1', '001', 'LINE-A'. "
            "MoF field #39."
        ),
    )

    invoiced_quantity: float = Field(
        ...,
        description=(
            "The quantity of items (goods or services) charged in the Invoice line. "
            "Must be a positive number. "
            "MoF field #40."
        ),
    )

    invoiced_quantity_unit_of_measure_code: str = Field(
        ...,
        description=(
            "The unit of measure that applies to the invoiced quantity. "
            "Common codes per UN/ECE Rec 20: 'EA' or 'C62' (each/unit), 'KGM' or 'KG' (kilogram), "
            "'MTR' (metre), 'LTR' (litre), 'HUR' (hour), 'DAY' (day). "
            "Must be a standard code, not a full word like 'kilograms'. "
            "MoF field #41 (Unit of measure code)."
        ),
    )

    invoice_line_net_amount: float = Field(
        ...,
        description=(
            "The total amount of the Invoice line before tax. "
            "MoF field #42."
        ),
    )

    item_net_price: float = Field(
        ...,
        description=(
            "The price of an item, exclusive of tax, after subtracting item price discount. "
            "MoF field #43."
        ),
    )

    item_gross_price: float = Field(
        ...,
        description=(
            "The unit price, exclusive of tax, before subtracting item price discount. Must not be negative. "
            "MoF field #44."
        ),
    )

    item_price_base_quantity: float = Field(
        ...,
        description=(
            "The number of item units to which the price applies. Must be a positive number above zero. "
            "Example: If price is per pack of 10, base quantity is 10. "
            "MoF field #45."
        ),
    )

    invoiced_item_tax_category_code: str = Field(
        ...,
        description=(
            "The tax category code for the invoiced item. "
            "Valid values: 'S' (Standard rate), 'Z' (Zero rated), 'E' (Exempt), "
            "'O' (Outside scope), 'AE' (Reverse charge). "
            "Must be a single-letter code. Do not map to TRN numbers or description strings. "
            "MoF field #46."
        ),
    )

    invoiced_item_tax_rate: float = Field(
        ...,
        description=(
            "The tax rate as a percentage that applies to the invoiced item. "
            "Example: 5.0 for 5% VAT. "
            "MoF field #47."
        ),
    )

    vat_line_amount_in_aed: float = Field(
        ...,
        description=(
            "The VAT amount for each line item expressed in AED (UAE Dirham). "
            "UAE-specific mandatory field. "
            "MoF field #48."
        ),
    )

    invoice_line_amount_in_aed: float = Field(
        ...,
        description=(
            "The total amount payable for each line item expressed in AED (UAE Dirham). "
            "UAE-specific mandatory field. "
            "MoF field #49."
        ),
    )

    item_name: str = Field(
        ...,
        description=(
            "A name for the item. Must be a human-readable string, not a product code, SKU, or date. "
            "Examples: 'Premium Widget', 'Industrial Motor', 'Consulting Services'. "
            "MoF field #50."
        ),
    )

    item_description: str = Field(
        ...,
        description=(
            "A description for the item. Extended detail beyond item name. "
            "Examples: 'High-quality widget for industrial use', 'Grade A copper wire 2.5mm'. "
            "MoF field #51."
        ),
    )
