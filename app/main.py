from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import Base, engine, get_db
from app.seed import seed_db
from app.services.crawler import crawl_influencer, is_stale
from app.services.llm import generate_assets
from app.services.scoring import create_recommendations

Base.metadata.create_all(bind=engine)


def ensure_sqlite_schema() -> None:
    """Keep local SQLite DB compatible with small MVP schema changes."""
    inspector = inspect(engine)
    if "influencers" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("influencers")}
    if "image_url" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE influencers ADD COLUMN image_url VARCHAR(500)"))


ensure_sqlite_schema()

app = FastAPI(title="Influencer Ad Matcher", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.on_event("startup")
def startup_seed() -> None:
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        seed_db(db)
    finally:
        db.close()


@app.get("/")
def index():
    return FileResponse("app/static/index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/influencers", response_model=list[schemas.InfluencerOut])
def list_influencers(db: Session = Depends(get_db)):
    return db.query(models.Influencer).order_by(models.Influencer.id).all()


@app.post("/api/influencers", response_model=schemas.InfluencerOut)
def create_influencer(payload: schemas.InfluencerCreate, db: Session = Depends(get_db)):
    influencer = models.Influencer(**payload.model_dump())
    influencer.embedding_text = " ".join(
        [
            influencer.category,
            influencer.strengths,
            influencer.recent_content_summary,
            influencer.audience_gender or "",
            influencer.audience_age or "",
        ]
    )
    db.add(influencer)
    db.commit()
    db.refresh(influencer)
    return influencer


@app.post("/api/influencers/{influencer_id}/crawl", response_model=schemas.InfluencerOut)
def crawl(influencer_id: int, payload: schemas.CrawlRequest, db: Session = Depends(get_db)):
    influencer = db.get(models.Influencer, influencer_id)
    if not influencer:
        raise HTTPException(status_code=404, detail="Influencer not found")
    return crawl_influencer(db, influencer, payload.url, payload.force)


@app.post("/api/campaigns", response_model=schemas.CampaignOut)
def create_campaign(payload: schemas.CampaignCreate, db: Session = Depends(get_db)):
    campaign = models.Campaign(**payload.model_dump())
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@app.get("/api/campaigns", response_model=list[schemas.CampaignOut])
def list_campaigns(db: Session = Depends(get_db)):
    return db.query(models.Campaign).order_by(models.Campaign.id.desc()).all()


@app.get("/api/campaigns/{campaign_id}", response_model=schemas.CampaignOut)
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    campaign = db.get(models.Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@app.post("/api/campaigns/{campaign_id}/recommend", response_model=list[schemas.RecommendationOut])
def recommend(campaign_id: int, payload: schemas.RecommendRequest, db: Session = Depends(get_db)):
    campaign = db.get(models.Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    influencers = db.query(models.Influencer).all()
    for influencer in influencers:
        if is_stale(influencer, payload.refresh_stale_days):
            crawl_influencer(db, influencer, force=False)

    recommendations = create_recommendations(db, campaign, payload.top_k)
    response = []
    for rec in recommendations:
        influencer = db.get(models.Influencer, rec.influencer_id)
        if influencer:
            response.append(
                schemas.RecommendationOut(
                    influencer=influencer,
                    score=rec.score,
                    grade=rec.grade,
                    reasons=rec.reasons,
                )
            )
    return response


@app.post("/api/campaigns/{campaign_id}/select", response_model=schemas.CampaignOut)
def select_influencer(campaign_id: int, payload: schemas.SelectInfluencerRequest, db: Session = Depends(get_db)):
    campaign = db.get(models.Campaign, campaign_id)
    influencer = db.get(models.Influencer, payload.influencer_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if not influencer:
        raise HTTPException(status_code=404, detail="Influencer not found")

    campaign.selected_influencer_id = influencer.id
    campaign.status = models.CampaignStatus.selected
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@app.post("/api/campaigns/{campaign_id}/brief", response_model=schemas.CampaignOut)
def update_detail_brief(campaign_id: int, payload: schemas.DetailBriefRequest, db: Session = Depends(get_db)):
    campaign = db.get(models.Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    campaign.detail_brief = payload.detail_brief
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@app.post("/api/campaigns/{campaign_id}/generate", response_model=schemas.GeneratedAssetOut)
def generate(campaign_id: int, db: Session = Depends(get_db)):
    campaign = db.get(models.Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if not campaign.selected_influencer_id:
        raise HTTPException(status_code=400, detail="Select influencer first")

    influencer = db.get(models.Influencer, campaign.selected_influencer_id)
    if not influencer:
        raise HTTPException(status_code=404, detail="Selected influencer not found")

    proposal, script = generate_assets(campaign, influencer)
    asset = models.GeneratedAsset(
        campaign_id=campaign.id,
        influencer_id=influencer.id,
        proposal=proposal,
        script=script,
    )
    campaign.status = models.CampaignStatus.generated
    db.add(asset)
    db.add(campaign)
    db.commit()
    db.refresh(asset)
    return asset


@app.get("/api/campaigns/{campaign_id}/assets", response_model=list[schemas.GeneratedAssetOut])
def list_assets(campaign_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.GeneratedAsset)
        .filter(models.GeneratedAsset.campaign_id == campaign_id)
        .order_by(models.GeneratedAsset.id.desc())
        .all()
    )
