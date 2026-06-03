from datetime import datetime

from pydantic import BaseModel, Field

from app.models import Platform


class InfluencerBase(BaseModel):
    name: str
    handle: str
    platform: Platform = Platform.other
    profile_url: str | None = None
    image_url: str | None = None
    category: str = "lifestyle"
    follower_count: int = 0
    engagement_rate: float = 0.0
    avg_views: int = 0
    audience_gender: str | None = None
    audience_age: str | None = None
    location: str | None = None
    strengths: str = ""
    recent_content_summary: str = ""


class InfluencerCreate(InfluencerBase):
    pass


class InfluencerOut(InfluencerBase):
    id: int
    last_crawled_at: datetime | None = None

    class Config:
        from_attributes = True


class CrawlRequest(BaseModel):
    url: str | None = None
    force: bool = False


class CampaignCreate(BaseModel):
    product_name: str = Field(..., examples=["비건 수분 크림"])
    ad_goal: str = Field(..., examples=["20대 여성에게 자연스러운 사용 후기를 확산하고 구매 전환을 만들고 싶다"])
    target_audience: str = ""
    product_category: str = ""
    budget: str = ""
    preferred_platform: str = ""
    required_conditions: str = ""


class CampaignOut(CampaignCreate):
    id: int
    detail_brief: str = ""
    selected_influencer_id: int | None = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class RecommendRequest(BaseModel):
    top_k: int = 5
    refresh_stale_days: int = 7


class RecommendationOut(BaseModel):
    influencer: InfluencerOut
    score: float
    grade: str
    reasons: str


class SelectInfluencerRequest(BaseModel):
    influencer_id: int


class DetailBriefRequest(BaseModel):
    detail_brief: str


class GeneratedAssetOut(BaseModel):
    id: int
    campaign_id: int
    influencer_id: int
    proposal: str
    script: str
    created_at: datetime

    class Config:
        from_attributes = True
