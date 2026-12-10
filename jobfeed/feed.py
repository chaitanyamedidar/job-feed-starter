"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def normalize_city(city):
    c = " ".join(city.split())
    return CITY_ALIASES.get(c.lower(), c.title())

# Whole words only, so "International" and "Internal" are not read as "intern".
_FRESHER = re.compile(r"\b(?:freshers?|interns?|internships?)\b")
# "Not for freshers", "no freshers", "freshers need not apply".
_NOT_FRESHER = re.compile(
    r"\b(?:not?|non)[\s-]+(?:(?:suitable|open|meant)\s+)?(?:(?:for|to)\s+)?freshers?\b"
    r"|\bfreshers?\s+(?:need\s+not|not|cannot|can't|do\s+not|don't)\b")

# "2 years 6 months" is one amount (2.5 years), not a range.
_YEARS_AND_MONTHS = re.compile(r"(\d+)\s*(?:years?|yrs?)\s*(?:and|,)?\s*(\d+)\s*(?:months?|mths?)")
_NUMBER_OR_UNIT = re.compile(r"\d+|(?<![a-z])(?:months?|mths?|years?|yrs?)\b")

def _amounts_in_years(text):
    """Every amount in the text, in years. A number takes the unit that follows it; no unit means years."""
    amounts = [int(y) + int(m) / 12 for y, m in _YEARS_AND_MONTHS.findall(text)]
    per_year = 1
    for token in reversed(_NUMBER_OR_UNIT.findall(_YEARS_AND_MONTHS.sub(" ", text))):
        if token[0].isdigit():
            amounts.append(int(token) / per_year)
        else:
            per_year = 12 if token[0] == "m" else 1
    return amounts

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0, '6 months' = 0.5."""
    if not isinstance(experience, str):
        return None
    e = experience.lower()
    if _FRESHER.search(e) and not _NOT_FRESHER.search(e):
        return 0
    amounts = _amounts_in_years(e)
    if not amounts:
        return None
    lowest = min(amounts)
    return int(lowest) if lowest == int(lowest) else lowest

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years. No readable experience = not a fresher post."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1

def _text_key(value):
    return " ".join(value.split()).casefold()

def _posted(job):
    return str(job.get("posted_on") or "")

def _is_usable(job):
    """A record needs a company, a title and a city to be shown or compared."""
    return isinstance(job, dict) and all(
        isinstance(job.get(f), str) and job[f].strip() for f in ("company", "title", "city"))

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city).

    Case, extra spaces and city aliases are ignored. The first copy seen is kept.
    """
    seen, out = set(), []
    for j in jobs:
        k = (_text_key(j["company"]), _text_key(j["title"]), normalize_city(j["city"]))
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def _clean(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(j for j in jobs if _is_usable(j))]

def fresher_feed(jobs):
    return [j for j in _clean(jobs) if is_fresher(j)]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Cleaned, de-duplicated jobs, newest first.

    city: exact city match, ignoring case and aliases ("bangalore" finds Bengaluru).
    role_contains: case-insensitive substring of the title.
    Records without a company, title or city are skipped.
    """
    out = _clean(jobs)
    if fresher_only:
        out = [j for j in out if is_fresher(j)]
    if role_contains is not None and str(role_contains).strip():
        needle = _text_key(str(role_contains))
        out = [j for j in out if needle in _text_key(j["title"])]
    if city is not None and str(city).strip():
        wanted = normalize_city(str(city))
        out = [j for j in out if j["city"] == wanted]
    return sorted(out, key=_posted, reverse=True)
