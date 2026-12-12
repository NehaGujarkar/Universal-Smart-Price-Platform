from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.engagement import PriceAlert, PriceAlertNotification
from app.models.product import ProductVariant
from app.models.retailer import RetailerProduct
from app.models.user import User, UserActivity
from app.schemas.user_features import (
    NotificationResponse,
    PriceAlertCreateRequest,
    PriceAlertResponse,
)

router = APIRouter(prefix="/alerts", tags=["Price Alerts & Notifications"])


def _lowest_offer_info(variant: ProductVariant) -> tuple[Decimal | None, str]:
    best_price: Decimal | None = None
    best_retailer = ""
    for rp in variant.retailer_products:
        if rp.price_records:
            newest = max(rp.price_records, key=lambda r: r.recorded_at)
            p = Decimal(newest.selling_price)
            if best_price is None or p < best_price:
                best_price = p
                best_retailer = rp.retailer.name if rp.retailer else "Retailer"
    return best_price, best_retailer


@router.get("", response_model=list[PriceAlertResponse])
async def list_alerts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(PriceAlert)
        .where(PriceAlert.user_id == current_user.id)
        .order_by(desc(PriceAlert.created_at))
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
    out: list[PriceAlertResponse] = []
    for a in alerts:
        lowest, _ = _lowest_offer_info(a.variant)
        out.append(
            PriceAlertResponse(
                id=a.id,
                product_variant_id=a.product_variant_id,
                canonical_name=a.variant.product.canonical_name,
                variant_name=a.variant.variant_name,
                target_price=Decimal(a.target_price),
                current_lowest_price=lowest,
                is_active=a.is_active,
                last_triggered_at=a.last_triggered_at,
                created_at=a.created_at,
            )
        )
    return out


@router.post("", response_model=PriceAlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    payload: PriceAlertCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    variant_res = await db.execute(
        select(ProductVariant)
        .where(ProductVariant.id == payload.product_variant_id)
        .options(
            selectinload(ProductVariant.product),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.price_records),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.retailer),
        )
    )
    variant = variant_res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product variant not found.")

    alert = PriceAlert(
        user_id=current_user.id,
        product_variant_id=payload.product_variant_id,
        target_price=payload.target_price,
        is_active=True,
    )
    db.add(alert)
    await db.flush()

    lowest, best_retailer = _lowest_offer_info(variant)
    if lowest is not None and lowest <= payload.target_price:
        alert.last_triggered_at = datetime.now(timezone.utc)
        db.add(
            PriceAlertNotification(
                price_alert_id=alert.id,
                user_id=current_user.id,
                triggered_price=lowest,
                retailer_name=best_retailer,
                message=(
                    f"Target hit! {variant.product.canonical_name} ({variant.variant_name}) "
                    f"is Rs {lowest:,.0f} on {best_retailer} (target: Rs {payload.target_price:,.0f})."
                ),
            )
        )

    db.add(
        UserActivity(
            user_id=current_user.id,
            action="PRICE_ALERT_CREATED",
            entity_type="price_alert",
            entity_id=str(alert.id),
            metadata_json={"target_price": str(payload.target_price)},
        )
    )
    await db.commit()
    await db.refresh(alert)

    return PriceAlertResponse(
        id=alert.id,
        product_variant_id=alert.product_variant_id,
        canonical_name=variant.product.canonical_name,
        variant_name=variant.variant_name,
        target_price=Decimal(alert.target_price),
        current_lowest_price=lowest,
        is_active=alert.is_active,
        last_triggered_at=alert.last_triggered_at,
        created_at=alert.created_at,
    )


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = await db.get(PriceAlert, alert_id)
    if not alert or alert.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Price alert not found.")
    await db.delete(alert)
    await db.commit()


@router.get("/notifications", response_model=list[NotificationResponse])
async def list_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(PriceAlertNotification)
        .where(PriceAlertNotification.user_id == current_user.id)
        .order_by(desc(PriceAlertNotification.created_at))
        .limit(50)
    )
    return list(res.scalars().all())


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = await db.get(PriceAlertNotification, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    notif.is_read = True
    await db.commit()
    await db.refresh(notif)
    return notif
