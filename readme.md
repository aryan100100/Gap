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
