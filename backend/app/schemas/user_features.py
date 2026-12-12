from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class WishlistCreateRequest(BaseModel):
    product_variant_id: int
    notes: str | None = Field(default=None, max_length=255)


class WishlistItemResponse(BaseModel):
    id: int
    product_variant_id: int
    canonical_name: str
    variant_name: str
    brand: str
    image_url: str | None
    lowest_current_price: Decimal | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PriceAlertCreateRequest(BaseModel):
    product_variant_id: int
    target_price: Decimal = Field(..., gt=0)


class PriceAlertResponse(BaseModel):
    id: int
    product_variant_id: int
    canonical_name: str
    variant_name: str
    target_price: Decimal
    current_lowest_price: Decimal | None
    is_active: bool
    last_triggered_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationResponse(BaseModel):
    id: int
    price_alert_id: int
    triggered_price: Decimal
    retailer_name: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchHistoryResponse(BaseModel):
    id: int
    query_input: str
    detected_retailer: str | None
    resolved_product_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardSummaryResponse(BaseModel):
    wishlist_count: int
    active_alerts_count: int
    unread_notifications_count: int
    recent_searches_count: int
    wishlists: list[WishlistItemResponse]
    alerts: list[PriceAlertResponse]
    notifications: list[NotificationResponse]
    recent_searches: list[SearchHistoryResponse]
