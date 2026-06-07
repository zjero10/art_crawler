from datetime import date

from openpyxl import load_workbook

from app.main import _build_notices_workbook, _recruitment_notices
from app.models import Notice


def test_recruitment_notices_filters_to_recruiting_posts():
    notices = [
        Notice(
            source="arthub",
            source_name="아트허브",
            title="작가 모집 공고",
            url="https://example.com/recruit",
        ),
        Notice(
            source="arthub",
            source_name="아트허브",
            title="전시 소식",
            url="https://example.com/exhibit",
        ),
    ]

    filtered = _recruitment_notices(notices)

    assert len(filtered) == 1
    assert filtered[0].title == "작가 모집 공고"


def test_build_notices_workbook_contains_notice_rows(tmp_path):
    content = _build_notices_workbook(
        [
            Notice(
                source="arthub",
                source_name="아트허브",
                title="작가 모집 공고",
                url="https://example.com/recruit",
                deadline=date(2026, 7, 10),
                summary="그룹전 참여 작가 모집",
                tags=["모집", "공모"],
            )
        ]
    )
    path = tmp_path / "notices.xlsx"
    path.write_bytes(content)

    workbook = load_workbook(path)
    sheet = workbook["모집 공고"]

    assert sheet["A1"].value == "소스"
    assert sheet["B2"].value == "작가 모집 공고"
    assert sheet["C2"].value == "2026-07-10"
    assert sheet["F2"].value == "https://example.com/recruit"
