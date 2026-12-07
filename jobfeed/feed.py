"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _clean(text):
    """Trim and collapse spaces. A missing value becomes ''."""
    return " ".join((text or "").split())

def normalize_city(city):
    c = _clean(city)
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship'/'No experience' = 0."""
    e = (experience or "").lower()
    if re.search(r"\bfreshers?\b|\bintern(s|ships?)?\b|\bno (prior |work )?experience\b", e):
        return 0
    # "2 years 6 months" is one amount (2.5 years), not a choice between 2 years and 6 months.
    e = re.sub(r"(\d+)\s*(?:years?|yrs?)[\s,]*(?:and\s*)?(\d+)\s*months?",
               lambda m: f"{int(m[1]) + int(m[2]) / 12} years", e)
    years, waiting = [], []  # numbers wait for the unit that follows them: "6-12 months"
    for token in re.findall(r"\d+(?:\.\d+)?|month|year|yr", e):
        if token[0].isdigit():
            waiting.append(float(token))
        else:
            years += [n / 12 if token == "month" else n for n in waiting]
            waiting = []
    years += waiting  # no unit given: assume years
    return min(years) if years else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1

def dedupe(jobs):
    """Keep one copy of each post (same company + title + city): a fresher copy first, then the newest."""
    def rank(j):
        return is_fresher(j), _clean(j.get("posted_on"))

    best = {}
    for i, j in enumerate(jobs):
        company, title = _clean(j.get("company")).lower(), _clean(j.get("title")).lower()
        # Without a company or title we can't tell two posts apart, so keep both.
        k = (company, title, normalize_city(j.get("city")).lower()) if company and title else i
        if k not in best or rank(j) > rank(best[k]):
            best[k] = j
    return list(best.values())

def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe([j for j in jobs if is_fresher(j)])]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Posts matching city and title text, newest first, no duplicates. Blank filters are ignored."""
    want_city = normalize_city(city).lower()
    want_role = _clean(role_contains).lower()
    found = [
        j for j in jobs
        if (not fresher_only or is_fresher(j))
        and (not want_city or normalize_city(j.get("city")).lower() == want_city)
        and want_role in _clean(j.get("title")).lower()
    ]
    newest = sorted(dedupe(found), key=lambda j: _clean(j.get("posted_on")), reverse=True)
    return [dict(j, city=normalize_city(j.get("city"))) for j in newest]
