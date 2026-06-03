# Influencer Ad Matcher MVP

광고주가 원하는 광고 내용을 입력하면 인플루언서를 추천하고, 선택한 인플루언서에 맞춘 광고 제안서/대본을 생성하는 FastAPI + SQLite MVP입니다.

## 구현된 기능

- 광고 캠페인 생성
- 인플루언서 프로필/사진/특장점 저장
- 공개 URL 기반 인플루언서 특장점 크롤링 및 SQLite 캐싱
- 크롤링 캐시 stale 정책: 기본 7일 이후 재수집
- 조건별 점수/등급 산정
- 간단한 벡터 유사도 기반 매칭
- LLM 기반 추천 이유/제안서/대본 생성
- `OPENAI_API_KEY`가 없을 때 규칙 기반 fallback 생성
- 추천 카드에 인플루언서 사진, 통계, 정리된 bullet 특장점 표시
- 테스트용 기본 입력 텍스트 제공
- 간단한 웹 프론트 제공

## 기술 스택

- Backend: FastAPI
- DB: SQLite + SQLAlchemy
- Frontend: Vanilla HTML/CSS/JS
- Crawling: requests + BeautifulSoup
- LLM: OpenAI API 선택 사용

## 실행 방법

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

브라우저에서 접속:

```bash
open http://127.0.0.1:8000
```

## OpenAI 연동 선택 사항

`.env` 파일을 만들고 아래 값을 넣으면 추천 이유/특장점/제안서/대본 생성에 LLM을 사용합니다.

```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

키가 없으면 앱은 계속 동작하며 fallback 문구를 생성합니다.

## 문서

- 프로젝트 현황: `docs/PROJECT_STATUS.md`
- ERD: `docs/ERD.md`

## 주요 API

- `GET /api/influencers` 인플루언서 목록
- `POST /api/influencers` 인플루언서 등록
- `POST /api/influencers/{id}/crawl` 프로필 URL 크롤링 및 특장점 갱신
- `POST /api/campaigns` 캠페인 생성
- `POST /api/campaigns/{id}/recommend` 추천 생성
- `POST /api/campaigns/{id}/select` 인플루언서 선택
- `POST /api/campaigns/{id}/brief` 광고 상세 브리프 저장
- `POST /api/campaigns/{id}/generate` 최종 제안서/대본 생성

## DB 저장 전략 메모

새 콘텐츠가 계속 쏟아지는 문제는 “매번 전체 크롤링” 대신 다음 방식으로 절충했습니다.

1. 인플루언서의 현재 요약 특장점은 `influencers` 테이블에 저장합니다.
2. 원문/추출 결과는 `crawl_snapshots`에 스냅샷으로 쌓습니다.
3. 추천 요청 시 `last_crawled_at`이 오래된 데이터만 갱신합니다.
4. 실서비스에서는 스케줄러를 붙여 주요 인플루언서만 주기 갱신하고, 원문은 TTL/용량 정책으로 정리하면 됩니다.

## 다음 단계 제안

- Instagram/YouTube/TikTok 공식 API 또는 합법적인 데이터 제공 업체 연동
- 팔로워 진성도, 광고 이력, 단가, 브랜드 세이프티 지표 추가
- 실제 vector DB 또는 임베딩 모델 연동
- 캠페인별 협업 상태 관리, 견적/계약/성과 리포트 기능 추가
