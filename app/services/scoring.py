from sqlalchemy.orm import Session

from app import models
from app.services import llm
from app.services.vector import build_campaign_text, build_influencer_text, cosine_similarity


def grade(score: float) -> str:
    if score >= 85:
        return "S"
    if score >= 72:
        return "A"
    if score >= 58:
        return "B"
    if score >= 45:
        return "C"
    return "D"


def normalize(value: float, max_value: float) -> float:
    if max_value <= 0:
        return 0.0
    return min(value / max_value, 1.0)


def score_influencer(campaign: models.Campaign, influencer: models.Influencer, max_followers: int, max_views: int) -> tuple[float, float, str]:
    campaign_text = build_campaign_text(campaign)
    influencer_text = build_influencer_text(influencer)
    similarity = cosine_similarity(campaign_text, influencer_text)

    category_bonus = 1.0 if campaign.product_category and campaign.product_category.lower() in influencer.category.lower() else 0.0
    platform_bonus = 1.0 if campaign.preferred_platform and campaign.preferred_platform.lower() in str(influencer.platform.value).lower() else 0.0
    follower_score = normalize(influencer.follower_count, max_followers)
    view_score = normalize(influencer.avg_views, max_views)
    engagement_score = min(influencer.engagement_rate / 10.0, 1.0)

    score = (
        similarity * 42
        + category_bonus * 12
        + platform_bonus * 8
        + follower_score * 12
        + view_score * 11
        + engagement_score * 15
    )
    score = round(min(score, 100.0), 1)
    reasons = llm.explain_match(campaign, influencer, score, similarity)
    return score, similarity, reasons


def create_recommendations(db: Session, campaign: models.Campaign, top_k: int = 5) -> list[models.Recommendation]:
    db.query(models.Recommendation).filter(models.Recommendation.campaign_id == campaign.id).delete()

    influencers = db.query(models.Influencer).all()
    if not influencers:
        return []

    max_followers = max(i.follower_count for i in influencers) or 1
    max_views = max(i.avg_views for i in influencers) or 1

    scored: list[models.Recommendation] = []
    for influencer in influencers:
        score, _, reasons = score_influencer(campaign, influencer, max_followers, max_views)
        recommendation = models.Recommendation(
            campaign_id=campaign.id,
            influencer_id=influencer.id,
            score=score,
            grade=grade(score),
            reasons=reasons,
        )
        scored.append(recommendation)

    scored.sort(key=lambda item: item.score, reverse=True)
    selected = scored[:top_k]
    db.add_all(selected)
    campaign.status = models.CampaignStatus.recommended
    db.add(campaign)
    db.commit()
    return selected
