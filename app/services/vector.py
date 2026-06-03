import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[가-힣A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text or "") if len(token) > 1]


def cosine_similarity(a: str, b: str) -> float:
    tokens_a = tokenize(a)
    tokens_b = tokenize(b)
    if not tokens_a or not tokens_b:
        return 0.0

    ca = Counter(tokens_a)
    cb = Counter(tokens_b)
    common = set(ca) & set(cb)
    numerator = sum(ca[t] * cb[t] for t in common)
    denom_a = math.sqrt(sum(v * v for v in ca.values()))
    denom_b = math.sqrt(sum(v * v for v in cb.values()))
    if denom_a == 0 or denom_b == 0:
        return 0.0
    return numerator / (denom_a * denom_b)


def build_campaign_text(campaign) -> str:
    return " ".join(
        [
            campaign.product_name,
            campaign.ad_goal,
            campaign.target_audience,
            campaign.product_category,
            campaign.preferred_platform,
            campaign.required_conditions,
            campaign.detail_brief,
        ]
    )


def build_influencer_text(influencer) -> str:
    return " ".join(
        [
            influencer.name,
            influencer.handle,
            influencer.platform.value if hasattr(influencer.platform, "value") else str(influencer.platform),
            influencer.category,
            influencer.audience_gender or "",
            influencer.audience_age or "",
            influencer.location or "",
            influencer.strengths,
            influencer.recent_content_summary,
            influencer.embedding_text or "",
        ]
    )
