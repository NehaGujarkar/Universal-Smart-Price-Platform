import re
from dataclasses import dataclass

STOP_WORDS = {"the", "with", "and", "for", "new", "edition", "india", "official", "gb", "in"}


@dataclass(frozen=True)
class MatchCandidate:
    title: str
    brand: str
    gtin: str | None = None
    model_number: str | None = None
    storage: str | None = None
    color: str | None = None


def normalize_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return {tok for tok in cleaned.split() if len(tok) > 1 and tok not in STOP_WORDS}


def compute_match_confidence(source: MatchCandidate, target: MatchCandidate) -> float:
    """
    Deterministic GTIN/MPN match first (1.0), then weighted brand + model + token similarity.
    Returns a score between 0.0 and 1.0.
    """
    if source.gtin and target.gtin and source.gtin.strip() == target.gtin.strip():
        return 1.0

    if (
        source.model_number
        and target.model_number
        and source.model_number.strip().lower() == target.model_number.strip().lower()
    ):
        return 0.98

    brand_score = 1.0 if source.brand.strip().lower() == target.brand.strip().lower() else 0.0
    if brand_score == 0.0:
        return 0.0

    s_tokens = normalize_tokens(source.title)
    t_tokens = normalize_tokens(target.title)
    union = s_tokens | t_tokens
    jaccard = len(s_tokens & t_tokens) / len(union) if union else 0.0

    storage_bonus = 0.0
    if source.storage and target.storage:
        if source.storage.lower().replace(" ", "") == target.storage.lower().replace(" ", ""):
            storage_bonus = 0.12
        else:
            return round(max(0.0, jaccard * 0.5), 3)

    color_bonus = 0.05 if (source.color and target.color and source.color.lower() == target.color.lower()) else 0.0

    score = min(0.97, 0.25 * brand_score + 0.65 * jaccard + storage_bonus + color_bonus)
    return round(score, 3)
