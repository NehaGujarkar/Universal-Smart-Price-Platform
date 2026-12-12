import pytest
from app.integrations.url_parser import UnsupportedUrlError, parse_product_url


@pytest.mark.parametrize(
    "url,expected_retailer,expected_sku",
    [
        ("https://www.amazon.in/dp/B0CHX2F5QT", "amazon_in", "B0CHX2F5QT"),
        ("https://www.flipkart.com/apple-iphone-15/p/itm6ac?pid=MOBGTAGPTB3VS24W", "flipkart", "MOBGTAGPTB3VS24W"),
        ("https://www.croma.com/apple-iphone-15-128gb-black/p/300652", "croma", "300652"),
        ("https://www.reliancedigital.in/apple-iphone-15/p/493839312", "reliance_digital", "493839312"),
        ("https://www.myntra.com/casual-shoes/nike/nike-air-max-270/19482710/buy", "myntra", "19482710"),
        ("https://www.ajio.com/nike-air-max-270/p/469123456_BLK", "ajio", "469123456_BLK"),
    ],
)
def test_supported_retailer_urls(url: str, expected_retailer: str, expected_sku: str):
    parsed = parse_product_url(url)
    assert parsed.retailer_slug == expected_retailer
    assert parsed.external_sku == expected_sku


def test_unsupported_domain_rejected():
    with pytest.raises(UnsupportedUrlError):
        parse_product_url("https://www.unknownstore.example/p/12345")
