const form = document.querySelector("#search-form");
const sourceSelect = document.querySelector("#source-select");
const keywordInput = document.querySelector("#keyword-input");
const limitSelect = document.querySelector("#limit-select");
const resultCount = document.querySelector("#result-count");
const statusText = document.querySelector("#status-text");
const noticeList = document.querySelector("#notice-list");
const template = document.querySelector("#notice-template");
const downloadButton = document.querySelector("#download-button");
const prevPageButton = document.querySelector("#prev-page");
const nextPageButton = document.querySelector("#next-page");
const pageStatus = document.querySelector("#page-status");

let currentPage = 1;
let totalPages = 1;

async function loadSources() {
  const sources = await getJson("/sources");
  sourceSelect.innerHTML = "";

  const allOption = document.createElement("option");
  allOption.value = "";
  allOption.textContent = "전체";
  sourceSelect.append(allOption);

  sources.forEach((source) => {
    const option = document.createElement("option");
    option.value = source.id;
    option.textContent = source.name;
    sourceSelect.append(option);
  });

  if (sources.length === 1) {
    sourceSelect.value = sources[0].id;
  }
}

async function searchNotices() {
  setLoading(true);
  const params = new URLSearchParams();
  if (sourceSelect.value) params.set("source", sourceSelect.value);
  if (keywordInput.value.trim()) params.set("keyword", keywordInput.value.trim());
  params.set("recruitment_only", "true");
  params.set("page", String(currentPage));
  params.set("per_page", limitSelect.value);

  try {
    const result = await getJson(`/notices?${params.toString()}`);
    renderNotices(result.items);
    resultCount.textContent = String(result.total);
    totalPages = result.total_pages;
    currentPage = result.page;
    renderPagination();
    statusText.textContent = result.total
      ? "전체 결과를 페이지로 나눠 보여주고 있습니다."
      : "조건에 맞는 공고가 없습니다.";
  } catch (error) {
    noticeList.innerHTML = "";
    resultCount.textContent = "0";
    totalPages = 1;
    currentPage = 1;
    renderPagination();
    statusText.textContent = error.message;
  } finally {
    setLoading(false);
  }
}

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`요청 실패: ${response.status}`);
  }
  return response.json();
}

function renderNotices(notices) {
  noticeList.innerHTML = "";

  if (!notices.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "검색어를 바꾸거나 소스를 전체로 넓혀보세요.";
    noticeList.append(empty);
    return;
  }

  notices.forEach((notice) => {
    const card = template.content.cloneNode(true);
    card.querySelector(".source-name").textContent = notice.source_name;
    card.querySelector("h2").textContent = notice.title;
    card.querySelector(".summary").textContent = notice.summary || "요약 정보가 없습니다.";

    const deadline = card.querySelector(".deadline");
    deadline.textContent = notice.deadline ? `마감 ${notice.deadline}` : "마감일 미확인";
    if (isDeadlineSoon(notice.deadline)) {
      deadline.classList.add("is-soon");
    }

    const tags = card.querySelector(".tags");
    notice.tags.forEach((tag) => {
      const tagElement = document.createElement("span");
      tagElement.className = "tag";
      tagElement.textContent = tag;
      tags.append(tagElement);
    });

    const link = card.querySelector(".open-link");
    link.href = notice.url;
    noticeList.append(card);
  });
}

function setLoading(isLoading) {
  form.querySelector("button").disabled = isLoading;
  downloadButton.disabled = isLoading;
  prevPageButton.disabled = isLoading || currentPage <= 1;
  nextPageButton.disabled = isLoading || currentPage >= totalPages;
  statusText.textContent = isLoading ? "공고를 불러오는 중입니다." : statusText.textContent;
}

function renderPagination() {
  pageStatus.textContent = `${currentPage} / ${totalPages}`;
  prevPageButton.disabled = currentPage <= 1;
  nextPageButton.disabled = currentPage >= totalPages;
}

function isDeadlineSoon(deadline) {
  if (!deadline) return false;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const target = new Date(`${deadline}T00:00:00`);
  const diffDays = (target - today) / 86400000;
  return diffDays >= 0 && diffDays <= 7;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  currentPage = 1;
  searchNotices();
});

limitSelect.addEventListener("change", () => {
  currentPage = 1;
  searchNotices();
});

prevPageButton.addEventListener("click", () => {
  if (currentPage <= 1) return;
  currentPage -= 1;
  searchNotices();
});

nextPageButton.addEventListener("click", () => {
  if (currentPage >= totalPages) return;
  currentPage += 1;
  searchNotices();
});

downloadButton.addEventListener("click", () => {
  const params = new URLSearchParams();
  if (sourceSelect.value) params.set("source", sourceSelect.value);
  if (keywordInput.value.trim()) params.set("keyword", keywordInput.value.trim());
  params.set("recruitment_only", "true");
  window.location.href = `/notices.xlsx?${params.toString()}`;
});

loadSources()
  .then(searchNotices)
  .catch((error) => {
    statusText.textContent = error.message;
  });
