from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.engagement import Wishlist
from app.models.product import ProductVariant
from app.models.retailer import RetailerProduct
from app.models.user import User, UserActivity
from app.schemas.user_features import WishlistCreateRequest, WishlistItemResponse

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])


def _lowest_price_for_variant(variant: ProductVariant) -> Decimal | None:
    prices: list[Decimal] = []
    for rp in variant.retailer_products:
        if rp.price_records:
            newest = max(rp.price_records, key=lambda r: r.recorded_at)
            prices.append(Decimal(newest.selling_price))
    return min(prices) if prices else None


@router.get("", response_model=list[WishlistItemResponse])
async def list_wishlist(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(Wishlist)
        .where(Wishlist.user_id == current_user.id)
        .order_by(desc(Wishlist.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .options(
            selectinload(Wishlist.variant).selectinload(ProductVariant.product),
            selectinload(Wishlist.variant)
            .selectinload(ProductVariant.retailer_products)
            .selectinload(RetailerProduct.price_records),
        )
    )
    items = list(res.scalars().all())
    return [
        WishlistItemResponse(
            id=w.id,
            product_variant_id=w.product_variant_id,
            canonical_name=w.variant.product.canonical_name,
            variant_name=w.variant.variant_name,
            brand=w.variant.product.brand,
            image_url=w.variant.product.image_url,
            lowest_current_price=_lowest_price_for_variant(w.variant),
            notes=w.notes,
            created_at=w.created_at,
        )
        for w in items
    ]


@router.post("", response_model=WishlistItemResponse, status_code=status.HTTP_201_CREATED)
async def add_to_wishlist(
    payload: WishlistCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    variant_res = await db.execute(
        select(ProductVariant)
        .where(ProductVariant.id == payload.product_variant_id)
        .options(
            selectinload(ProductVariant.product),
            selectinload(ProductVariant.retailer_products).selectinload(RetailerProduct.price_records),
        )
    )
    variant = variant_res.scalar_one_or_none()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product variant not found.")

    existing = await db.execute(
        select(Wishlist).where(
            Wishlist.user_id == current_user.id,
            Wishlist.product_variant_id == payload.product_variant_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already in wishlist.")

    wish = Wishlist(
        user_id=current_user.id,
        product_variant_id=payload.product_variant_id,
        notes=payload.notes,
    )
    db.add(wish)
    await db.flush()
    db.add(
        UserActivity(
            user_id=current_user.id,
            action="WISHLIST_ADD",
            entity_type="product_variant",
            entity_id=str(payload.product_variant_id),
        )
    )
    await db.commit()
    await db.refresh(wish)

    return WishlistItemResponse(
        id=wish.id,
        product_variant_id=wish.product_variant_id,
        canonical_name=variant.product.canonical_name,
        variant_name=variant.variant_name,
        brand=variant.product.brand,
        image_url=variant.product.image_url,
        lowest_current_price=_lowest_price_for_variant(variant),
        notes=wish.notes,
        created_at=wish.created_at,
    )


@router.delete("/{wishlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_wishlist(
    wishlist_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wish = await db.get(Wishlist, wishlist_id)
    if not wish or wish.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist item not found.")
    await db.delete(wish)
    await db.commit()
