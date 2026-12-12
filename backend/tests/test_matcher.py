from app.services.matcher import MatchCandidate, compute_match_confidence


def test_exact_gtin_returns_1():
    a = MatchCandidate(title="Apple iPhone 15 128GB", brand="Apple", gtin="0195949036064")
    b = MatchCandidate(title="iPhone 15 (Black, 128 GB)", brand="Apple", gtin="0195949036064")
    assert compute_match_confidence(a, b) == 1.0


def test_different_brand_returns_0():
    a = MatchCandidate(title="Apple iPhone 15 128GB", brand="Apple")
    b = MatchCandidate(title="Samsung Galaxy S24 128GB", brand="Samsung")
    assert compute_match_confidence(a, b) == 0.0
