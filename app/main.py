from io import BytesIO
from math import ceil
from time import monotonic

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.crawlers.registry import CRAWLERS, get_crawler
from app.models import CrawlResponse, Notice, PaginatedNoticeResponse, Source


CACHE_TTL_SECONDS = 600
_NOTICE_CACHE: dict[tuple[str | None, str | None, bool, int | None], tuple[float, list[Notice]]] = {}

app = FastAPI(
    title="Art Opportunity Crawler",
    description="Crawls and organizes Korean art opportunity notices.",
    version="0.1.0",
)

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/sources", response_model=list[Source])
async def sources() -> list[Source]:
    return [crawler.source for crawler in CRAWLERS.values()]


@app.get("/notices", response_model=PaginatedNoticeResponse)
async def notices(
    source: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    recruitment_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    max_pages: int | None = Query(default=None, ge=1, le=500),
) -> PaginatedNoticeResponse:
    results = await _collect_notices(
        source=source,
        keyword=keyword,
        recruitment_only=recruitment_only,
        max_pages=max_pages,
    )
    total = len(results)
    total_pages = max(1, ceil(total / per_page))
    page = min(page, total_pages)
    start = (page - 1) * per_page
    end = start + per_page

    return PaginatedNoticeResponse(
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        items=results[start:end],
    )


@app.post("/crawl", response_model=CrawlResponse)
async def crawl(
    source: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    recruitment_only: bool = Query(default=False),
    max_pages: int | None = Query(default=None, ge=1, le=500),
) -> CrawlResponse:
    found = await _collect_notices(
        source=source,
        keyword=keyword,
        recruitment_only=recruitment_only,
        max_pages=max_pages,
    )
    return CrawlResponse(count=len(found), notices=found)


@app.get("/notices.xlsx")
async def export_notices_xlsx(
    source: str | None = Query(default=None),
    keyword: str | None = Query(default="모집"),
    recruitment_only: bool = Query(default=True),
    max_pages: int | None = Query(default=None, ge=1, le=500),
) -> StreamingResponse:
    found = await _collect_notices(
        source=source,
        keyword=keyword,
        recruitment_only=recruitment_only,
        max_pages=max_pages,
    )
    content = _build_notices_workbook(found)
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="recruitment_notices.xlsx"'},
    )


async def _collect_notices(
    source: str | None,
    keyword: str | None,
    recruitment_only: bool,
    max_pages: int | None,
) -> list[Notice]:
    cache_key = (source, keyword, recruitment_only, max_pages)
    cached = _NOTICE_CACHE.get(cache_key)
    now = monotonic()
    if cached and now - cached[0] <= CACHE_TTL_SECONDS:
        return cached[1]

    selected = _selected_crawlers(source)
    results: list[Notice] = []

    for crawler in selected:
        results.extend(await crawler.crawl(keyword=keyword, max_pages=max_pages))

    if recruitment_only:
        results = _recruitment_notices(results)

    _NOTICE_CACHE[cache_key] = (now, results)
    return results


def _selected_crawlers(source: str | None):
    if source is None:
        return list(CRAWLERS.values())
    if source not in CRAWLERS:
        raise HTTPException(status_code=404, detail=f"Unknown source: {source}")
    return [get_crawler(source)]


def _recruitment_notices(notices: list[Notice]) -> list[Notice]:
    return [
        notice
        for notice in notices
        if "모집" in f"{notice.title} {notice.summary} {' '.join(notice.tags)}"
    ]


def _build_notices_workbook(notices: list[Notice]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "모집 공고"

    headers = ["소스", "제목", "마감일", "태그", "요약", "URL"]
    sheet.append(headers)

    header_fill = PatternFill("solid", fgColor="0F766E")
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for notice in notices:
        sheet.append(
            [
                notice.source_name,
                notice.title,
                notice.deadline.isoformat() if notice.deadline else "",
                ", ".join(notice.tags),
                notice.summary,
                str(notice.url),
            ]
        )

    widths = [14, 48, 14, 24, 72, 92]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


app.mount("/", StaticFiles(directory="static", html=True), name="static")
