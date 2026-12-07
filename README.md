# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed,
and `jobfeed/api.py` serves it with FastAPI. See `ISSUE.md`.

## Run

Needs Python 3.10 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn jobfeed.api:app --reload
```

Then open <http://127.0.0.1:8000/jobs?city=Pune&q=analyst> (interactive docs at `/docs`).

## `GET /jobs`

Returns a JSON list, newest first, without duplicates. All parameters are optional.

| Parameter | Meaning | Default |
|---|---|---|
| `city` | City name; ignores case and knows aliases such as `bangalore` | all cities |
| `q` | Text to find in the job title; ignores case | all titles |
| `fresher_only` | Only posts that accept 0 or 1 years | `true` |

## Test

```bash
pytest -q
```
