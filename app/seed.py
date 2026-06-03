from sqlalchemy.orm import Session

from app import models

SEED_INFLUENCERS = [
    {
        "name": "민지의 그린로그",
        "handle": "@minji_greenlog",
        "platform": models.Platform.instagram,
        "image_url": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=600&q=80",
        "category": "beauty lifestyle vegan skincare",
        "follower_count": 82000,
        "engagement_rate": 4.8,
        "avg_views": 54000,
        "audience_gender": "female 78%",
        "audience_age": "20-34",
        "location": "Seoul",
        "strengths": "비건 뷰티, 수분 크림, 민감성 피부 루틴 리뷰에 강함. 과장 없는 Before/After와 댓글 상담 반응이 좋음.",
        "recent_content_summary": "스킨케어 루틴 릴스, 클린뷰티 제품 비교, 성분 설명 카드뉴스를 꾸준히 업로드.",
    },
    {
        "name": "헬시준",
        "handle": "@healthyjun.fit",
        "platform": models.Platform.youtube,
        "image_url": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=600&q=80",
        "category": "fitness health food supplement",
        "follower_count": 143000,
        "engagement_rate": 3.6,
        "avg_views": 98000,
        "audience_gender": "male 62%",
        "audience_age": "25-39",
        "location": "Busan",
        "strengths": "운동 루틴, 단백질 식품, 건강기능식품 설명형 콘텐츠에 강함. 신뢰감 있는 실험/리뷰 톤.",
        "recent_content_summary": "홈트 챌린지, 식단 브이로그, 단백질 간식 비교 리뷰 콘텐츠 중심.",
    },
    {
        "name": "혜나의 집꾸미기",
        "handle": "@hena.home",
        "platform": models.Platform.instagram,
        "image_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=600&q=80",
        "category": "home living interior lifestyle",
        "follower_count": 61000,
        "engagement_rate": 5.2,
        "avg_views": 47000,
        "audience_gender": "female 81%",
        "audience_age": "25-44",
        "location": "Gyeonggi",
        "strengths": "감성 홈스타일링, 수납/생활용품 실제 사용 컷, 저장을 유도하는 정보형 콘텐츠에 강함.",
        "recent_content_summary": "원룸 인테리어 팁, 주방 정리템, 계절별 집꾸미기 릴스 업로드.",
    },
    {
        "name": "테크노마드 태오",
        "handle": "@tech_nomad_taeo",
        "platform": models.Platform.youtube,
        "image_url": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=600&q=80",
        "category": "tech gadget productivity app",
        "follower_count": 205000,
        "engagement_rate": 2.9,
        "avg_views": 156000,
        "audience_gender": "male 70%",
        "audience_age": "20-39",
        "location": "Seoul",
        "strengths": "IT 기기와 생산성 앱을 쉽게 설명. 비교표, 장단점, 실사용 테스트 기반 전환 콘텐츠에 강함.",
        "recent_content_summary": "AI 앱 추천, 태블릿 비교, 재택근무 장비 세팅 콘텐츠 중심.",
    },
    {
        "name": "맛집다이어리 소라",
        "handle": "@sora_fooddiary",
        "platform": models.Platform.tiktok,
        "image_url": "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=600&q=80",
        "category": "food cafe local restaurant dessert",
        "follower_count": 118000,
        "engagement_rate": 6.1,
        "avg_views": 132000,
        "audience_gender": "female 66%",
        "audience_age": "18-29",
        "location": "Seoul",
        "strengths": "짧고 임팩트 있는 맛 표현, 지역 맛집/디저트 바이럴, 댓글 유도형 후킹에 강함.",
        "recent_content_summary": "신상 카페, 편의점 디저트, 데이트 맛집 숏폼이 높은 조회수 기록.",
    },
]


def seed_db(db: Session) -> None:
    if db.query(models.Influencer).count() > 0:
        image_by_handle = {item["handle"]: item["image_url"] for item in SEED_INFLUENCERS}
        updated = False
        for influencer in db.query(models.Influencer).all():
            if not influencer.image_url and influencer.handle in image_by_handle:
                influencer.image_url = image_by_handle[influencer.handle]
                db.add(influencer)
                updated = True
        if updated:
            db.commit()
        return

    for item in SEED_INFLUENCERS:
        influencer = models.Influencer(**item)
        influencer.embedding_text = " ".join([item["category"], item["strengths"], item["recent_content_summary"]])
        db.add(influencer)
    db.commit()
