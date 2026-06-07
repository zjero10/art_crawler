from datetime import date

from app.crawlers.arthub import ArthubCrawler


def test_parse_listing_extracts_relevant_art_notice():
    html = """
    <html>
      <body>
        <div class="row">
          <a href="/notice/123">2026 신진작가 전시 공모</a>
          <span>접수 마감 2026.07.10 갤러리 전시지원</span>
        </div>
        <div>
          <a href="/about">회사소개</a>
        </div>
      </body>
    </html>
    """

    notices = ArthubCrawler()._parse_listing(html, "https://arthub.co.kr/")

    assert len(notices) == 1
    assert notices[0].title == "2026 신진작가 전시 공모"
    assert str(notices[0].url) == "https://arthub.co.kr/notice/123"
    assert notices[0].deadline == date(2026, 7, 10)
    assert "신진작가" in notices[0].tags


def test_parse_listing_deduplicates_urls():
    html = """
    <a href="/notice/123">신진작가 공모</a>
    <a href="/notice/123">신진작가 공모 다시보기</a>
    """

    notices = ArthubCrawler()._parse_listing(html, "https://arthub.co.kr/")

    assert len(notices) == 1


def test_parse_listing_extracts_deadline_from_table_row_range():
    html = """
    <table>
      <tr>
        <td>21</td>
        <td><a href="board01_view.htm?No=27173">레지나갤러리 2027 신진작가 전시지원 공모</a></td>
        <td>26.06.03 ~ 26.07.05</td>
      </tr>
    </table>
    """

    notices = ArthubCrawler()._parse_listing(
        html,
        "https://arthub.co.kr/sub04/board01_list.htm",
        default_tags=["공모"],
    )

    assert len(notices) == 1
    assert notices[0].deadline == date(2026, 7, 5)


def test_parse_listing_skips_navigation_when_default_tags_are_used():
    html = """
    <a href="../sub01/board033_list.htm">아카이브</a>
    <table>
      <tr>
        <td><a href="board01_view.htm?No=27173">작가 모집 공고</a></td>
        <td>26.06.03 ~ 26.07.05</td>
      </tr>
    </table>
    """

    notices = ArthubCrawler()._parse_listing(
        html,
        "https://arthub.co.kr/sub04/board01_list.htm",
        default_tags=["공모"],
    )

    assert len(notices) == 1
    assert notices[0].title == "작가 모집 공고"
