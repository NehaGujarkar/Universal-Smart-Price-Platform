from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

from app.schemas.offer import EffectivePriceBreakdown, OfferEligibilityInput


class CompareUrlRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=1500)
    eligibility: OfferEligibilityInput = Field(default_factory=OfferEligibilityInput)


class RetailerOfferComparisonItem(BaseModel):
    retailer_product_id: int
    retailer_slug: str
    retailer_name: str
    external_sku: str
    title_on_retailer: str
    product_url: str
    in_stock: bool
    rating: Decimal | None
    review_count: int
    data_source_mode: str
    last_synced_at: datetime
    match_confidence: float
    pricing: EffectivePriceBreakdown


class ProductVariantSummary(BaseModel):
    id: int
    product_id: int
    canonical_name: str
    brand: str
    category: str
    model_number: str | None
    gtin: str | None
    image_url: str | None
    variant_name: str
    color: str | None
    storage: str | None
    ram: str | None
    size: str | None


class ComparisonResponse(BaseModel):
    input_url: str
    detected_retailer: str
    detected_sku: str
    product: ProductVariantSummary
    best_deal: RetailerOfferComparisonItem | None
    comparisons: list[RetailerOfferComparisonItem]
    data_notice: str
    cached: bool = False


class PricePoint(BaseModel):
    recorded_at: datetime
    mrp: Decimal
    selling_price: Decimal


class RetailerPriceHistorySeries(BaseModel):
    retailer_slug: str
    retailer_name: str
    data_source_mode: str
    points: list[PricePoint]


class PriceHistoryResponse(BaseModel):
    product_variant_id: int
    canonical_name: str
    variant_name: str
    lowest_recorded_price: Decimal | None
    highest_recorded_price: Decimal | None
    series: list[RetailerPriceHistorySeries]


class CatalogItemResponse(BaseModel):
    product_variant_id: int
    canonical_name: str
    brand: str
    category: str
    variant_name: str
    image_url: str | None
    lowest_selling_price: Decimal | None
    retailer_count: int
    sample_url: str | None
