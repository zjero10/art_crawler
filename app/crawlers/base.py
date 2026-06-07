from abc import ABC, abstractmethod

from app.models import Notice, Source


class Crawler(ABC):
    source: Source

    @abstractmethod
    async def crawl(
        self,
        keyword: str | None = None,
        max_pages: int | None = None,
    ) -> list[Notice]:
        """Fetch and normalize notices from one source."""
