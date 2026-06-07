# Art Opportunity Crawler

Korean art-community notices crawler API. The first source is Arthub, and more sources can be added one crawler at a time.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

## Run

```powershell
uvicorn app.main:app --reload
```

Open:

- `GET http://127.0.0.1:8000/`
- `GET http://127.0.0.1:8000/sources`
- `GET http://127.0.0.1:8000/notices`
- `GET http://127.0.0.1:8000/notices?keyword=모집&recruitment_only=true&page=1&per_page=20`
- `GET http://127.0.0.1:8000/notices.xlsx?keyword=모집`
- `POST http://127.0.0.1:8000/crawl`

`/notices` crawls the matching source results, then returns one page of the full result set. `/notices.xlsx` ignores UI pagination and exports the full matching result set.

## Add A Source

Create a crawler in `app/crawlers/`, then register it in `app/crawlers/registry.py`.

Each crawler returns normalized `Notice` objects:

```json
{
  "source": "arthub",
  "source_name": "아트허브",
  "title": "신진작가 전시 공모",
  "url": "https://...",
  "deadline": "2026-07-10",
  "summary": "갤러리 신진작가 대상 전시지원 공모",
  "tags": ["신진작가", "전시공모"]
}
```
