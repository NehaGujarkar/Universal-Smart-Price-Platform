from decimal import Decimal
from app.models.offer import Offer, OfferCondition
from app.schemas.offer import OfferEligibilityInput
from app.services.offer_engine import calculate_effective_price


def test_effective_price_applies_eligible_bank_and_exchange():
    bank_offer = Offer(
        id=1,
        retailer_product_id=1,
        offer_type="BANK_OFFER",
        title="HDFC Rs 4000 Off",
        discount_type="FLAT",
        discount_value=Decimal("4000"),
        max_discount=Decimal("4000"),
        stackable=True,
        is_active=True,
        conditions=[OfferCondition(id=1, offer_id=1, bank_name="HDFC", card_type="CREDIT", min_order_value=Decimal("50000"))],
    )
    res = calculate_effective_price(
        mrp=Decimal("79900"),
        selling_price=Decimal("68999"),
        offers=[bank_offer],
        eligibility=OfferEligibilityInput(
            bank_name="HDFC",
            card_type="CREDIT",
            has_exchange_device=True,
            exchange_device_value=Decimal("10000"),
        ),
    )
    assert res.total_offer_savings == Decimal("4000.00")
    assert res.exchange_deduction == Decimal("10000.00")
    assert res.effective_price == Decimal("54999.00")
