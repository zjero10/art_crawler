import asyncio
import re
from datetime import date
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup

from app.crawlers.base import Crawler
from app.models import Notice, Source


ART_KEYWORDS = (
    "신진작가",
    "작가공모",
    "작가 모집",
    "전시공모",
    "전시 공모",
    "레지던시",
    "창작지원",
    "지원사업",
    "공모",
)

LISTING_URLS = {
    "공모": "https://arthub.co.kr/sub04/board01_list.htm?sType1=1&sType2=2&sType3=3",
    "지원사업": "https://arthub.co.kr/sub044/board01_list.htm?sType1=1&sType2=2&sType3=3&sType4=4",
    "공공미술공모": "https://arthub.co.kr/sub066/board01_list.htm?sType1=1&sType2=2&sType3=3&sType4=4",
    "레지던시": "https://arthub.co.kr/sub06/board01_list10.htm?Sub_No=10",
}


class ArthubCrawler(Crawler):
    source = Source(
        id="arthub",
        name="아트허브",
        base_url="https://arthub.co.kr/",
        description="시각예술 전시, 작가공모, 지원사업, 레지던시 정보",
    )

    async def crawl(
        self,
        keyword: str | None = None,
        max_pages: int | None = None,
    ) -> list[Notice]:
        async with httpx.AsyncClient(
            timeout=15,
            follow_redirects=True,
            headers={
                "User-Agent": "ArtOpportunityCrawler/0.1 (+personal research project)",
            },
        ) as client:
            responses = await _fetch_pages(client, list(LISTING_URLS.items()))
            page_requests: list[tuple[str, str]] = []
            for tag, first_url, first_html in responses:
                page_count = _page_count(first_html, max_pages=max_pages)
                page_requests.extend(
                    (tag, _with_page(first_url, page))
                    for page in range(2, page_count + 1)
                )
            responses.extend(await _fetch_pages(client, page_requests))

        notices: list[Notice] = []
        seen_urls: set[str] = set()
        for default_tag, url, html in responses:
            for notice in self._parse_listing(html, url, default_tags=[default_tag]):
                notice_url = str(notice.url)
                if notice_url in seen_urls:
                    continue
                seen_urls.add(notice_url)
                notices.append(notice)

        if keyword:
            notices = [
                notice
                for notice in notices
                if keyword.lower() in f"{notice.title} {notice.summary}".lower()
            ]

        return notices

    def _parse_listing(
        self,
        html: str,
        base_url: str,
        default_tags: list[str] | None = None,
    ) -> list[Notice]:
        soup = BeautifulSoup(html, "html.parser")
        candidates: list[Notice] = []
        seen_urls: set[str] = set()
        default_tags = default_tags or []

        for link in soup.find_all("a", href=True):
            text = _clean_text(link.get_text(" ", strip=True))
            href = link["href"].strip()
            if not text or href.startswith(("javascript:", "#", "mailto:")):
                continue
            if _is_navigation_or_action(text, href):
                continue

            surrounding_text = _clean_text(_surrounding_text(link))
            haystack = f"{text} {surrounding_text}"
            tags = _merge_tags(default_tags, _tags_for(haystack))
            is_notice_link = "board01_view" in href
            if default_tags and not is_notice_link:
                continue
            if not tags and not is_notice_link:
                continue

            url = urljoin(base_url, href)
            if url in seen_urls:
                continue
            seen_urls.add(url)

            candidates.append(
                Notice(
                    source=self.source.id,
                    source_name=self.source.name,
                    title=text[:160],
                    url=url,
                    deadline=_extract_deadline(haystack),
                    summary=surrounding_text[:280],
                    tags=tags or default_tags,
                )
            )

        return candidates


def _surrounding_text(link) -> str:
    container = link
    fallback = link.get_text(" ", strip=True)
    for _ in range(6):
        parent = container.parent
        if parent is None:
            break
        if getattr(parent, "name", None) in {"body", "html"}:
            break
        container = parent
        text = container.get_text(" ", strip=True)
        if getattr(container, "name", None) in {"tr", "li"} and len(text) >= 30:
            return text
        if len(text) >= 30:
            fallback = text
    return fallback


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _tags_for(text: str) -> list[str]:
    return [keyword for keyword in ART_KEYWORDS if keyword in text]


def _merge_tags(*groups: list[str]) -> list[str]:
    merged: list[str] = []
    for group in groups:
        for tag in group:
            if tag not in merged:
                merged.append(tag)
    return merged


def _is_navigation_or_action(text: str, href: str) -> bool:
    if text in {"로그인", "회원가입", "내폴더", "더보기", "공모웨이브"}:
        return True
    if "write" in href or href.startswith("?") or href.endswith("_list.htm"):
        return True
    return False


async def _fetch_pages(
    client: httpx.AsyncClient,
    requests: list[tuple[str, str]],
) -> list[tuple[str, str, str]]:
    semaphore = asyncio.Semaphore(20)

    async def fetch(tag: str, url: str) -> tuple[str, str, str]:
        async with semaphore:
            response = await client.get(url)
            response.raise_for_status()
            return tag, str(response.url), response.text

    if not requests:
        return []
    return await asyncio.gather(*(fetch(tag, url) for tag, url in requests))


def _page_count(html: str, max_pages: int | None = None) -> int:
    soup = BeautifulSoup(html, "html.parser")
    page_numbers = [1]
    for link in soup.find_all("a", href=True):
        match = re.search(r"[?&]page=(\d+)", link["href"])
        if match:
            page_numbers.append(int(match.group(1)))

    page_count = max(page_numbers)
    if max_pages is not None:
        return min(page_count, max_pages)
    return page_count


def _with_page(url: str, page: int) -> str:
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["page"] = str(page)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _extract_deadline(text: str) -> date | None:
    range_match = re.search(
        r"(\d{2,4})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})"
        r"\s*~\s*"
        r"(\d{2,4})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})",
        text,
    )
    if range_match:
        _, _, _, end_year, end_month, end_day = (int(part) for part in range_match.groups())
        return _safe_date(end_year, end_month, end_day)

    patterns = (
        r"(?:마감|접수|기간)[^\d]{0,12}(\d{4})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})",
        r"(\d{4})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})[^\d]{0,10}(?:마감|까지)",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        year, month, day = (int(part) for part in match.groups())
        return _safe_date(year, month, day)
    return None


def _safe_date(year: int, month: int, day: int) -> date | None:
    if year < 100:
        year += 2000
    try:
        return date(year, month, day)
    except ValueError:
        return None
