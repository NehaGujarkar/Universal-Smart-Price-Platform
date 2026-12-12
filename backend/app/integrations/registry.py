from app.integrations.adapters.ajio import AjioAdapter
from app.integrations.adapters.amazon_in import AmazonIndiaAdapter
from app.integrations.adapters.croma import CromaAdapter
from app.integrations.adapters.flipkart import FlipkartAdapter
from app.integrations.adapters.myntra import MyntraAdapter
from app.integrations.adapters.reliance_digital import RelianceDigitalAdapter
from app.integrations.base import RetailerAdapter


class RetailerRegistry:
    def __init__(self) -> None:
        adapters: list[RetailerAdapter] = [
            AmazonIndiaAdapter(),
            FlipkartAdapter(),
            CromaAdapter(),
            RelianceDigitalAdapter(),
            MyntraAdapter(),
            AjioAdapter(),
        ]
        self._adapters: dict[str, RetailerAdapter] = {a.retailer_slug: a for a in adapters}

    def get(self, slug: str) -> RetailerAdapter | None:
        return self._adapters.get(slug)

    def all(self) -> list[RetailerAdapter]:
        return list(self._adapters.values())


retailer_registry = RetailerRegistry()
