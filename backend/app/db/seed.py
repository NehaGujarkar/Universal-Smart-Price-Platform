import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine
from app.models.offer import Offer, OfferCondition
from app.models.product import Product, ProductVariant
from app.models.retailer import PriceRecord, Retailer, RetailerProduct


RETAILERS_SEED = [
    ("amazon_in", "Amazon India", "amazon.in", "OFFICIAL_API"),
    ("flipkart", "Flipkart", "flipkart.com", "AFFILIATE_API"),
    ("croma", "Croma", "croma.com", "AFFILIATE_API"),
    ("reliance_digital", "Reliance Digital", "reliancedigital.in", "AFFILIATE_API"),
    ("myntra", "Myntra", "myntra.com", "AFFILIATE_API"),
    ("ajio", "Ajio", "ajio.com", "AFFILIATE_API"),
]


async def seed_database() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        existing_retailers = await db.execute(select(Retailer))
        if existing_retailers.scalars().first():
            print("Database already seeded; skipping.")
            return

        retailers: dict[str, Retailer] = {}
        for slug, name, domain, int_type in RETAILERS_SEED:
            r = Retailer(
                slug=slug,
                name=name,
                base_domain=domain,
                integration_type=int_type,
                requires_api_approval=True,
                is_active=True,
            )
            db.add(r)
            retailers[slug] = r
        await db.flush()

        now = datetime.now(timezone.utc)

        # Product 1: Apple iPhone 15 (128GB, Black) — Electronics across Amazon, Flipkart, Croma, Reliance Digital
        p1 = Product(
            canonical_name="Apple iPhone 15",
            brand="Apple",
            model_number="MTP03HN/A",
            category="Smartphones",
            gtin="0195949036064",
            description="6.1-inch Super Retina XDR display, A16 Bionic chip, 48MP main camera, USB-C.",
            image_url="https://images.unsplash.com/photo-1695048133142-1a20484d2569?auto=format&fit=crop&w=600&q=80",
        )
        db.add(p1)
        await db.flush()

        v1 = ProductVariant(
            product_id=p1.id,
            variant_name="128GB - Black",
            color="Black",
            storage="128GB",
            ram="6GB",
        )
        db.add(v1)
        await db.flush()

        p1_listings = [
            (
                "amazon_in",
                "B0CHX2F5QT",
                "Apple iPhone 15 (128 GB) - Black",
                "https://www.amazon.in/dp/B0CHX2F5QT",
                Decimal("79900"),
                [Decimal("72999"), Decimal("71999"), Decimal("70499"), Decimal("69900"), Decimal("68999")],
                Decimal("4.6"),
                12480,
                [
                    ("BANK_OFFER", "HDFC Bank Credit Card Instant Discount", "FLAT", Decimal("4000"), Decimal("4000"), True, {"bank_name": "HDFC", "card_type": "CREDIT", "min_order_value": Decimal("50000")}),
                    ("CASHBACK", "Amazon Pay ICICI 5% Cashback", "PERCENTAGE", Decimal("5"), Decimal("3500"), False, {"bank_name": "ICICI", "card_type": "CREDIT", "requires_membership": "Amazon Prime"}),
                    ("EXCHANGE", "Exchange Bonus on Smartphones", "FLAT", Decimal("2000"), Decimal("2000"), True, {"requires_exchange": True}),
                ],
            ),
            (
                "flipkart",
                "MOBGTAGPTB3VS24W",
                "Apple iPhone 15 (Black, 128 GB)",
                "https://www.flipkart.com/apple-iphone-15-black-128-gb/p/itm6ac6485515ae4?pid=MOBGTAGPTB3VS24W",
                Decimal("79900"),
                [Decimal("71999"), Decimal("70999"), Decimal("69999"), Decimal("67999"), Decimal("67499")],
                Decimal("4.7"),
                48920,
                [
                    ("BANK_OFFER", "SBI Credit Card Instant Discount", "FLAT", Decimal("3500"), Decimal("3500"), True, {"bank_name": "SBI", "card_type": "CREDIT", "min_order_value": Decimal("40000")}),
                    ("COUPON", "Festive Saver Coupon", "FLAT", Decimal("1000"), Decimal("1000"), True, {"coupon_code": "SAVE1000"}),
                    ("EMI", "6-Month No Cost EMI Benefit", "NO_COST_EMI", Decimal("1800"), Decimal("1800"), True, {"emi_tenure_months": 6}),
                ],
            ),
            (
                "croma",
                "300652",
                "Apple iPhone 15 128GB Black",
                "https://www.croma.com/apple-iphone-15-128gb-black/p/300652",
                Decimal("79900"),
                [Decimal("73900"), Decimal("72900"), Decimal("71900"), Decimal("70900"), Decimal("69490")],
                Decimal("4.5"),
                1840,
                [
                    ("BANK_OFFER", "ICICI Bank Instant Savings", "FLAT", Decimal("4500"), Decimal("4500"), True, {"bank_name": "ICICI", "card_type": "CREDIT", "min_order_value": Decimal("50000")}),
                ],
            ),
            (
                "reliance_digital",
                "493839312",
                "Apple iPhone 15 128 GB, Black",
                "https://www.reliancedigital.in/apple-iphone-15-128-gb-black/p/493839312",
                Decimal("79900"),
                [Decimal("73490"), Decimal("72490"), Decimal("71490"), Decimal("69990"), Decimal("69290")],
                Decimal("4.5"),
                910,
                [
                    ("BANK_OFFER", "HDFC Bank Instant Cashback", "FLAT", Decimal("3000"), Decimal("3000"), True, {"bank_name": "HDFC", "card_type": "CREDIT"}),
                    ("INSTANT_DISCOUNT", "Online Store Direct Rebate", "FLAT", Decimal("500"), Decimal("500"), True, {}),
                ],
            ),
        ]

        # Product 2: Sony WH-1000XM5 Wireless Headphones
        p2 = Product(
            canonical_name="Sony WH-1000XM5 Wireless Noise Cancelling Headphones",
            brand="Sony",
            model_number="WH1000XM5/B",
            category="Audio",
            gtin="4548736132566",
            description="Industry-leading ANC headphones with 30-hour battery life and multipoint Bluetooth.",
            image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=600&q=80",
        )
        db.add(p2)
        await db.flush()

        v2 = ProductVariant(
            product_id=p2.id,
            variant_name="Midnight Black",
            color="Black",
        )
        db.add(v2)
        await db.flush()

        p2_listings = [
            (
                "amazon_in",
                "B09XS7JWHH",
                "Sony WH-1000XM5 Active Noise Cancelling Headphones - Black",
                "https://www.amazon.in/dp/B09XS7JWHH",
                Decimal("34990"),
                [Decimal("29990"), Decimal("28990"), Decimal("27990"), Decimal("26990"), Decimal("25990")],
                Decimal("4.5"),
                6320,
                [
                    ("BANK_OFFER", "HDFC Credit Card 10% Off", "PERCENTAGE", Decimal("10"), Decimal("2000"), True, {"bank_name": "HDFC", "card_type": "CREDIT", "min_order_value": Decimal("15000")}),
                ],
            ),
            (
                "croma",
                "262565",
                "Sony WH-1000XM5 Bluetooth Headphone Black",
                "https://www.croma.com/sony-wh-1000xm5/p/262565",
                Decimal("34990"),
                [Decimal("30990"), Decimal("29990"), Decimal("28490"), Decimal("27490"), Decimal("26490")],
                Decimal("4.6"),
                740,
                [
                    ("COUPON", "Audio Fest Coupon", "FLAT", Decimal("1500"), Decimal("1500"), True, {"coupon_code": "AUDIO1500"}),
                ],
            ),
            (
                "reliance_digital",
                "493177564",
                "Sony WH-1000XM5 Wireless Over-Ear Headphones Black",
                "https://www.reliancedigital.in/sony-wh-1000xm5/p/493177564",
                Decimal("34990"),
                [Decimal("29990"), Decimal("29490"), Decimal("28990"), Decimal("27990"), Decimal("26990")],
                Decimal("4.4"),
                410,
                [
                    ("BANK_OFFER", "SBI Card 10% Instant Discount", "PERCENTAGE", Decimal("10"), Decimal("2500"), True, {"bank_name": "SBI", "card_type": "CREDIT"}),
                ],
            ),
        ]

        # Product 3: Nike Air Max 270 Sneakers — Fashion across Myntra, Ajio, Flipkart
        p3 = Product(
            canonical_name="Nike Air Max 270 Running Sneakers",
            brand="Nike",
            model_number="AH8050-002",
            category="Footwear",
            gtin="0888407177123",
            description="Breathable mesh upper with Nike's signature 270-degree Max Air heel unit.",
            image_url="https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=600&q=80",
        )
        db.add(p3)
        await db.flush()

        v3 = ProductVariant(
            product_id=p3.id,
            variant_name="UK 9 - Black/White",
            color="Black/White",
            size="UK 9",
        )
        db.add(v3)
        await db.flush()

        p3_listings = [
            (
                "myntra",
                "19482710",
                "Nike Men Air Max 270 Sneakers Black White",
                "https://www.myntra.com/casual-shoes/nike/nike-air-max-270/19482710/buy",
                Decimal("13995"),
                [Decimal("12495"), Decimal("11995"), Decimal("11495"), Decimal("10995"), Decimal("10495")],
                Decimal("4.6"),
                2150,
                [
                    ("COUPON", "Myntra Style Saver", "PERCENTAGE", Decimal("10"), Decimal("1000"), True, {"coupon_code": "MYNTRA10"}),
                    ("BANK_OFFER", "HDFC Credit Card Instant Off", "FLAT", Decimal("750"), Decimal("750"), True, {"bank_name": "HDFC", "card_type": "CREDIT", "min_order_value": Decimal("5000")}),
                ],
            ),
            (
                "ajio",
                "469123456_BLK",
                "Nike Air Max 270 Low-Top Lace-Up Sneakers",
                "https://www.ajio.com/nike-air-max-270/p/469123456_BLK",
                Decimal("13995"),
                [Decimal("12295"), Decimal("11895"), Decimal("11295"), Decimal("10795"), Decimal("9995")],
                Decimal("4.5"),
                980,
                [
                    ("COUPON", "Ajio Super Savings", "FLAT", Decimal("800"), Decimal("800"), True, {"coupon_code": "AJIO800", "min_order_value": Decimal("4999")}),
                ],
            ),
        ]

        for variant, listings in [(v1, p1_listings), (v2, p2_listings), (v3, p3_listings)]:
            for slug, sku, title, url, mrp, prices, rating, reviews, offers in listings:
                rp = RetailerProduct(
                    product_variant_id=variant.id,
                    retailer_id=retailers[slug].id,
                    external_sku=sku,
                    title_on_retailer=title,
                    product_url=url,
                    in_stock=True,
                    rating=rating,
                    review_count=reviews,
                    data_source_mode="SANDBOX_DEMO",
                    last_synced_at=now,
                )
                db.add(rp)
                await db.flush()

                for idx, price in enumerate(prices):
                    days_ago = (len(prices) - 1 - idx) * 7
                    db.add(
                        PriceRecord(
                            retailer_product_id=rp.id,
                            mrp=mrp,
                            selling_price=price,
                            currency="INR",
                            recorded_at=now - timedelta(days=days_ago),
                        )
                    )

                for o_type, o_title, d_type, d_val, max_d, stackable, cond_kwargs in offers:
                    off = Offer(
                        retailer_product_id=rp.id,
                        offer_type=o_type,
                        title=o_title,
                        discount_type=d_type,
                        discount_value=d_val,
                        max_discount=max_d,
                        stackable=stackable,
                        is_active=True,
                    )
                    db.add(off)
                    await db.flush()
                    if cond_kwargs:
                        db.add(OfferCondition(offer_id=off.id, **cond_kwargs))

        await db.commit()
        print("Seeded 6 retailers and 3 multi-platform SANDBOX_DEMO products with 30-day price history and offers.")


if __name__ == "__main__":
    asyncio.run(seed_database())
