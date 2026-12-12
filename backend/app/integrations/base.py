from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class DataSourceMode(str, Enum):
    OFFICIAL_API = "OFFICIAL_API"
    AFFILIATE_API = "AFFILIATE_API"
    SANDBOX_DEMO = "SANDBOX_DEMO"


@dataclass(frozen=True)
class ParsedProductUrl:
    retailer_slug: str
    external_sku: str
    normalized_url: str


@dataclass(frozen=True)
class ExternalProductSnapshot:
    retailer_slug: str
    external_sku: str
    title: str
    brand: str
    category: str
    gtin: str | None
    mrp: Decimal
    selling_price: Decimal
    product_url: str
    in_stock: bool
    data_source_mode: DataSourceMode


class RetailerAdapter(ABC):
    """SOLID abstraction for permitted e-commerce retailer integrations."""

    retailer_slug: str
    retailer_name: str
    supported_domains: tuple[str, ...]
    requires_api_approval: bool = True

    @abstractmethod
    def has_live_credentials(self) -> bool:
        """Return True only when official/affiliate API credentials are configured."""

    @abstractmethod
    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        """Fetch a product snapshot via official/affiliate API when credentials exist."""
