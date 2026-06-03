let currentCampaignId = null;
let selectedInfluencerId = null;
let influencersLoaded = false;

const DEFAULT_DETAIL_BRIEF = `필수 멘트: 끈적임 없이 촉촉한 데일리 수분 크림
필수 장면: 세안 후 제품을 바르는 장면, 메이크업 전 사용 장면
금지 표현: 피부 질환 치료, 즉각적인 미백/주름 개선 단정 표현
업로드 형태: 30~45초 릴스 1건 + 스토리 2컷
CTA: 프로필 링크 또는 상세 페이지에서 확인해 주세요.`;

const $ = (selector) => document.querySelector(selector);

function show(selector) {
  const element = $(selector);
  if (element) element.hidden = false;
}

function hide(selector) {
  const element = $(selector);
  if (element) element.hidden = true;
}

function scrollToSection(selector) {
  const element = $(selector);
  if (element) element.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || response.statusText);
  }
  return response.json();
}

function escapeHtml(text) {
  return (text || "").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function fallbackImage(name) {
  return `https://ui-avatars.com/api/?name=${encodeURIComponent(name || "Influencer")}&background=4f46e5&color=fff&size=600&bold=true`;
}

function influencerImage(item) {
  return item.image_url || fallbackImage(item.name);
}

function splitToPoints(text, maxItems = 4) {
  const normalized = (text || "")
    .replaceAll("•", "\n")
    .replace(/\s[-*]\s/g, "\n")
    .replace(/^\s*[-*]\s*/gm, "")
    .trim();

  if (!normalized) return ["등록된 설명이 부족합니다. 프로필/최근 콘텐츠 정보를 보완해 주세요."];

  const divider = normalized.includes("\n") ? /\n+/ : /\.\s+|!\s+|\?\s+/;
  return normalized
    .split(divider)
    .map((item) => item.replace(/^[-*]\s*/, "").trim())
    .filter(Boolean)
    .slice(0, maxItems);
}

function renderPointList(text, maxItems = 4) {
  return `<ul class="point-list">${splitToPoints(text, maxItems).map((point) => `<li>${escapeHtml(point)}</li>`).join("")}</ul>`;
}

function renderStats(item) {
  return `
    <div class="stats">
      <div><strong>${Number(item.follower_count || 0).toLocaleString()}</strong><span>팔로워</span></div>
      <div><strong>${item.engagement_rate || 0}%</strong><span>참여율</span></div>
      <div><strong>${Number(item.avg_views || 0).toLocaleString()}</strong><span>평균조회</span></div>
    </div>
  `;
}

function renderInfluencerCard(item, options = {}) {
  const isRecommendation = Boolean(options.recommendation);
  const grade = options.grade || "";
  const score = options.score ?? null;
  const reasons = options.reasons || "";
  const safeName = escapeHtml(item.name);
  const safeHandle = escapeHtml(item.handle);
  const safeCategory = escapeHtml(item.category);
  const image = influencerImage(item);
  const fallback = fallbackImage(item.name);

  return `
    <article class="item influencer-card ${isRecommendation ? "recommendation-card" : ""}">
      <div class="profile-image-wrap">
        <img class="profile-image" src="${image}" alt="${safeName} 프로필 사진" loading="lazy" onerror="this.onerror=null;this.src='${fallback}'" />
        <span class="platform-badge">${escapeHtml(item.platform)}</span>
      </div>

      <div class="card-head">
        <div>
          <h3>${safeName}</h3>
          <p class="muted">${safeHandle}</p>
        </div>
        ${isRecommendation ? `<span class="grade-badge">${escapeHtml(grade)}</span>` : ""}
      </div>

      <div class="tag-row">
        ${safeCategory.split(" ").filter(Boolean).slice(0, 4).map((tag) => `<span>${tag}</span>`).join("")}
      </div>

      ${renderStats(item)}

      ${isRecommendation ? `
        <div class="match-summary">
          <p class="score">매칭 점수 ${score}</p>
          <h4>추천 이유</h4>
          ${renderPointList(reasons, 3)}
        </div>
      ` : ""}

      <div class="info-section">
        <h4>특장점</h4>
        ${renderPointList(item.strengths, isRecommendation ? 4 : 3)}
      </div>

      ${item.recent_content_summary ? `
        <div class="info-section soft">
          <h4>최근 콘텐츠</h4>
          ${renderPointList(item.recent_content_summary, 3)}
        </div>
      ` : ""}

      ${isRecommendation ? `<button onclick="selectInfluencer(${item.id}, '${item.name.replaceAll("'", "")}')">이 인플루언서 픽</button>` : ""}
    </article>
  `;
}

async function loadInfluencers() {
  if (influencersLoaded) return;
  const influencers = await api("/api/influencers");
  $("#influencers").innerHTML = influencers.map((item) => renderInfluencerCard(item)).join("");
  influencersLoaded = true;
}

async function recommend(campaignId) {
  $("#recommendations").innerHTML = "추천 계산 중입니다...";
  const recommendations = await api(`/api/campaigns/${campaignId}/recommend`, {
    method: "POST",
    body: JSON.stringify({ top_k: 5, refresh_stale_days: 7 }),
  });
  $("#recommendations").innerHTML = recommendations.map(({ influencer, score, grade, reasons }) => (
    renderInfluencerCard(influencer, { recommendation: true, score, grade, reasons })
  )).join("") || "추천할 인플루언서가 없습니다.";
}

async function selectInfluencer(id, name) {
  if (!currentCampaignId) return alert("먼저 캠페인을 생성해 주세요.");
  await api(`/api/campaigns/${currentCampaignId}/select`, {
    method: "POST",
    body: JSON.stringify({ influencer_id: id }),
  });
  selectedInfluencerId = id;
  $("#campaign-info").innerHTML = `캠페인 #${currentCampaignId} · 선택된 인플루언서: <strong>${escapeHtml(name)}</strong>`;
  show("#brief-section");
  hide("#assets-section");
  $("#assets").innerHTML = "";
  scrollToSection("#brief-section");
}

$("#campaign-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const payload = Object.fromEntries(form.entries());
  const campaign = await api("/api/campaigns", { method: "POST", body: JSON.stringify(payload) });
  currentCampaignId = campaign.id;
  selectedInfluencerId = null;
  show("#recommendations-section");
  show("#influencer-db-section");
  hide("#brief-section");
  hide("#assets-section");
  $("#detail-brief").value = DEFAULT_DETAIL_BRIEF;
  $("#assets").innerHTML = "";
  $("#campaign-info").textContent = `캠페인 #${campaign.id} 생성됨. 추천 결과에서 인플루언서를 선택하세요.`;
  scrollToSection("#recommendations-section");
  await Promise.all([recommend(campaign.id), loadInfluencers()]);
});

$("#save-brief").addEventListener("click", async () => {
  if (!currentCampaignId) return alert("먼저 캠페인을 생성해 주세요.");
  await api(`/api/campaigns/${currentCampaignId}/brief`, {
    method: "POST",
    body: JSON.stringify({ detail_brief: $("#detail-brief").value }),
  });
  alert("상세 내용이 저장되었습니다.");
});

$("#generate-assets").addEventListener("click", async () => {
  if (!currentCampaignId) return alert("먼저 캠페인을 생성해 주세요.");
  if (!selectedInfluencerId) return alert("먼저 인플루언서를 선택해 주세요.");
  await api(`/api/campaigns/${currentCampaignId}/brief`, {
    method: "POST",
    body: JSON.stringify({ detail_brief: $("#detail-brief").value }),
  });
  show("#assets-section");
  $("#assets").innerHTML = "생성 중입니다...";
  scrollToSection("#assets-section");
  const asset = await api(`/api/campaigns/${currentCampaignId}/generate`, { method: "POST" });
  $("#assets").innerHTML = `
    <h3>제안서</h3>
    <pre>${escapeHtml(asset.proposal)}</pre>
    <h3>대본</h3>
    <pre>${escapeHtml(asset.script)}</pre>
  `;
});
