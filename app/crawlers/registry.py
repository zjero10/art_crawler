from app.crawlers.arthub import ArthubCrawler
from app.crawlers.base import Crawler


CRAWLERS: dict[str, Crawler] = {
    ArthubCrawler.source.id: ArthubCrawler(),
}


def get_crawler(source_id: str) -> Crawler:
    return CRAWLERS[source_id]
