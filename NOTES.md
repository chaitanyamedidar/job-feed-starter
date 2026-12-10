# Notes
- **Broke:** `min_years` read the *last* number, so "0-2 yrs" and "1-3 years" were judged as 2 and 3 — 64 fresher posts dropped.
- **Broke:** `normalize_city` looked up aliases with the raw string, so "Bangalore" missed the lowercase alias key.
- **Broke:** `dedupe` compared raw strings, so "DATA ANALYST" vs "Data Analyst" and "Delhi" vs "New Delhi" slipped through.
- **Changed:** `min_years` takes the lowest number; city and dedupe keys ignore case, extra spaces and aliases. Result: 325 rows -> 231 unique -> 164 in the fresher feed (was 132).
- **Changed:** "fresher"/"intern" must be whole words and not negated, so "International sales, 5 years" and "Not for freshers" no longer count as fresher. Reasoning: it only corrects answers that were wrong, and no such wording is in the data, so the feed is unchanged.
- **Added:** `search(jobs, city, role_contains, fresher_only)` and `GET /jobs?city=&q=&fresher_only=` in `jobfeed/api.py` (`python -m jobfeed.api`), stdlib only, newest first. Records without a company, title or city are skipped instead of crashing; API errors are JSON (400/404/500). 43 tests.
- **Threw away:** FastAPI (`http.server` needs no install); a dedupe key that included the url; keeping the *newest* copy of a duplicate; listing Navi Mumbai separately after Mumbai. Reasoning: each changes which jobs appear in the feed, the brief only asked for the bugs above, so I kept the starter's rules and raise them here instead.
- **Would raise with the team:** same company+title+city posts often have different urls and experience (28 groups mix fresher and non-fresher), so they may be separate openings or reposts with new requirements; and Navi Mumbai is a different city from Mumbai.
- **Relied on:** every `posted_on` is YYYY-MM-DD, so dates sort correctly as text. Not done: frontend track (I chose backend).
