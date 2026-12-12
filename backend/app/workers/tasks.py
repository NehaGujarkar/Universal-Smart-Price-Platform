import asyncio
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.engagement import PriceAlert, PriceAlertNotification
from app.models.product import ProductVariant
from app.models.retailer import RetailerProduct
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _run_alert_evaluation() -> int:
    triggered = 0
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(PriceAlert)
            .where(PriceAlert.is_active.is_(True))
            .options(
                selectinload(PriceAlert.variant).selectinload(ProductVariant.product),
                selectinload(PriceAlert.variant)
                .selectinload(ProductVariant.retailer_products)
                .selectinload(RetailerProduct.price_records),
                selectinload(PriceAlert.variant)
                .selectinload(ProductVariant.retailer_products)
                .selectinload(RetailerProduct.retailer),
            )
        )
        alerts = list(res.scalars().all())
        for alert in alerts:
            best_price: Decimal | None = None
            best_retailer = ""
            for rp in alert.variant.retailer_products:
                if rp.price_records:
                    newest = max(rp.price_records, key=lambda r: r.recorded_at)
                    p = Decimal(newest.selling_price)
                    if best_price is None or p < best_price:
                        best_price = p
                        best_retailer = rp.retailer.name if rp.retailer else "Retailer"

            if best_price is not None and best_price <= Decimal(alert.target_price):
                alert.last_triggered_at = datetime.now(timezone.utc)
                db.add(
                    PriceAlertNotification(
                        price_alert_id=alert.id,
                        user_id=alert.user_id,
                        triggered_price=best_price,
                        retailer_name=best_retailer,
                        message=(
                            f"Price drop alert! {alert.variant.product.canonical_name} "
                            f"({alert.variant.variant_name}) is now Rs {best_price:,.0f} on {best_retailer}."
                        ),
                    )
                )
                triggered += 1
        await db.commit()
    return triggered


@celery_app.task(name="app.workers.tasks.evaluate_price_alerts")
def evaluate_price_alerts() -> dict[str, int]:
    count = asyncio.run(_run_alert_evaluation())
    logger.info("Evaluated active price alerts; triggered=%d", count)
    return {"triggered_notifications": count}
