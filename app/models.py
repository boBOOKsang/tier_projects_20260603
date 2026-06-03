from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Platform(str, Enum):
    instagram = "instagram"
    youtube = "youtube"
    tiktok = "tiktok"
    blog = "blog"
    other = "other"


class CampaignStatus(str, Enum):
    draft = "draft"
    recommended = "recommended"
    selected = "selected"
    generated = "generated"


class Influencer(Base):
    __tablename__ = "influencers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    handle: Mapped[str] = mapped_column(String(100), index=True)
    platform: Mapped[Platform] = mapped_column(SqlEnum(Platform), default=Platform.other)
    profile_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="lifestyle", index=True)
    follower_count: Mapped[int] = mapped_column(Integer, default=0)
    engagement_rate: Mapped[float] = mapped_column(Float, default=0.0)
    avg_views: Mapped[int] = mapped_column(Integer, default=0)
    audience_gender: Mapped[str | None] = mapped_column(String(50), nullable=True)
    audience_age: Mapped[str | None] = mapped_column(String(50), nullable=True)
    location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    strengths: Mapped[str] = mapped_column(Text, default="")
    recent_content_summary: Mapped[str] = mapped_column(Text, default="")
    embedding_text: Mapped[str] = mapped_column(Text, default="")
    last_crawled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    crawl_snapshots: Mapped[list["CrawlSnapshot"]] = relationship(back_populates="influencer", cascade="all, delete-orphan")


class CrawlSnapshot(Base):
    __tablename__ = "crawl_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    influencer_id: Mapped[int] = mapped_column(ForeignKey("influencers.id"), index=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, default="")
    extracted_strengths: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    influencer: Mapped[Influencer] = relationship(back_populates="crawl_snapshots")


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_name: Mapped[str] = mapped_column(String(200))
    ad_goal: Mapped[str] = mapped_column(Text)
    target_audience: Mapped[str] = mapped_column(String(300), default="")
    product_category: Mapped[str] = mapped_column(String(100), default="")
    budget: Mapped[str] = mapped_column(String(100), default="")
    preferred_platform: Mapped[str] = mapped_column(String(100), default="")
    required_conditions: Mapped[str] = mapped_column(Text, default="")
    detail_brief: Mapped[str] = mapped_column(Text, default="")
    selected_influencer_id: Mapped[int | None] = mapped_column(ForeignKey("influencers.id"), nullable=True)
    status: Mapped[CampaignStatus] = mapped_column(SqlEnum(CampaignStatus), default=CampaignStatus.draft)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    influencer_id: Mapped[int] = mapped_column(ForeignKey("influencers.id"), index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    grade: Mapped[str] = mapped_column(String(10), default="C")
    reasons: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class GeneratedAsset(Base):
    __tablename__ = "generated_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    influencer_id: Mapped[int] = mapped_column(ForeignKey("influencers.id"), index=True)
    proposal: Mapped[str] = mapped_column(Text, default="")
    script: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
