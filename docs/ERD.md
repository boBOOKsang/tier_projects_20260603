# Influencer Ad Matcher ERD

현재 SQLite/SQLAlchemy 모델 기준 ERD입니다.

## ERD Diagram

```mermaid
erDiagram
    INFLUENCERS ||--o{ CRAWL_SNAPSHOTS : "has crawl history"
    INFLUENCERS ||--o{ RECOMMENDATIONS : "is recommended"
    INFLUENCERS ||--o{ GENERATED_ASSETS : "has generated assets"
    INFLUENCERS ||--o{ CAMPAIGNS : "selected by"
    CAMPAIGNS ||--o{ RECOMMENDATIONS : "has recommendations"
    CAMPAIGNS ||--o{ GENERATED_ASSETS : "has generated assets"

    INFLUENCERS {
        INTEGER id PK
        VARCHAR name
        VARCHAR handle
        ENUM platform
        VARCHAR profile_url
        VARCHAR image_url
        VARCHAR category
        INTEGER follower_count
        FLOAT engagement_rate
        INTEGER avg_views
        VARCHAR audience_gender
        VARCHAR audience_age
        VARCHAR location
        TEXT strengths
        TEXT recent_content_summary
        TEXT embedding_text
        DATETIME last_crawled_at
        DATETIME created_at
        DATETIME updated_at
    }

    CRAWL_SNAPSHOTS {
        INTEGER id PK
        INTEGER influencer_id FK
        VARCHAR source_url
        TEXT raw_text
        TEXT extracted_strengths
        DATETIME created_at
    }

    CAMPAIGNS {
        INTEGER id PK
        VARCHAR product_name
        TEXT ad_goal
        VARCHAR target_audience
        VARCHAR product_category
        VARCHAR budget
        VARCHAR preferred_platform
        TEXT required_conditions
        TEXT detail_brief
        INTEGER selected_influencer_id FK
        ENUM status
        DATETIME created_at
        DATETIME updated_at
    }

    RECOMMENDATIONS {
        INTEGER id PK
        INTEGER campaign_id FK
        INTEGER influencer_id FK
        FLOAT score
        VARCHAR grade
        TEXT reasons
        DATETIME created_at
    }

    GENERATED_ASSETS {
        INTEGER id PK
        INTEGER campaign_id FK
        INTEGER influencer_id FK
        TEXT proposal
        TEXT script
        DATETIME created_at
    }
```

## 테이블별 역할

| 테이블 | 역할 |
| --- | --- |
| `influencers` | 인플루언서 기본 정보, 프로필 이미지, 최신 특장점, 매칭용 텍스트 저장 |
| `crawl_snapshots` | 인플루언서별 크롤링 원문과 추출 특장점 이력 저장 |
| `campaigns` | 광고 캠페인 입력값, 상세 브리프, 선택된 인플루언서, 진행 상태 저장 |
| `recommendations` | 캠페인별 추천 인플루언서, 점수, 등급, 추천 이유 저장 |
| `generated_assets` | 선택된 인플루언서 기준으로 생성된 제안서와 대본 저장 |

## 관계 정리

| 관계 | 설명 |
| --- | --- |
| `influencers.id` → `crawl_snapshots.influencer_id` | 한 인플루언서는 여러 크롤링 스냅샷을 가질 수 있습니다. |
| `campaigns.selected_influencer_id` → `influencers.id` | 한 캠페인은 최종 선택된 인플루언서 1명을 가질 수 있습니다. |
| `campaigns.id` → `recommendations.campaign_id` | 한 캠페인은 여러 추천 결과를 가질 수 있습니다. |
| `influencers.id` → `recommendations.influencer_id` | 한 인플루언서는 여러 캠페인에서 추천될 수 있습니다. |
| `campaigns.id` → `generated_assets.campaign_id` | 한 캠페인은 여러 생성 결과물을 가질 수 있습니다. |
| `influencers.id` → `generated_assets.influencer_id` | 한 인플루언서는 여러 생성 결과물에 연결될 수 있습니다. |

## 상태값

### `platform`

- `instagram`
- `youtube`
- `tiktok`
- `blog`
- `other`

### `campaigns.status`

- `draft`: 캠페인 생성 직후
- `recommended`: 추천 생성 완료
- `selected`: 인플루언서 선택 완료
- `generated`: 제안서/대본 생성 완료
