import re
from urllib.parse import parse_qs, urlparse

from app.integrations.base import ParsedProductUrl


class UnsupportedUrlError(ValueError):
    pass


RETAILER_PATTERNS: list[tuple[str, tuple[str, ...], list[re.Pattern[str]]]] = [
    (
        "amazon_in",
        ("amazon.in", "www.amazon.in", "amzn.in"),
        [
            re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})", re.IGNORECASE),
        ],
    ),
    (
        "flipkart",
        ("flipkart.com", "www.flipkart.com", "dl.flipkart.com"),
        [
            re.compile(r"/p/(itm[a-z0-9]+)", re.IGNORECASE),
        ],
    ),
    (
        "croma",
        ("croma.com", "www.croma.com"),
        [
            re.compile(r"/p/(\d+)", re.IGNORECASE),
        ],
    ),
    (
        "reliance_digital",
        ("reliancedigital.in", "www.reliancedigital.in"),
        [
            re.compile(r"/p/(\d+)", re.IGNORECASE),
            re.compile(r"/product/([a-z0-9-]+)", re.IGNORECASE),
        ],
    ),
    (
        "myntra",
        ("myntra.com", "www.myntra.com"),
        [
            re.compile(r"/(\d{5,12})/buy", re.IGNORECASE),
            re.compile(r"/(\d{5,12})(?:/)?$", re.IGNORECASE),
        ],
    ),
    (
        "ajio",
        ("ajio.com", "www.ajio.com"),
        [
            re.compile(r"/p/([a-z0-9_]+)", re.IGNORECASE),
        ],
    ),
]


def parse_product_url(raw_url: str) -> ParsedProductUrl:
    cleaned = raw_url.strip()
    if not cleaned.startswith(("http://", "https://")):
        raise UnsupportedUrlError("URL must start with http:// or https://")

    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    if not host:
        raise UnsupportedUrlError("Invalid URL host.")

    for slug, domains, patterns in RETAILER_PATTERNS:
        if host in domains:
            # Flipkart also passes pid= in query parameters
            if slug == "flipkart":
                qs = parse_qs(parsed.query)
                if "pid" in qs and qs["pid"]:
                    sku = qs["pid"][0].strip().upper()
                    return ParsedProductUrl(
                        retailer_slug=slug,
                        external_sku=sku,
                        normalized_url=f"https://www.flipkart.com/product/p/item?pid={sku}",
                    )

            for pattern in patterns:
                match = pattern.search(parsed.path)
                if match:
                    sku = match.group(1).strip().upper()
                    normalized = f"https://{domains[-1]}{parsed.path.rstrip('/')}"
                    return ParsedProductUrl(
                        retailer_slug=slug,
                        external_sku=sku,
                        normalized_url=normalized,
                    )
            raise UnsupportedUrlError(
                f"Recognized {slug} domain, but could not extract a valid product SKU/ID from the URL path."
            )

    supported = ", ".join(slug for slug, _, _ in RETAILER_PATTERNS)
    raise UnsupportedUrlError(
        f"Unsupported retailer domain '{host}'. Supported platforms: {supported}."
    )
