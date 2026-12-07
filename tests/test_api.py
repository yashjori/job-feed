from fastapi.testclient import TestClient

from jobfeed.api import DATA, app
from jobfeed.feed import load, search

client = TestClient(app)


def get(url):
    response = client.get(url)
    assert response.status_code == 200
    return response.json()


def test_no_params_returns_the_fresher_feed_newest_first():
    found = get("/jobs")
    assert found == search(load(DATA))
    dates = [j["posted_on"] for j in found]
    assert dates == sorted(dates, reverse=True)


def test_city_and_q():
    found = get("/jobs?city=Pune&q=analyst")
    assert found
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in found)


def test_params_ignore_case_and_spaces():
    assert get("/jobs?city=%20pUNE%20&q=ANALYST") == get("/jobs?city=Pune&q=analyst")


def test_empty_params_are_ignored():
    assert get("/jobs?city=&q=") == get("/jobs")


def test_unknown_city_gives_empty_list():
    assert get("/jobs?city=Atlantis") == []


def test_fresher_only_false():
    assert len(get("/jobs?fresher_only=false")) > len(get("/jobs"))
