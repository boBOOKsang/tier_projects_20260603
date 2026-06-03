from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app import models
from app.services.llm import summarize_strengths

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; InfluencerMatcherBot/0.1; +https://example.local)"
}


def is_stale(influencer: models.Influencer, days: int = 7) -> bool:
    if not influencer.last_crawled_at:
        return True
    return influencer.last_crawled_at < datetime.utcnow() - timedelta(days=days)


def fetch_public_text(url: str) -> str:
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta_values = [meta.get("content", "") for meta in soup.find_all("meta") if meta.get("content")]
    body = soup.get_text(" ", strip=True)
    text = " ".join([title, *meta_values, body])
    return " ".join(text.split())[:12000]


def crawl_influencer(db: Session, influencer: models.Influencer, url: str | None = None, force: bool = False) -> models.Influencer:
    target_url = url or influencer.profile_url
    if not force and not is_stale(influencer):
        return influencer

    raw_text = ""
    if target_url:
        try:
            raw_text = fetch_public_text(target_url)
        except Exception as exc:
            raw_text = f"크롤링 실패: {exc}. 기존 프로필 정보로 특장점을 보완합니다."

    fallback = " ".join(
        [
            influencer.name,
            influencer.handle,
            influencer.category,
            influencer.strengths,
            influencer.recent_content_summary,
        ]
    )
    extracted = summarize_strengths(raw_text, fallback)

    influencer.strengths = extracted
    influencer.embedding_text = " ".join([fallback, raw_text[:2000], extracted])
    influencer.last_crawled_at = datetime.utcnow()

    snapshot = models.CrawlSnapshot(
        influencer_id=influencer.id,
        source_url=target_url,
        raw_text=raw_text,
        extracted_strengths=extracted,
    )
    db.add(snapshot)
    db.add(influencer)
    db.commit()
    db.refresh(influencer)
    return influencer
