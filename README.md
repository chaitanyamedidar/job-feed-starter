# job-feed-starter

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Backend track: see `ISSUE.md` for the task and `NOTES.md` for what changed.

## Run the tests

    pip install pytest
    pytest -q

## Run the API

No dependencies beyond Python 3. Starts on http://127.0.0.1:8000 (set `HOST` / `PORT` to change).

    python -m jobfeed.api

| Parameter | Meaning |
|---|---|
| `city` | City, any case; aliases work (`bangalore` finds Bengaluru) |
| `q` | Text the job title must contain, any case |
| `fresher_only` | `true` (default) or `false` to include experienced roles |

All parameters are optional. Results are a JSON array, newest first.

    GET /jobs?city=Pune&q=analyst

    [{"id": "J156", "title": "Data Analyst", "company": "Acme Labs", "city": "Pune",
      "experience": "0-2 yrs", "posted_on": "2026-11-13", "url": "https://jobs.example.com/156"}]

Errors are JSON too, for example `{"error": "fresher_only must be true or false"}` with status 400.

## Use it from Python

    from jobfeed.feed import load, search
    search(load(), city="Pune", role_contains="analyst")
