from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_optional_user
from app.db.session import get_db
from app.models.product import ProductVariant
from app.models.retailer import PriceRecord, RetailerProduct
from app.models.user import User
from app.schemas.offer import OfferEligibilityInput
from app.schemas.product import (
    CatalogItemResponse,
    CompareUrlRequest,
    ComparisonResponse,
    PriceHistoryResponse,
)
from app.services.comparison_service import (
    build_variant_comparison,
    compare_by_url,
    get_price_history,
)

router = APIRouter(tags=["Comparison & Products"])


@router.post("/compare/url", response_model=ComparisonResponse)
async def compare_product_url(
    payload: CompareUrlRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    return await compare_by_url(db, payload.url, payload.eligibility, current_user)


@router.get("/products", response_model=list[CatalogItemResponse])
async def list_products(
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(ProductVariant)
        .options(
            selectinload(ProductVariant.product),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.price_records),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    res = await db.execute(stmt)
    variants = list(res.scalars().all())

    results: list[CatalogItemResponse] = []
    for v in variants:
        if q and q.lower() not in f"{v.product.canonical_name} {v.product.brand} {v.variant_name}".lower():
            continue
        latest_prices: list[Decimal] = []
        sample_url: str | None = None
        for rp in v.retailer_products:
            if not sample_url:
                sample_url = rp.product_url
            if rp.price_records:
                newest = max(rp.price_records, key=lambda r: r.recorded_at)
                latest_prices.append(Decimal(newest.selling_price))

        results.append(
            CatalogItemResponse(
                product_variant_id=v.id,
                canonical_name=v.product.canonical_name,
                brand=v.product.brand,
                category=v.product.category,
                variant_name=v.variant_name,
                image_url=v.product.image_url,
                lowest_selling_price=min(latest_prices) if latest_prices else None,
                retailer_count=len(v.retailer_products),
                sample_url=sample_url,
            )
        )
    return results


@router.post("/products/{product_variant_id}/compare", response_model=ComparisonResponse)
async def compare_variant_by_id(
    product_variant_id: int,
    eligibility: OfferEligibilityInput = OfferEligibilityInput(),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ProductVariant)
        .where(ProductVariant.id == product_variant_id)
        .options(selectinload(ProductVariant.product))
    )
    variant = res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product variant not found.")
    return await build_variant_comparison(
        db=db,
        variant=variant,
        eligibility=eligibility,
        input_url=f"variant://{product_variant_id}",
        detected_retailer="catalog",
        detected_sku=str(product_variant_id),
    )


@router.get("/products/{product_variant_id}/price-history", response_model=PriceHistoryResponse)
async def product_price_history(
    product_variant_id: int,
    db: AsyncSession = Depends(get_db),
):
    return await get_price_history(db, product_variant_id)
