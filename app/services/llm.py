import os
from textwrap import dedent

from dotenv import load_dotenv

load_dotenv()


def _call_openai(system: str, user: str) -> str | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return None


def summarize_strengths(raw_text: str, fallback_context: str = "") -> str:
    system = "너는 인플루언서 콘텐츠 분석가다. 과장 없이 광고주가 판단하기 좋은 특장점을 한국어 bullet로 요약한다."
    user = f"""
    아래 크롤링 텍스트에서 인플루언서의 콘텐츠 특장점, 주요 카테고리, 톤앤매너, 광고 적합 포인트를 5개 이내로 정리해줘.

    배경 정보: {fallback_context}
    크롤링 텍스트:
    {raw_text[:8000]}
    """
    result = _call_openai(system, user)
    if result:
        return result

    compact = " ".join((raw_text or fallback_context).split())[:600]
    if not compact:
        return "- 공개 콘텐츠 정보가 부족합니다. 직접 강점/최근 콘텐츠 요약을 입력하거나 프로필 URL을 등록해 주세요."
    return dedent(
        f"""
        - 최근 공개 텍스트 기준 핵심 키워드와 톤이 명확합니다.
        - 제품 메시지를 자연스러운 후기형 콘텐츠로 녹이기 좋습니다.
        - 분석 근거 일부: {compact}
        """
    ).strip()


def explain_match(campaign, influencer, score: float, similarity: float) -> str:
    system = "너는 광고 캠페인 매칭 매니저다. 광고주가 납득할 수 있게 간결한 한국어로 이유를 쓴다."
    user = f"""
    캠페인:
    - 제품: {campaign.product_name}
    - 목표: {campaign.ad_goal}
    - 타깃: {campaign.target_audience}
    - 카테고리: {campaign.product_category}
    - 조건: {campaign.required_conditions}

    인플루언서:
    - 이름: {influencer.name} ({influencer.handle})
    - 플랫폼/카테고리: {influencer.platform}/{influencer.category}
    - 팔로워: {influencer.follower_count}, 참여율: {influencer.engagement_rate}, 평균조회: {influencer.avg_views}
    - 강점: {influencer.strengths}
    - 최근 콘텐츠: {influencer.recent_content_summary}

    매칭 점수: {score:.1f}, 의미 유사도: {similarity:.2f}
    왜 이 제품에 잘 맞는지 3문장 이내로 정리해줘.
    """
    result = _call_openai(system, user)
    if result:
        return result

    return (
        f"{influencer.name}은(는) {influencer.category} 분야 콘텐츠와 캠페인 요구사항의 키워드 유사도가 높습니다. "
        f"참여율 {influencer.engagement_rate:.1f}%와 평균 조회수 {influencer.avg_views:,}를 바탕으로 도달과 반응을 함께 기대할 수 있습니다. "
        f"강점({influencer.strengths[:120]})이 제품 메시지와 자연스럽게 연결됩니다."
    )


def generate_assets(campaign, influencer) -> tuple[str, str]:
    system = "너는 브랜드 마케터이자 광고 대본 작가다. 실무에 바로 쓸 수 있는 한국어 제안서와 대본을 작성한다."
    user = f"""
    광고 캠페인과 선택된 인플루언서 정보를 합쳐 최종 광고 제안서와 인플루언서 참고용 대본을 작성해줘.

    [캠페인]
    제품명: {campaign.product_name}
    광고 목표: {campaign.ad_goal}
    타깃: {campaign.target_audience}
    카테고리: {campaign.product_category}
    예산/조건: {campaign.budget} / {campaign.required_conditions}
    상세 브리프: {campaign.detail_brief}

    [인플루언서]
    이름: {influencer.name} ({influencer.handle})
    플랫폼: {influencer.platform}
    강점: {influencer.strengths}
    최근 콘텐츠: {influencer.recent_content_summary}

    형식:
    ## 제안서
    - 캠페인 컨셉
    - 선정 이유
    - 콘텐츠 구성안
    - KPI 제안
    - 주의사항

    ## 대본
    30~60초 숏폼/릴스 기준으로 장면별 대본을 작성해줘.
    """
    result = _call_openai(system, user)
    if result:
        if "## 대본" in result:
            proposal, script = result.split("## 대본", 1)
            return proposal.strip(), "## 대본" + script.strip()
        return result.strip(), "대본 섹션을 분리하지 못했습니다. 제안서 내용을 참고해 대본을 보완해 주세요."

    proposal = dedent(
        f"""
        ## 제안서
        - 캠페인 컨셉: {campaign.product_name}을(를) {campaign.target_audience or '핵심 타깃'}에게 실제 사용 경험 중심으로 소개합니다.
        - 선정 이유: {influencer.name}은(는) {influencer.category} 카테고리와 맞고, {influencer.strengths[:180]} 특성이 있습니다.
        - 콘텐츠 구성안: 문제 제기 → 제품 사용 장면 → 체감 포인트 → 구매/방문 CTA 순서로 구성합니다.
        - KPI 제안: 조회수, 저장/공유, 댓글 반응, 링크 클릭 또는 쿠폰 사용량을 추적합니다.
        - 주의사항: 과장 표현과 효능 단정 표현을 피하고 광고 표기를 명확히 합니다.
        """
    ).strip()
    script = dedent(
        f"""
        ## 대본
        1. 오프닝: "요즘 {campaign.product_category or '이 분야'}에서 제가 실제로 써보고 괜찮았던 {campaign.product_name}을 소개해요."
        2. 문제 제기: 타깃이 공감할 만한 불편함을 짧게 언급합니다.
        3. 사용 장면: 제품을 직접 사용하는 컷과 핵심 장점을 2~3개 보여줍니다.
        4. 후기: "제가 좋았던 점은 자연스럽게 일상에 들어온다는 점이에요."
        5. CTA: "궁금하면 상세 페이지에서 확인해 보세요."
        """
    ).strip()
    return proposal, script
