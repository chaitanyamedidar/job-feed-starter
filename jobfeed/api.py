"""HTTP API for the job feed, built on FastAPI.

    pip install -r requirements.txt
    python -m jobfeed.api            # http://127.0.0.1:8000, docs at /docs
    GET /jobs?city=Pune&q=analyst    # JSON array, newest first

All filtering lives in jobfeed.feed.search; this file only exposes it over HTTP.
"""
import logging, os
from pathlib import Path
from typing import Annotated, Optional

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict

from jobfeed.feed import load, search

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
log = logging.getLogger("jobfeed.api")

class Job(BaseModel):
    """One job post. Only title, company and city are guaranteed; the rest may be missing in the source."""
    model_config = ConfigDict(extra="allow")
    title: str
    company: str
    city: str
    id: Optional[str] = None
    experience: Optional[str] = None
    posted_on: Optional[str] = None
    url: Optional[str] = None

def create_app(jobs=None):
    """Build the app. Pass `jobs` to serve a specific list (used by the tests)."""
    app = FastAPI(title="Job feed", description="Fresher job feed with city and role search.")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])
    app.state.jobs = load(DATA_PATH) if jobs is None else jobs

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/", include_in_schema=False)
    def home():
        """The bare URL opens the interactive docs instead of a 404."""
        return RedirectResponse("/docs")

    @app.get("/jobs", response_model=list[Job], response_model_exclude_none=True,
             summary="Search the job feed, newest first")
    def jobs_endpoint(
        request: Request,
        city: Annotated[Optional[str], Query(description="City, any case. Aliases work: bangalore finds Bengaluru.")] = None,
        q: Annotated[Optional[str], Query(description="Text the job title must contain, any case.")] = None,
        fresher_only: Annotated[bool, Query(description="false also returns roles that need experience.")] = True,
    ):
        return search(request.app.state.jobs, city=city, role_contains=q, fresher_only=fresher_only)

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))
