from pydantic import BaseModel, Field


class UAEStandardTaxInvoiceModel(BaseModel):
    invoice_number: str = Field(..., description="A unique verification of the invoices")
    invoice_issue_date: str = Field(..., description="Date when the invoice was issued")
    invoice_currency_code:str = Field(
        ..., description=(
            "Currency in which all invoice amounts are expressed. Example india, oman, united arab emirates, Also can be in codes like AE for united arab emirates, IN for India, etc"
        )
    )
    seller_name: str = Field(
        ...,
        description=(
            "Full legal name of the Seller as registered in the national registry or as a taxable person. "
            "Required for all invoices."
        )
    )
    seller_electronic_address: str = Field(
        ..., 
        description=(
            "Electronic address of the seller, used for B2B document exchange. "
            "Must be a valid identifier such as a Peppol Participant ID. "
            "Examples: '0088:1234567890123', '9915:ae.taxreg.100123456700003'."
        )
    )

    seller_address_line_1: str = Field(
        ..., 
        description="The first line of the seller's address. Typically includes street name, building number, or P.O. Box."
    )
    seller_city: str = Field(
        ..., 
        description="The city or locality of the seller's address."
    )
    seller_country_subdivision: str = Field(
        ..., 
        description=(
            "The emirate or state in which the seller is located. "
            "Examples include: 'Dubai', 'Abu Dhabi', 'Sharjah', 'Ajman', 'Fujairah', 'Ras Al Khaimah', 'Umm Al Quwain'."
        )
    )
    seller_country_code: str = Field(
        ..., 
        description=(
            "Full country name of the seller in lowercase. "
            "Example: 'united arab emirates', 'india'. Do not use ISO country codes like 'AE' or 'IN'."
        )
    )
    buyer_name: str = Field(
        ..., 
        description=(
            "The full legal name of the buyer. "
            "Examples: 'abc trading llc', 'ministry of finance'."
        )
    )
    buyer_electronic_address: str = Field(
        ..., 
        description=(
            "Electronic address of the buyer, used to deliver the invoice electronically. "
            "This must be a valid structured identifier such as a Peppol Participant ID. "
            "Examples: '9915:ae.taxreg.100123456700003', '0088:1234567890123'."
        )
    )
    
    buyer_address_line_1: str = Field(
        ..., 
        description=(
            "The main address line of the buyer. Required as part of Buyer postal address (IBG-08). "
            "Example: 'p.o. box 12345, al barsha street'."
        )
    )
    buyer_city: str = Field(
        ..., 
        description=(
            "The city, town, or village where the buyer's address is located. "
            "Must be provided as part of Buyer postal address (IBG-08). "
            "Examples: 'dubai', 'abu dhabi', 'sharjah'."
        )
    )
    buyer_country_subdivision: str = Field(
        ..., 
        description=(
            "The subdivision (e.g., emirate or province) where the buyer is located. "
            "When buyer country is 'united arab emirates', this must be one of: "
            "'auh' (Abu Dhabi), 'dxb' (Dubai), 'shj' (Sharjah), 'uaq' (Umm Al Quwain), "
            "'fuj' (Fujairah), 'ajm' (Ajman), 'rak' (Ras Al Khaimah)."
        )
    )
    buyer_country_code: str = Field(
        ..., 
        description=(
            "Full name of the buyer's country in lowercase. "
            "Do not use ISO 3166-1 codes like 'AE' or 'IN'. "
            "Examples: 'united arab emirates', 'india'."
        )
    )
    payment_means_type_code: str = Field(
        ..., 
        description=(
            "Code indicating how the payment is expected to be made, based on UNCL 4461 code list. "
            "Examples: '31' (credit transfer), '42' (payment to bank account), '48' (bank card), "
            "'97' (not defined), 'ZZZ' (mutually defined)."
        )
    )
    payment_account_identifier: str = Field(
        ..., 
        description=(
            "Unique identifier of the seller’s financial account where the payment should be made. "
            "Mandatory when payment means type code (IBT-081) is '31' (credit transfer). "
            "Example: 'ae440026000000013210999' (IBAN or local account number)."
        )
    )
    payment_card_primary_account_number: str = Field(
        ..., 
        description="The Primary Account Number (PAN) of the card used for payment. Example: '4111111111111111'."
    )
    currency: str = Field(
        ..., 
        description="The currency used for monetary amounts in the invoice. Example: 'aed', 'usd'. Use lowercase."
    )
    
    tax_category_taxable_amount: float = Field(
        ..., 
        description=(
            "Sum of all taxable amounts subject to a specific tax category code and tax category rate. "
            "Required in each tax breakdown (IBG-23). "
            "For 'Standard rate', this must equal the sum of invoice line net amounts (IBT-131) "
            "where the tax category code (IBT-151) is 'Standard rate' and tax rate (IBT-152) matches IBT-119."
        )
    )
    
    invoice_line_identifier: str = Field(
        ..., 
        description="A unique identifier for the individual line within the Invoice."
    )
    invoiced_quantity: float = Field(
        ..., 
        description="The quantity of items (goods or services) charged in the invoice line."
    )
    invoiced_quantity_unit_of_measure_code: str = Field(
        ..., 
        description="Unit of measure code for the invoiced quantity. Must follow UN/ECE Rec 20 with Rec 21 extension."
    )
    
    item_price_base_quantity: float = Field(
        ..., 
        description="The number of item units to which the price applies. Must be a positive number above zero."
    )
    item_gross_price: float = Field(
        ..., 
        description="The unit price, exclusive of tax, before subtracting item price discount. Must not be negative."
    )

    invoiced_item_tax_category_code: str = Field(
        ..., 
        description="The tax category code for the invoiced item."
    )
    item_name: str = Field(
        ..., 
        description="A name for an item. It can never be code or date. It has to be name of item whose invoice is this column. Eg Item name or similar"
    )

    item_description: str = Field(
        ..., 
        description="A description for an item. Must occur only once."
    )
    tax_category_code: str = Field(
        ..., 
        description="Code representing the tax category applied. Example: 'S' for Standard rate, 'Z' for Zero rated."
    )

    tax_category_rate: float = Field(
        ..., 
        description="The tax rate percentage for the tax category. Example: 5.0 for 5%"
    )

    invoiced_item_tax_category_rate: float = Field(
        ..., 
        description="Tax rate applied to the individual invoiced item. Example: 5.0"
    )
