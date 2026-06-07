from fastapi.testclient import TestClient

from app.crawlers.registry import CRAWLERS
from app.main import _NOTICE_CACHE, app
from app.models import Notice, Source


class FakeCrawler:
    source = Source(
        id="fake",
        name="테스트",
        base_url="https://example.com/",
        description="테스트 소스",
    )

    async def crawl(self, keyword=None, max_pages=None):
        return [
            Notice(
                source="fake",
                source_name="테스트",
                title=f"작가 모집 공고 {index}",
                url=f"https://example.com/{index}",
            )
            for index in range(1, 6)
        ]


def test_notices_returns_paginated_response():
    original = dict(CRAWLERS)
    _NOTICE_CACHE.clear()
    CRAWLERS.clear()
    CRAWLERS["fake"] = FakeCrawler()

    try:
        client = TestClient(app)
        response = client.get(
            "/notices",
            params={
                "source": "fake",
                "keyword": "모집",
                "recruitment_only": "true",
                "page": 2,
                "per_page": 2,
            },
        )
    finally:
        CRAWLERS.clear()
        CRAWLERS.update(original)
        _NOTICE_CACHE.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert data["page"] == 2
    assert data["per_page"] == 2
    assert data["total_pages"] == 3
    assert [item["title"] for item in data["items"]] == [
        "작가 모집 공고 3",
        "작가 모집 공고 4",
    ]
