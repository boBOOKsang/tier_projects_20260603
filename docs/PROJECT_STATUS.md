# Influencer Ad Matcher MVP 프로젝트 현황 문서

작성일: 2026-06-03  
현재 단계: 로컬 실행 가능한 MVP 0.1.0

## 1. 프로젝트 개요

광고주가 광고 내용을 입력하면 인플루언서 DB와 크롤링/요약된 특장점을 기반으로 적합한 인플루언서를 추천하고, 선택된 인플루언서에 맞춘 광고 제안서와 대본을 생성하는 MVP입니다.

- Backend: FastAPI
- DB: SQLite + SQLAlchemy
- Frontend: Vanilla HTML/CSS/JS
- Crawling: requests + BeautifulSoup
- LLM: OpenAI API 선택 연동, 키가 없으면 fallback 생성
- Matching: 자체 토큰 기반 cosine similarity + 휴리스틱 점수

## 2. 전체 사용자 플로우

1. 광고주가 제품명, 광고 목표, 타깃, 카테고리, 예산, 플랫폼, 필수 조건을 입력합니다.
2. 시스템이 캠페인을 DB에 저장합니다.
3. 추천 요청 시 등록된 인플루언서 데이터를 조회합니다.
4. 인플루언서 데이터가 오래되었으면 크롤링/요약으로 특장점 캐시를 갱신합니다.
5. 캠페인 내용과 인플루언서 특장점을 기반으로 점수와 등급을 계산합니다.
6. 추천 인플루언서 목록, 프로필 사진, 추천 이유, 특장점을 프론트에 표시합니다.
7. 광고주가 원하는 인플루언서를 선택합니다.
8. 광고 상세 브리프를 입력합니다.
9. 선택된 인플루언서 특장점과 광고 상세 내용을 합쳐 제안서와 대본을 생성합니다.
10. 생성 결과를 프론트에 표시합니다.

## 3. 폴더 및 파일 구조

| 경로 | 역할 |
| --- | --- |
| `README.md` | 실행 방법, 주요 API, DB 저장 전략 요약 |
| `docs/ERD.md` | 현재 DB 구조 ERD Mermaid 다이어그램 및 관계 설명 |
| `requirements.txt` | Python 의존성 |
| `.gitignore` | 캐시/가상환경/DB 파일 제외 |
| `app/main.py` | FastAPI 앱, 라우트/API 정의, MVP용 SQLite 스키마 보정 |
| `app/database.py` | SQLite 연결 및 Session 설정 |
| `app/models.py` | SQLAlchemy DB 모델 |
| `app/schemas.py` | Pydantic 요청/응답 스키마 |
| `app/seed.py` | 샘플 인플루언서 초기 데이터 |
| `app/services/crawler.py` | 크롤링, 특장점 갱신, 스냅샷 저장 |
| `app/services/llm.py` | OpenAI 연동 및 fallback 텍스트 생성 |
| `app/services/scoring.py` | 추천 점수/등급 계산 |
| `app/services/vector.py` | 토큰화 및 cosine similarity 계산 |
| `app/static/index.html` | 웹 UI |
| `app/static/style.css` | 웹 스타일 |
| `app/static/app.js` | 프론트 API 호출 및 화면 갱신 |
| `data/app.db` | 런타임 생성 SQLite DB, Git 제외 대상 |

## 4. 기능별 구현 현황

### 4.1 광고 내용 입력

- 상태: 구현 완료
- API: `POST /api/campaigns`
- 관련 파일: `app/static/index.html`, `app/static/app.js`, `app/main.py`, `app/schemas.py`, `app/models.py`
- 저장 위치: `campaigns`

입력 필드는 `product_name`, `ad_goal`, `target_audience`, `product_category`, `budget`, `preferred_platform`, `required_conditions`입니다. 테스트 기간에는 빠른 확인을 위해 각 입력란에 기본 샘플 텍스트가 미리 들어가 있습니다. 프론트에서는 캠페인 생성 후 바로 추천 API를 호출합니다.

### 4.2 인플루언서 특장점 크롤링

- 상태: 기본 구현 완료
- API: `POST /api/influencers/{influencer_id}/crawl`
- 관련 파일: `app/services/crawler.py`, `app/services/llm.py`, `app/main.py`
- 저장 위치: `influencers`, `crawl_snapshots`

`profile_url` 또는 요청 URL을 기준으로 공개 HTML을 가져오고, BeautifulSoup으로 텍스트를 추출합니다. 추출된 텍스트는 LLM 또는 fallback 로직으로 특장점 요약에 사용됩니다.

주의: Instagram, TikTok, YouTube 등은 일반 HTML 크롤링이 제한될 수 있으므로 실서비스에서는 공식 API 또는 합법적인 데이터 제공 업체 연동이 필요합니다.

### 4.3 크롤링 데이터 저장/캐싱

- 상태: 구현 완료
- 관련 파일: `app/models.py`, `app/services/crawler.py`
- 저장 위치: `influencers`, `crawl_snapshots`

저장 전략은 최신 요약은 `influencers.strengths`에 두고, 원문과 추출 결과는 `crawl_snapshots`에 스냅샷으로 남기는 방식입니다. 추천 요청 시 `last_crawled_at`을 기준으로 오래된 데이터만 재수집합니다. 기본 stale 기준은 7일입니다.

### 4.4 조건별 점수/등급 산정

- 상태: 구현 완료
- API: `POST /api/campaigns/{campaign_id}/recommend`
- 관련 파일: `app/services/scoring.py`, `app/services/vector.py`
- 저장 위치: `recommendations`

점수 요소는 텍스트 유사도 42점, 카테고리 일치 12점, 플랫폼 일치 8점, 팔로워 규모 12점, 평균 조회수 11점, 참여율 15점입니다.

등급 기준은 S 85점 이상, A 72점 이상, B 58점 이상, C 45점 이상, D 45점 미만입니다.

### 4.5 벡터 유사도 기반 매칭

- 상태: MVP 수준 구현 완료
- 관련 파일: `app/services/vector.py`, `app/services/scoring.py`
- 외부 Vector DB: 미사용

현재는 정규식 토큰화와 Counter 기반 cosine similarity를 사용합니다. 캠페인 주요 필드와 인플루언서 주요 필드를 각각 하나의 텍스트로 합친 뒤 유사도를 계산합니다. 향후 OpenAI Embedding, 한국어 임베딩 모델, Chroma, FAISS, pgvector 등으로 개선할 수 있습니다.

### 4.6 LLM 기반 추천 이유 생성

- 상태: 구현 완료
- 관련 파일: `app/services/llm.py`, `app/services/scoring.py`
- 사용 함수: `explain_match`

LLM 사용 가능 시 캠페인 정보, 인플루언서 정보, 매칭 점수, 의미 유사도를 바탕으로 추천 이유를 생성합니다. `OPENAI_API_KEY`가 없거나 호출 실패 시 카테고리/참여율/조회수/강점을 조합한 fallback 추천 이유를 생성합니다.

### 4.7 인플루언서 특장점 정리

- 상태: 구현 완료
- 관련 파일: `app/services/llm.py`, `app/services/crawler.py`
- 사용 함수: `summarize_strengths`

크롤링된 raw text 또는 기존 프로필 정보를 기반으로 콘텐츠 특장점, 주요 카테고리, 톤앤매너, 광고 적합 포인트를 요약합니다. 결과는 `influencers.strengths`에 저장됩니다.

### 4.8 추천 결과 프론트 표시

- 상태: 구현 완료
- 관련 파일: `app/static/index.html`, `app/static/app.js`, `app/static/style.css`
- 사용 API: `GET /api/influencers`, `POST /api/campaigns/{id}/recommend`

프론트에는 프로필 사진, 이름, 핸들, 플랫폼, 카테고리 태그, 팔로워 수, 참여율, 평균 조회수, 특장점, 최근 콘텐츠, 추천 점수, 추천 등급, 추천 이유가 표시됩니다. 설명/특장점은 줄글 대신 항목 리스트와 통계 카드로 정리되어 가독성을 높였습니다.

### 4.9 인플루언서 선택

- 상태: 구현 완료
- API: `POST /api/campaigns/{campaign_id}/select`
- 관련 파일: `app/main.py`, `app/static/app.js`
- 저장 위치: `campaigns.selected_influencer_id`

추천 카드의 선택 버튼을 누르면 캠페인의 `selected_influencer_id`가 갱신되고 상태값이 `selected`로 변경됩니다.

### 4.10 광고 상세 브리프 입력

- 상태: 구현 완료
- API: `POST /api/campaigns/{campaign_id}/brief`
- 관련 파일: `app/main.py`, `app/static/app.js`
- 저장 위치: `campaigns.detail_brief`

상세 브리프에는 필수 멘트, 금지 표현, 업로드 일정, 영상 길이, 해시태그, CTA 문구, 제품 사용 시나리오, 브랜드 톤앤매너 등을 입력할 수 있습니다.

### 4.11 최종 광고 제안서/대본 생성

- 상태: 구현 완료
- API: `POST /api/campaigns/{campaign_id}/generate`
- 관련 파일: `app/services/llm.py`, `app/main.py`
- 저장 위치: `generated_assets`

선택된 인플루언서와 캠페인 상세 브리프를 합쳐 제안서와 대본을 생성합니다. LLM 키가 없거나 호출 실패 시 기본 템플릿 기반 fallback 결과를 생성합니다.

### 4.12 생성 결과 프론트 표시

- 상태: 구현 완료
- API: `POST /api/campaigns/{campaign_id}/generate`, `GET /api/campaigns/{campaign_id}/assets`
- 관련 파일: `app/static/app.js`, `app/static/index.html`

프론트에서는 생성 버튼 클릭 시 상세 브리프를 저장한 뒤 제안서/대본 생성 API를 호출하고 반환된 `proposal`, `script`를 화면에 표시합니다.

## 5. DB 모델 요약

ERD 그림과 관계 상세 설명은 [`docs/ERD.md`](./ERD.md)에 정리되어 있습니다.

| 테이블 | 목적 |
| --- | --- |
| `influencers` | 인플루언서 기본 정보, 프로필 사진 URL, 최신 특장점, 매칭용 텍스트, 크롤링 시각 저장 |
| `crawl_snapshots` | 크롤링 원문과 추출 특장점 이력 저장 |
| `campaigns` | 광고 캠페인 정보, 상세 브리프, 선택 인플루언서, 상태 저장 |
| `recommendations` | 캠페인별 추천 결과, 점수, 등급, 추천 이유 저장 |
| `generated_assets` | 생성된 제안서와 광고 대본 저장 |

## 6. API 목록

| Method | Endpoint | 기능 |
| --- | --- | --- |
| GET | `/` | 프론트 페이지 반환 |
| GET | `/health` | 서버 상태 확인 |
| GET | `/api/influencers` | 인플루언서 목록 조회 |
| POST | `/api/influencers` | 인플루언서 등록 |
| POST | `/api/influencers/{influencer_id}/crawl` | 인플루언서 크롤링/특장점 갱신 |
| POST | `/api/campaigns` | 캠페인 생성 |
| GET | `/api/campaigns` | 캠페인 목록 조회 |
| GET | `/api/campaigns/{campaign_id}` | 캠페인 단건 조회 |
| POST | `/api/campaigns/{campaign_id}/recommend` | 인플루언서 추천 생성 |
| POST | `/api/campaigns/{campaign_id}/select` | 인플루언서 선택 |
| POST | `/api/campaigns/{campaign_id}/brief` | 상세 브리프 저장 |
| POST | `/api/campaigns/{campaign_id}/generate` | 제안서/대본 생성 |
| GET | `/api/campaigns/{campaign_id}/assets` | 생성 결과 목록 조회 |

## 7. 샘플 데이터

초기 실행 시 `app/seed.py`에서 샘플 인플루언서 5명을 등록합니다.

| 이름 | 플랫폼 | 카테고리 | 사진 |
| --- | --- | --- | --- |
| 민지의 그린로그 | Instagram | beauty, lifestyle, vegan skincare | Unsplash 프로필 이미지 |
| 헬시준 | YouTube | fitness, health, food, supplement | Unsplash 프로필 이미지 |
| 혜나의 집꾸미기 | Instagram | home, living, interior, lifestyle | Unsplash 프로필 이미지 |
| 테크노마드 태오 | YouTube | tech, gadget, productivity app | Unsplash 프로필 이미지 |
| 맛집다이어리 소라 | TikTok | food, cafe, local restaurant, dessert | Unsplash 프로필 이미지 |

## 8. 실행 방법

1. 가상환경 생성: `python3 -m venv .venv`
2. 가상환경 활성화: `source .venv/bin/activate`
3. 의존성 설치: `pip install -r requirements.txt`
4. 서버 실행: `uvicorn app.main:app --reload`
5. 브라우저 접속: `http://127.0.0.1:8000`

OpenAI 연동을 사용하려면 `.env`에 `OPENAI_API_KEY`와 `OPENAI_MODEL`을 설정합니다.

## 9. 현재 한계 및 개선 방향

| 영역 | 현재 한계 | 개선 방향 |
| --- | --- | --- |
| 크롤링 | 일반 HTML 기반이라 SNS 크롤링 제한 가능 | 공식 API 또는 데이터 업체 연동 |
| 추천 점수 | 휴리스틱 기반 | 실제 성과 데이터, 단가, 브랜드 세이프티 반영 |
| 벡터 검색 | 단순 토큰 유사도 | Embedding + Vector DB 적용 |
| 프론트 | 단일 페이지 MVP | React/Vue 등으로 상태 관리 고도화 |
| 인증 | 없음 | 광고주/관리자 로그인 추가 |
| 운영 | 로컬 실행 기준 | Docker, 배포 환경, 모니터링 추가 |
| DB 마이그레이션 | `create_all` + 간단 ALTER 보정 기반 | Alembic 도입 |
| 테스트 | 자동 테스트 없음 | pytest 기반 API/서비스 테스트 추가 |

## 10. 다음 개발 우선순위 제안

1. 인플루언서 등록/수정/삭제 UI 추가
2. 크롤링 스케줄러 추가
3. 실제 임베딩 모델과 Vector DB 연동
4. 추천 점수 산식 설정값화
5. 광고 단가, 광고 이력, 브랜드 세이프티 필드 추가
6. 캠페인별 협업 상태 관리 기능 추가
7. 생성된 제안서/대본 수정 및 버전 관리 기능 추가
8. Docker 기반 실행 환경 구성
9. API 테스트 및 서비스 로직 테스트 작성
10. 관리자/광고주 인증 기능 추가
