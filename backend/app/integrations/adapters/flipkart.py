import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class FlipkartAdapter(RetailerAdapter):
    """Flipkart Affiliate Product API adapter."""

    retailer_slug = "flipkart"
    retailer_name = "Flipkart"
    supported_domains = ("flipkart.com", "www.flipkart.com", "dl.flipkart.com")

    def has_live_credentials(self) -> bool:
        return bool(settings.FLIPKART_AFFILIATE_ID and settings.FLIPKART_AFFILIATE_TOKEN)

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Flipkart Affiliate credentials not configured; skipping live call for %s", external_sku)
            return None
        # Production hook: GET https://affiliate-api.flipkart.net/affiliate/1.0/product.json?id=<pid>
        logger.info("Flipkart Affiliate API live lookup invoked for PID %s", external_sku)
        return None
