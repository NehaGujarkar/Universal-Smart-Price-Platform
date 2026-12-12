import hashlib
import json
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.cache import cache
from app.core.config import settings
from app.integrations.base import DataSourceMode
from app.integrations.registry import retailer_registry
from app.integrations.url_parser import UnsupportedUrlError, parse_product_url
from app.models.engagement import SearchHistory
from app.models.offer import Offer
from app.models.product import ProductVariant
from app.models.retailer import PriceRecord, Retailer, RetailerProduct
from app.models.user import User, UserActivity
from app.schemas.offer import OfferEligibilityInput
from app.schemas.product import (
    ComparisonResponse,
    PriceHistoryResponse,
    PricePoint,
    ProductVariantSummary,
    RetailerOfferComparisonItem,
    RetailerPriceHistorySeries,
)
from app.services.matcher import MatchCandidate, compute_match_confidence
from app.services.offer_engine import calculate_effective_price


def _cache_key(retailer: str, sku: str, eligibility: OfferEligibilityInput) -> str:
    elig_hash = hashlib.sha256(
        json.dumps(eligibility.model_dump(mode="json"), sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    return f"compare:{retailer}:{sku}:{elig_hash}"


async def _latest_price_for_rp(db: AsyncSession, retailer_product_id: int) -> PriceRecord | None:
    res = await db.execute(
        select(PriceRecord)
        .where(PriceRecord.retailer_product_id == retailer_product_id)
        .order_by(desc(PriceRecord.recorded_at))
        .limit(1)
    )
    return res.scalar_one_or_none()


async def build_variant_comparison(
    db: AsyncSession,
    variant: ProductVariant,
    eligibility: OfferEligibilityInput,
    input_url: str,
    detected_retailer: str,
    detected_sku: str,
) -> ComparisonResponse:
    rp_res = await db.execute(
        select(RetailerProduct)
        .where(RetailerProduct.product_variant_id == variant.id)
        .options(
            selectinload(RetailerProduct.retailer),
            selectinload(RetailerProduct.offers).selectinload(Offer.conditions),
        )
    )
    retailer_products = list(rp_res.scalars().all())
    product = variant.product

    source_candidate = MatchCandidate(
        title=f"{product.canonical_name} {variant.variant_name}",
        brand=product.brand,
        gtin=product.gtin,
        model_number=product.model_number,
        storage=variant.storage,
        color=variant.color,
    )

    items: list[RetailerOfferComparisonItem] = []
    sandbox_present = False

    for rp in retailer_products:
        latest_price = await _latest_price_for_rp(db, rp.id)
        if not latest_price:
            continue

        if rp.data_source_mode == DataSourceMode.SANDBOX_DEMO.value:
            sandbox_present = True

        target_candidate = MatchCandidate(
            title=rp.title_on_retailer,
            brand=product.brand,
            gtin=product.gtin,
            model_number=product.model_number,
            storage=variant.storage,
            color=variant.color,
        )
        confidence = compute_match_confidence(source_candidate, target_candidate)
        pricing = calculate_effective_price(
            mrp=Decimal(latest_price.mrp),
            selling_price=Decimal(latest_price.selling_price),
            offers=list(rp.offers),
            eligibility=eligibility,
        )

        items.append(
            RetailerOfferComparisonItem(
                retailer_product_id=rp.id,
                retailer_slug=rp.retailer.slug,
                retailer_name=rp.retailer.name,
                external_sku=rp.external_sku,
                title_on_retailer=rp.title_on_retailer,
                product_url=rp.product_url,
                in_stock=rp.in_stock,
                rating=rp.rating,
                review_count=rp.review_count,
                data_source_mode=rp.data_source_mode,
                last_synced_at=rp.last_synced_at,
                match_confidence=confidence,
                pricing=pricing,
            )
        )

    items.sort(key=lambda item: (not item.in_stock, item.pricing.effective_price))
    best_deal = next((i for i in items if i.in_stock), items[0] if items else None)

    notice = (
        "Includes SANDBOX_DEMO catalog listings because live retailer API keys are not configured. "
        "Add official/affiliate credentials in .env to switch to live retailer feeds."
        if sandbox_present
        else "All listings sourced from configured official/affiliate retailer APIs."
    )

    return ComparisonResponse(
        input_url=input_url,
        detected_retailer=detected_retailer,
        detected_sku=detected_sku,
        product=ProductVariantSummary(
            id=variant.id,
            product_id=product.id,
            canonical_name=product.canonical_name,
            brand=product.brand,
            category=product.category,
            model_number=product.model_number,
            gtin=product.gtin,
            image_url=product.image_url,
            variant_name=variant.variant_name,
            color=variant.color,
            storage=variant.storage,
            ram=variant.ram,
            size=variant.size,
        ),
        best_deal=best_deal,
        comparisons=items,
        data_notice=notice,
        cached=False,
    )


async def compare_by_url(
    db: AsyncSession,
    raw_url: str,
    eligibility: OfferEligibilityInput,
    current_user: User | None = None,
) -> ComparisonResponse:
    try:
        parsed = parse_product_url(raw_url)
    except UnsupportedUrlError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    key = _cache_key(parsed.retailer_slug, parsed.external_sku, eligibility)
    cached_payload = await cache.get_json(key)
    if cached_payload:
        cached_payload["cached"] = True
        return ComparisonResponse(**cached_payload)

    # Try live official/affiliate adapter first if credentials exist
    adapter = retailer_registry.get(parsed.retailer_slug)
    if adapter and adapter.has_live_credentials():
        await adapter.fetch_by_sku(parsed.external_sku)

    # Resolve retailer_product in normalized database
    rp_res = await db.execute(
        select(RetailerProduct)
        .join(Retailer, Retailer.id == RetailerProduct.retailer_id)
        .where(
            Retailer.slug == parsed.retailer_slug,
            RetailerProduct.external_sku == parsed.external_sku,
        )
        .options(selectinload(RetailerProduct.variant).selectinload(ProductVariant.product))
    )
    rp = rp_res.scalar_one_or_none()

    if not rp:
        if not settings.ALLOW_SANDBOX_DEMO_FALLBACK:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found in configured live retailer APIs.",
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"SKU '{parsed.external_sku}' on '{parsed.retailer_slug}' is not in the local sandbox catalog yet, "
                "and live retailer API credentials are not configured. Try one of the sample product URLs below or configure API keys in .env."
            ),
        )

    response = await build_variant_comparison(
        db=db,
        variant=rp.variant,
        eligibility=eligibility,
        input_url=raw_url,
        detected_retailer=parsed.retailer_slug,
        detected_sku=parsed.external_sku,
    )

    # Record search history & user activity
    db.add(
        SearchHistory(
            user_id=current_user.id if current_user else None,
            query_input=raw_url,
            detected_retailer=parsed.retailer_slug,
            resolved_product_id=rp.variant.product_id,
        )
    )
    if current_user:
        db.add(
            UserActivity(
                user_id=current_user.id,
                action="COMPARE_URL",
                entity_type="product_variant",
                entity_id=str(rp.variant_id if hasattr(rp, "variant_id") else rp.product_variant_id),
                metadata_json={"retailer": parsed.retailer_slug, "sku": parsed.external_sku},
            )
        )
    await db.commit()

    await cache.set_json(key, response.model_dump(mode="json"))
    return response


async def get_price_history(db: AsyncSession, product_variant_id: int) -> PriceHistoryResponse:
    variant_res = await db.execute(
        select(ProductVariant)
        .where(ProductVariant.id == product_variant_id)
        .options(
            selectinload(ProductVariant.product),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.retailer),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.price_records),
        )
    )
    variant = variant_res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product variant not found.")

    series: list[RetailerPriceHistorySeries] = []
    all_prices: list[Decimal] = []

    for rp in variant.retailer_products:
        sorted_records = sorted(rp.price_records, key=lambda r: r.recorded_at)
        points = [
            PricePoint(
                recorded_at=rec.recorded_at,
                mrp=Decimal(rec.mrp),
                selling_price=Decimal(rec.selling_price),
            )
            for rec in sorted_records
        ]
        all_prices.extend(p.selling_price for p in points)
        series.append(
            RetailerPriceHistorySeries(
                retailer_slug=rp.retailer.slug,
                retailer_name=rp.retailer.name,
                data_source_mode=rp.data_source_mode,
                points=points,
            )
        )

    return PriceHistoryResponse(
        product_variant_id=variant.id,
        canonical_name=variant.product.canonical_name,
        variant_name=variant.variant_name,
        lowest_recorded_price=min(all_prices) if all_prices else None,
        highest_recorded_price=max(all_prices) if all_prices else None,
        series=series,
    )
