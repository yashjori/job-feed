"""HTTP endpoint for the job feed."""
from pathlib import Path

from fastapi import FastAPI

from jobfeed.feed import load, search

DATA = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

app = FastAPI(title="Job feed")


@app.get("/jobs")
def jobs(city: str | None = None, q: str | None = None, fresher_only: bool = True):
    return search(load(DATA), city=city, role_contains=q, fresher_only=fresher_only)
