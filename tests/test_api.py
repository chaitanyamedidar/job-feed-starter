"""Endpoint tests. Skipped if FastAPI is not installed, so `pytest` still runs with pytest alone."""
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from jobfeed.api import create_app
from jobfeed.feed import load, search

JOBS = load(Path(__file__).resolve().parent.parent / "data" / "jobs.json")
GOOD = {"id": "good", "company": "Acme Labs", "title": "Data Analyst", "city": "Pune",
        "experience": "Fresher", "posted_on": "2026-11-10", "url": "https://x/1"}

@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(JOBS))

def test_matches_search(client):
    r = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    assert r.json() == search(JOBS, city="Pune", role_contains="analyst") and r.json()

def test_decodes_spaces_and_ignores_case(client):
    assert client.get("/jobs?city=navi+mumbai").json() == search(JOBS, city="Navi Mumbai")
    assert client.get("/jobs?city=PUNE&q=DATA%20analyst").json() == search(JOBS, city="Pune", role_contains="data analyst")

def test_results_are_newest_first(client):
    dates = [j["posted_on"] for j in client.get("/jobs?city=Mumbai").json()]
    assert dates and dates == sorted(dates, reverse=True)

def test_no_filters_and_blank_filters(client):
    everything = client.get("/jobs").json()
    assert len(everything) == 164
    assert client.get("/jobs?city=&q=").json() == everything
    r = client.get("/jobs?city=Atlantis")
    assert r.status_code == 200 and r.json() == []

def test_fresher_only_flag(client):
    assert len(client.get("/jobs?fresher_only=false").json()) == 231
    assert len(client.get("/jobs?fresher_only=TRUE").json()) == 164

def test_rejects_a_bad_fresher_only_value(client):
    r = client.get("/jobs?fresher_only=banana")
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["query", "fresher_only"]

def test_unknown_path_and_wrong_method_are_json_errors(client):
    assert client.get("/nope").status_code == 404 and "detail" in client.get("/nope").json()
    assert client.post("/jobs").status_code == 405

def test_home_page_opens_the_docs(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/docs"
    assert client.get("/").status_code == 200

def test_docs_and_schema_are_served(client):
    assert client.get("/docs").status_code == 200
    params = client.get("/openapi.json").json()["paths"]["/jobs"]["get"]["parameters"]
    assert {p["name"] for p in params} == {"city", "q", "fresher_only"}

def test_survives_malformed_records():
    r = TestClient(create_app([{"company": "A"}, None, GOOD])).get("/jobs")
    assert r.status_code == 200 and [j["id"] for j in r.json()] == ["good"]

def test_post_with_only_required_fields_is_returned_without_nulls():
    minimal = {"company": "A", "title": "T", "city": "pune"}
    r = TestClient(create_app([minimal])).get("/jobs?fresher_only=false")
    assert r.json() == [{"company": "A", "title": "T", "city": "Pune"}]

def test_unexpected_failure_is_a_json_500():
    r = TestClient(create_app(42), raise_server_exceptions=False).get("/jobs")  # not a list of jobs
    assert r.status_code == 500 and r.json() == {"detail": "Internal server error"}
