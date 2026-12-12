from decimal import Decimal
from pydantic import BaseModel, Field


class OfferEligibilityInput(BaseModel):
    bank_name: str | None = Field(default=None, description="e.g., HDFC, ICICI, SBI, Axis")
    card_type: str | None = Field(default=None, description="CREDIT | DEBIT | UPI")
    coupon_code: str | None = Field(default=None)
    has_exchange_device: bool = False
    exchange_device_value: Decimal = Field(default=Decimal("0"), ge=0)
    prefer_emi: bool = False
    emi_tenure_months: int | None = Field(default=None, ge=3, le=24)
    memberships: list[str] = Field(default_factory=list, description="e.g., ['Amazon Prime', 'Flipkart Plus']")


class AppliedOfferDetail(BaseModel):
    offer_id: int
    offer_type: str
    title: str
    discount_amount: Decimal
    eligible: bool
    reason: str
    applied: bool


class EffectivePriceBreakdown(BaseModel):
    mrp: Decimal
    selling_price: Decimal
    total_offer_savings: Decimal
    exchange_deduction: Decimal
    effective_price: Decimal
    estimated_monthly_emi: Decimal | None = None
    applied_offers: list[AppliedOfferDetail]
    ineligible_offers: list[AppliedOfferDetail]
