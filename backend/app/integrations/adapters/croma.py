import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class CromaAdapter(RetailerAdapter):
    """Croma authorized partner/affiliate feed adapter."""

    retailer_slug = "croma"
    retailer_name = "Croma"
    supported_domains = ("croma.com", "www.croma.com")

    def has_live_credentials(self) -> bool:
        return bool(settings.CROMA_PARTNER_API_KEY)

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Croma Partner API key not configured; skipping live call for %s", external_sku)
            return None
        return None
