from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Offer(Base, TimestampMixin):
    __tablename__ = "offers"
    __table_args__ = (Index("ix_offers_rp_active", "retailer_product_id", "is_active"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    retailer_product_id: Mapped[int] = mapped_column(
        ForeignKey("retailer_products.id", ondelete="CASCADE"), nullable=False
    )
    offer_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # INSTANT_DISCOUNT | BANK_OFFER | COUPON | CASHBACK | EXCHANGE | EMI
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    discount_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # FLAT | PERCENTAGE | NO_COST_EMI
    discount_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    max_discount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    stackable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    retailer_product = relationship("RetailerProduct", back_populates="offers")
    conditions = relationship(
        "OfferCondition", back_populates="offer", cascade="all, delete-orphan"
    )


class OfferCondition(Base):
    __tablename__ = "offer_conditions"
    __table_args__ = (Index("ix_offer_conditions_offer", "offer_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    offer_id: Mapped[int] = mapped_column(
        ForeignKey("offers.id", ondelete="CASCADE"), nullable=False
    )
    min_order_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    card_type: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )  # CREDIT | DEBIT | UPI | ANY
    coupon_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    requires_exchange: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    emi_tenure_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    requires_membership: Mapped[str | None] = mapped_column(String(60), nullable=True)

    offer = relationship("Offer", back_populates="conditions")
