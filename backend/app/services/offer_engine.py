from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.models.offer import Offer, OfferCondition
from app.schemas.offer import AppliedOfferDetail, EffectivePriceBreakdown, OfferEligibilityInput


def _quantize(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _check_condition(
    condition: OfferCondition,
    selling_price: Decimal,
    eligibility: OfferEligibilityInput,
) -> tuple[bool, str]:
    if condition.min_order_value is not None and selling_price < condition.min_order_value:
        return False, f"Requires minimum order value of Rs {condition.min_order_value:,.0f}"

    if condition.bank_name:
        if not eligibility.bank_name or eligibility.bank_name.strip().lower() != condition.bank_name.strip().lower():
            return False, f"Requires {condition.bank_name} card/account"

    if condition.card_type and condition.card_type.upper() != "ANY":
        if not eligibility.card_type or eligibility.card_type.strip().upper() != condition.card_type.strip().upper():
            return False, f"Requires {condition.card_type} payment mode"

    if condition.coupon_code:
        if not eligibility.coupon_code or eligibility.coupon_code.strip().upper() != condition.coupon_code.strip().upper():
            return False, f"Apply coupon code {condition.coupon_code}"

    if condition.requires_exchange and not eligibility.has_exchange_device:
        return False, "Requires eligible old device exchange"

    if condition.emi_tenure_months is not None:
        if not eligibility.prefer_emi:
            return False, f"Available on {condition.emi_tenure_months}-month EMI"
        if eligibility.emi_tenure_months and eligibility.emi_tenure_months != condition.emi_tenure_months:
            return False, f"Valid only on {condition.emi_tenure_months}-month EMI tenure"

    if condition.requires_membership:
        user_memberships = {m.strip().lower() for m in eligibility.memberships}
        if condition.requires_membership.strip().lower() not in user_memberships:
            return False, f"Requires {condition.requires_membership} membership"

    return True, "Eligible"


def _compute_offer_discount(offer: Offer, selling_price: Decimal) -> Decimal:
    if offer.discount_type == "FLAT":
        raw = Decimal(offer.discount_value)
    elif offer.discount_type == "PERCENTAGE":
        raw = (selling_price * Decimal(offer.discount_value)) / Decimal("100")
    elif offer.discount_type == "NO_COST_EMI":
        raw = Decimal(offer.discount_value)
    else:
        raw = Decimal("0")

    if offer.max_discount is not None:
        raw = min(raw, Decimal(offer.max_discount))
    return _quantize(max(Decimal("0"), raw))


def calculate_effective_price(
    mrp: Decimal,
    selling_price: Decimal,
    offers: list[Offer],
    eligibility: OfferEligibilityInput,
) -> EffectivePriceBreakdown:
    """
    Evaluates all active offers & conditions, respects stackable vs non-stackable rules,
    applies eligible exchange deductions, and returns a transparent breakdown.
    """
    now = datetime.now(timezone.utc)
    eligible_stackable: list[tuple[Offer, Decimal]] = []
    eligible_non_stackable: list[tuple[Offer, Decimal]] = []
    ineligible_details: list[AppliedOfferDetail] = []

    for offer in offers:
        if not offer.is_active:
            continue
        if offer.valid_from and offer.valid_from.replace(tzinfo=timezone.utc) > now:
            continue
        if offer.valid_until and offer.valid_until.replace(tzinfo=timezone.utc) < now:
            continue

        is_eligible = True
        reason = "Eligible"
        for cond in offer.conditions:
            ok, msg = _check_condition(cond, selling_price, eligibility)
            if not ok:
                is_eligible = False
                reason = msg
                break

        discount_amt = _compute_offer_discount(offer, selling_price)
        if not is_eligible:
            ineligible_details.append(
                AppliedOfferDetail(
                    offer_id=offer.id,
                    offer_type=offer.offer_type,
                    title=offer.title,
                    discount_amount=discount_amt,
                    eligible=False,
                    reason=reason,
                    applied=False,
                )
            )
            continue

        if offer.stackable:
            eligible_stackable.append((offer, discount_amt))
        else:
            eligible_non_stackable.append((offer, discount_amt))

    # Pick best non-stackable offer if any, and compare with sum of stackable offers
    stackable_total = sum((amt for _, amt in eligible_stackable), Decimal("0"))
    best_non_stackable = max(eligible_non_stackable, key=lambda x: x[1], default=None)

    applied_details: list[AppliedOfferDetail] = []
    if best_non_stackable and best_non_stackable[1] > stackable_total:
        chosen_offer, chosen_amt = best_non_stackable
        total_offer_savings = chosen_amt
        applied_details.append(
            AppliedOfferDetail(
                offer_id=chosen_offer.id,
                offer_type=chosen_offer.offer_type,
                title=chosen_offer.title,
                discount_amount=chosen_amt,
                eligible=True,
                reason="Best non-stackable offer applied",
                applied=True,
            )
        )
    else:
        total_offer_savings = stackable_total
        for off, amt in eligible_stackable:
            applied_details.append(
                AppliedOfferDetail(
                    offer_id=off.id,
                    offer_type=off.offer_type,
                    title=off.title,
                    discount_amount=amt,
                    eligible=True,
                    reason="Applied",
                    applied=True,
                )
            )
        if best_non_stackable:
            off, amt = best_non_stackable
            ineligible_details.append(
                AppliedOfferDetail(
                    offer_id=off.id,
                    offer_type=off.offer_type,
                    title=off.title,
                    discount_amount=amt,
                    eligible=True,
                    reason="Skipped because combined stackable offers save more",
                    applied=False,
                )
            )

    exchange_deduction = (
        _quantize(eligibility.exchange_device_value)
        if eligibility.has_exchange_device and eligibility.exchange_device_value > 0
        else Decimal("0.00")
    )

    effective_price = _quantize(
        max(Decimal("0.00"), selling_price - total_offer_savings - exchange_deduction)
    )

    estimated_monthly_emi: Decimal | None = None
    if eligibility.prefer_emi:
        months = eligibility.emi_tenure_months or 6
        estimated_monthly_emi = _quantize(effective_price / Decimal(months))

    return EffectivePriceBreakdown(
        mrp=_quantize(mrp),
        selling_price=_quantize(selling_price),
        total_offer_savings=_quantize(total_offer_savings),
        exchange_deduction=exchange_deduction,
        effective_price=effective_price,
        estimated_monthly_emi=estimated_monthly_emi,
        applied_offers=applied_details,
        ineligible_offers=ineligible_details,
    )
