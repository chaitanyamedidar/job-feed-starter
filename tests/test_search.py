import json, threading, urllib.error, urllib.request
from pathlib import Path

import pytest

from jobfeed.api import make_server
from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, normalize_city, search

JOBS = load(Path(__file__).resolve().parent.parent / "data" / "jobs.json")

def job(**kw):
    base = {"id": "X", "company": "Acme Labs", "title": "Data Analyst", "city": "Pune",
            "experience": "Fresher", "posted_on": "2026-11-10", "url": "https://x/1"}
    return dict(base, **kw)

# --- cleaning -------------------------------------------------------------

def test_dedupe_keeps_the_first_copy_in_order():
    a, other, b = job(id="a"), job(id="other", title="Dev"), job(id="b", title="DATA ANALYST", posted_on="2026-11-20")
    assert [j["id"] for j in dedupe([a, other, b])] == ["a", "other"]

def test_dedupe_treats_city_aliases_as_one_city():
    assert len(dedupe([job(city="Bangalore"), job(city="bengaluru")])) == 1
    assert len(dedupe([job(city="Delhi"), job(city="NEW DELHI")])) == 1

def test_all_starter_aliases_ignore_case_and_spaces():
    assert normalize_city("GURGAON") == "Gurugram"
    assert normalize_city(" delhi ") == "New Delhi"
    assert normalize_city("Navi  Mumbai") == "Mumbai"
    assert normalize_city("new delhi") == "New Delhi"

def test_experience_that_cannot_be_read_is_not_fresher():
    assert min_years(None) is None
    assert not is_fresher({}) and not is_fresher(job(experience=None)) and not is_fresher(job(experience="NA"))

@pytest.mark.parametrize("text", ["Fresher", "Freshers welcome", "Internship", "Intern", "interns", "Fresher / 0-1 yrs",
                                  "No experience needed, freshers welcome", "Open to freshers"])
def test_fresher_and_intern_wording_means_zero_years(text):
    assert min_years(text) == 0

@pytest.mark.parametrize("text, years", [("International sales, 5 years", 5), ("Internal transfer 4 yrs", 4),
                                         ("Not for freshers, 2+ years", 2), ("No freshers. 3-5 years", 3),
                                         ("Freshers need not apply, 2 yrs", 2), ("Non-freshers only, 1-3 years", 1),
                                         ("Not for freshers", None), ("Internal hiring only", None)])
def test_lookalike_and_negated_wording_is_not_read_as_fresher(text, years):
    assert min_years(text) == years

def test_real_data_counts():
    assert len(dedupe(JOBS)) == 231
    assert len(fresher_feed(JOBS)) == 164

# --- search filters -------------------------------------------------------

def test_search_defaults_to_the_fresher_feed_newest_first():
    out = search(JOBS)
    assert len(out) == 164 and all(is_fresher(j) for j in out)
    dates = [j["posted_on"] for j in out]
    assert dates == sorted(dates, reverse=True)

def test_search_city_ignores_case_spaces_and_aliases():
    out = search(JOBS, city="BANGALORE")
    assert out and {j["city"] for j in out} == {"Bengaluru"}
    assert out == search(JOBS, city="  bengaluru ")
    dates = [j["posted_on"] for j in out]
    assert dates == sorted(dates, reverse=True)

def test_search_every_city_filter_is_exact_and_newest_first():
    for city in {j["city"] for j in search(JOBS, fresher_only=False)}:
        out = search(JOBS, city=city, fresher_only=False)
        assert out and {j["city"] for j in out} == {city}
        dates = [j["posted_on"] for j in out]
        assert dates == sorted(dates, reverse=True)

def test_search_navi_mumbai_is_merged_into_mumbai_as_in_the_starter():
    assert search(JOBS, city="navi mumbai") == search(JOBS, city="Mumbai")

def test_search_role_is_a_case_insensitive_substring():
    out = search(JOBS, city="Pune", role_contains="ANALYST")
    assert out and all("analyst" in j["title"].lower() and j["city"] == "Pune" for j in out)
    assert search(JOBS, role_contains="data  analyst") == search(JOBS, role_contains="Data Analyst")

def test_search_fresher_only_false_includes_experienced_roles():
    out = search(JOBS, fresher_only=False)
    assert len(out) == 231 and any(not is_fresher(j) for j in out)

def test_search_trusts_the_experience_field_over_the_title():
    assert search([job(title="Senior Software Engineer", experience="Fresher")])
    assert not search([job(title="Marketing Intern", experience="5+ years")])

def test_search_no_match_and_blank_filters():
    assert search(JOBS, city="Atlantis") == []
    assert search(JOBS, role_contains="zzz") == []
    assert search(JOBS, city="", role_contains="  ") == search(JOBS)
    assert search([]) == []

def test_search_skips_malformed_records_instead_of_crashing():
    bad = [{}, {"title": "T", "city": "Pune"}, job(company=None), job(city="  "), job(title=5), "junk", None,
           {"company": "A", "title": "T", "city": "Pune"}]
    good = job(id="good")
    assert [j["id"] for j in search(bad + [good])] == ["good"]
    assert len(search(bad + [good], fresher_only=False)) == 2

def test_search_copes_with_missing_dates():
    out = search([job(id="nodate", title="A", posted_on=None), job(id="dated", title="B")], fresher_only=False)
    assert [j["id"] for j in out] == ["dated", "nodate"]

def test_search_does_not_mutate_input():
    jobs = [job(city="PUNE")]
    search(jobs)
    assert jobs[0]["city"] == "PUNE"

# --- endpoint -------------------------------------------------------------

def serve(jobs):
    server = make_server(port=0, jobs=jobs)
    server.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d" % server.server_address[1]

@pytest.fixture(scope="module")
def base_url():
    server, url = serve(JOBS)
    yield url
    server.shutdown()
    server.server_close()

def get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.headers["Content-Type"], json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.headers["Content-Type"], json.loads(e.read())

def test_endpoint_matches_search(base_url):
    status, ctype, body = get(base_url + "/jobs?city=Pune&q=analyst")
    assert status == 200 and ctype.startswith("application/json")
    assert body == search(JOBS, city="Pune", role_contains="analyst") and body

def test_endpoint_decodes_spaces_and_case(base_url):
    assert get(base_url + "/jobs?city=navi+mumbai")[2] == search(JOBS, city="Navi Mumbai")
    assert get(base_url + "/jobs?city=Navi%20Mumbai&q=DATA%20analyst")[2] == search(JOBS, city="Navi Mumbai", role_contains="data analyst")

def test_endpoint_no_filters_and_blank_filters(base_url):
    assert len(get(base_url + "/jobs")[2]) == 164
    assert get(base_url + "/jobs?city=&q=")[2] == get(base_url + "/jobs")[2]
    assert get(base_url + "/jobs?city=Atlantis")[::2] == (200, [])

def test_endpoint_fresher_only_flag(base_url):
    assert len(get(base_url + "/jobs?fresher_only=false")[2]) == 231
    assert len(get(base_url + "/jobs?fresher_only=TRUE")[2]) == 164

def test_endpoint_rejects_a_bad_fresher_only_value(base_url):
    status, ctype, body = get(base_url + "/jobs?fresher_only=banana")
    assert status == 400 and ctype.startswith("application/json") and "error" in body

def test_endpoint_unknown_path_is_a_json_404(base_url):
    status, ctype, body = get(base_url + "/nope")
    assert status == 404 and ctype.startswith("application/json") and "error" in body

def test_endpoint_survives_malformed_records():
    server, url = serve([{"company": "A"}, None, job(id="good")])
    try:
        status, _, body = get(url + "/jobs")
        assert status == 200 and [j["id"] for j in body] == ["good"]
    finally:
        server.shutdown()
        server.server_close()

def test_endpoint_returns_json_500_when_something_unexpected_breaks(capsys):
    server, url = serve(42)  # not a list of jobs at all
    try:
        status, ctype, body = get(url + "/jobs")
        assert status == 500 and ctype.startswith("application/json") and "error" in body
    finally:
        server.shutdown()
        server.server_close()
