# job-feed-starter

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Backend track: see `ISSUE.md` for the task and `NOTES.md` for what changed.

## Live API

Deployed on Render: https://job-feed-starter-ym4q.onrender.com/jobs?city=Pune&q=analyst (interactive docs at https://job-feed-starter-ym4q.onrender.com/docs).
It runs on the free tier, so the first request after a quiet spell can take up to a minute.

## Run the tests

    pip install -r requirements.txt
    pytest -q

The feed tests need only `pytest`. The API tests are skipped if FastAPI is not installed.

## Run the API

Built with FastAPI. Starts on http://127.0.0.1:8000 (set `HOST` / `PORT` to change), with interactive docs at `/docs`.

    python -m jobfeed.api

or `uvicorn jobfeed.api:app --reload` while developing.

| Parameter | Meaning |
|---|---|
| `city` | City, any case; aliases work (`bangalore` finds Bengaluru) |
| `q` | Text the job title must contain, any case |
| `fresher_only` | `true` (default) or `false` to include experienced roles |

All parameters are optional. Results are a JSON array, newest first.

    GET /jobs?city=Pune&q=analyst

    [{"title": "Data Analyst", "company": "Acme Labs", "city": "Pune", "id": "J156",
      "experience": "0-2 yrs", "posted_on": "2026-11-13", "url": "https://jobs.example.com/156"}]

A bad value such as `fresher_only=banana` returns status 422 with a JSON explanation.

## Use it from Python

`jobfeed/feed.py` has no dependencies, so the search works without the API.

    from jobfeed.feed import load, search
    search(load(), city="Pune", role_contains="analyst")
