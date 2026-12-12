import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class AjioAdapter(RetailerAdapter):
    """Ajio authorized fashion partner catalog adapter."""

    retailer_slug = "ajio"
    retailer_name = "Ajio"
    supported_domains = ("ajio.com", "www.ajio.com")

    def has_live_credentials(self) -> bool:
        return bool(settings.AJIO_PARTNER_API_KEY)

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Ajio Partner API key not configured; skipping live call for %s", external_sku)
            return None
        return None
