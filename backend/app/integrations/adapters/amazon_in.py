import logging

from app.core.config import settings
from app.integrations.base import ExternalProductSnapshot, RetailerAdapter

logger = logging.getLogger(__name__)


class AmazonIndiaAdapter(RetailerAdapter):
    """Amazon India PA-API 5.0 adapter (requires approved Amazon Associates credentials)."""

    retailer_slug = "amazon_in"
    retailer_name = "Amazon India"
    supported_domains = ("amazon.in", "www.amazon.in", "amzn.in")

    def has_live_credentials(self) -> bool:
        return bool(
            settings.AMAZON_PAAPI_ACCESS_KEY
            and settings.AMAZON_PAAPI_SECRET_KEY
            and settings.AMAZON_PAAPI_PARTNER_TAG
        )

    async def fetch_by_sku(self, external_sku: str) -> ExternalProductSnapshot | None:
        if not self.has_live_credentials():
            logger.info("Amazon PA-API 5.0 credentials not configured; skipping live call for %s", external_sku)
            return None
        # Production hook: AWS SigV4 signed POST to https://webservices.amazon.in/paapi5/getitems
        logger.info("Amazon PA-API 5.0 live lookup invoked for ASIN %s", external_sku)
        return None
