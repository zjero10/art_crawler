from datetime import date

from pydantic import BaseModel, Field, HttpUrl


class Source(BaseModel):
    id: str
    name: str
    base_url: HttpUrl
    description: str


class Notice(BaseModel):
    source: str
    source_name: str
    title: str
    url: HttpUrl
    deadline: date | None = None
    summary: str = ""
    tags: list[str] = Field(default_factory=list)


class CrawlResponse(BaseModel):
    count: int
    notices: list[Notice]


class PaginatedNoticeResponse(BaseModel):
    total: int
    page: int
    per_page: int
    total_pages: int
    items: list[Notice]
