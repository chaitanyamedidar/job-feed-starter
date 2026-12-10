# Notes
- **Broke:** `min_years` read the last number, so "0-2 yrs" counted as 2. This hid 64 fresher posts.
- **Broke:** city aliases matched lowercase only ("Bangalore" missed), and `dedupe` was case sensitive.
- **Fixed** all three in `jobfeed/feed.py`. 325 rows -> 231 unique -> fresher feed 164 (was 132).
- **Also fixed:** "International" no longer reads as "intern", "Not for freshers" is not fresher, "6 months" is 0.5 years (was 6).
- **Added:** `search()` and `GET /jobs?city=&q=&fresher_only=` on FastAPI (`jobfeed/api.py`), newest first. Live at https://job-feed-starter-ym4q.onrender.com/docs
- **Added:** rows missing a company, title or city are skipped instead of crashing the feed. 62 tests.
- **Threw away:** my first API on the standard library server, replaced by FastAPI for validation and docs.
- **Threw away:** keeping the newest duplicate, a url-based dedupe key, and splitting Navi Mumbai from Mumbai. Each changes which jobs appear and the brief did not ask, so I kept the starter's rules.
- **Limits:** free hosting sleeps when idle so the first request is slow, no paging, "1.5 years" and "six months" are not parsed. 28 duplicate groups mix fresher and non-fresher posts (e.g. J005, J024); I would ask the team whether those are reposts.
