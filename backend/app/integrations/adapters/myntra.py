import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class MyntraAdapter(RetailerAdapter):
    """Myntra authorized fashion affiliate catalog adapter."""

    retailer_slug = "myntra"
    retailer_name = "Myntra"
    supported_domains = ("myntra.com", "www.myntra.com")

    def has_live_credentials(self) -> bool:
        return bool(settings.MYNTRA_PARTNER_API_KEY)

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Myntra Partner API key not configured; skipping live call for %s", external_sku)
            return None
        return None
