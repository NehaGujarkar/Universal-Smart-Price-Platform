import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class RelianceDigitalAdapter(RetailerAdapter):
    """Reliance Digital authorized partner/affiliate feed adapter."""

    retailer_slug = "reliance_digital"
    retailer_name = "Reliance Digital"
    supported_domains = ("reliancedigital.in", "www.reliancedigital.in")

    def has_live_credentials(self) -> bool:
        return bool(settings.RELIANCE_DIGITAL_API_KEY)

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Reliance Digital API key not configured; skipping live call for %s", external_sku)
            return None
        return None
