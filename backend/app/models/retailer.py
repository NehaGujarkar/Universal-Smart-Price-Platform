from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class Retailer(Base, TimestampMixin):
    __tablename__ = "retailers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    base_domain: Mapped[str] = mapped_column(String(120), nullable=False)
    integration_type: Mapped[str] = mapped_column(
        String(40), default="AFFILIATE_API", nullable=False
    )
    requires_api_approval: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    retailer_products = relationship("RetailerProduct", back_populates="retailer")


class RetailerProduct(Base, TimestampMixin):
    __tablename__ = "retailer_products"
    __table_args__ = (
        UniqueConstraint("retailer_id", "external_sku", name="uq_retailer_external_sku"),
        Index("ix_retailer_products_variant", "product_variant_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_variant_id: Mapped[int] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False
    )
    retailer_id: Mapped[int] = mapped_column(
        ForeignKey("retailers.id", ondelete="CASCADE"), nullable=False
    )
    external_sku: Mapped[str] = mapped_column(String(120), nullable=False)
    title_on_retailer: Mapped[str] = mapped_column(String(300), nullable=False)
    product_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    rating: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    data_source_mode: Mapped[str] = mapped_column(
        String(30), default="SANDBOX_DEMO", nullable=False
    )
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    variant = relationship("ProductVariant", back_populates="retailer_products")
    retailer = relationship("Retailer", back_populates="retailer_products")
    price_records = relationship(
        "PriceRecord", back_populates="retailer_product", cascade="all, delete-orphan"
    )
    offers = relationship("Offer", back_populates="retailer_product", cascade="all, delete-orphan")


class PriceRecord(Base):
    __tablename__ = "price_records"
    __table_args__ = (
        Index("ix_price_records_rp_recorded", "retailer_product_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    retailer_product_id: Mapped[int] = mapped_column(
        ForeignKey("retailer_products.id", ondelete="CASCADE"), nullable=False
    )
    mrp: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    retailer_product = relationship("RetailerProduct", back_populates="price_records")
