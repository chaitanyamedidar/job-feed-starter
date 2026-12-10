"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

def load(path="data/jobs.json"):
    with open(path) as f:
        return json.load(f)

def normalize_city(city):
    c = " ".join(city.split())
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(map(int, nums)) if nums else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

def _text_key(value):
    return " ".join(value.split()).casefold()

def _posted(job):
    return str(job.get("posted_on") or "")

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
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]

def fresher_feed(jobs):
    return [j for j in _clean(jobs) if is_fresher(j)]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Cleaned, de-duplicated jobs, newest first.

    city: exact city match, ignoring case and aliases ("bangalore" finds Bengaluru).
    role_contains: case-insensitive substring of the title.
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
