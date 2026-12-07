import copy
from pathlib import Path

import pytest

from jobfeed.feed import load, search, is_fresher, fresher_feed, normalize_city, min_years, dedupe

DATA = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def job(**changes):
    base = {"id": "1", "company": "Acme Labs", "title": "Data Analyst", "city": "Pune",
            "experience": "Fresher", "posted_on": "2026-11-10", "url": "https://x/1"}
    return {**base, **changes}


def ids(jobs):
    return [j["id"] for j in jobs]


@pytest.mark.parametrize("stored, asked", [
    ("PUNE", "pune"),
    ("bangalore", "Bengaluru"),
    ("Bengaluru", " BANGALORE "),
    ("Gurgaon", "gurugram"),
    ("Delhi", "New Delhi"),
    ("Navi Mumbai", "mumbai"),
    ("  navi   mumbai ", "Mumbai"),
    ("New  Delhi", "delhi"),
])
def test_city_ignores_case_spaces_and_aliases(stored, asked):
    assert ids(search([job(city=stored)], city=asked)) == ["1"]


def test_city_is_a_whole_name_match():
    assert search([job(city="New Delhi")], city="New") == []


@pytest.mark.parametrize("asked", ["analyst", "ANALYST", "  data   analyst ", "ta Ana"])
def test_role_ignores_case_and_spaces(asked):
    assert ids(search([job(title="Data  Analyst")], role_contains=asked)) == ["1"]


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_blank_filters_are_ignored(blank):
    assert ids(search([job()], city=blank, role_contains=blank)) == ["1"]


def test_filters_combine():
    jobs = [job(id="a"), job(id="b", city="Mumbai"), job(id="c", title="Sales Executive")]
    assert ids(search(jobs, city="pune", role_contains="analyst")) == ["a"]


def test_fresher_only_is_the_default_and_can_be_turned_off():
    jobs = [job(id="a", experience="1-3 years"), job(id="b", title="Lead", experience="2+ years")]
    assert ids(search(jobs)) == ["a"]
    assert ids(search(jobs, fresher_only=False)) == ["a", "b"]


@pytest.mark.parametrize("field", ["city", "title", "company", "experience", "posted_on"])
@pytest.mark.parametrize("value", [None, "", "absent"])
def test_missing_values_do_not_crash(field, value):
    j = job()
    if value == "absent":
        del j[field]
    else:
        j[field] = value
    search([j], city="pune", role_contains="analyst")
    search([j], fresher_only=False)
    fresher_feed([j])


def test_missing_experience_is_not_a_fresher_post():
    jobs = [job(experience=None)]
    assert search(jobs) == []
    assert ids(search(jobs, fresher_only=False)) == ["1"]


def test_missing_date_sorts_last():
    jobs = [job(id="a", title="A", posted_on=None), job(id="b", title="B")]
    assert ids(search(jobs)) == ["b", "a"]


def test_posts_without_company_are_not_merged():
    assert len(search([job(id="a", company=None), job(id="b", company=None)])) == 2


def test_newest_first():
    jobs = [job(id="old", title="A", posted_on="2026-11-01"),
            job(id="new", title="B", posted_on="2026-11-30"),
            job(id="mid", title="C", posted_on="2026-11-15")]
    assert ids(search(jobs)) == ["new", "mid", "old"]


def test_duplicates_ignore_case_spaces_and_city_alias():
    a = job(city="Bengaluru")
    b = job(id="2", company=" acme  labs ", title="DATA ANALYST", city="bangalore",
            url="https://x/1?utm_source=feed")
    assert ids(search([a, b])) == ["1"]


def test_newest_duplicate_is_kept():
    jobs = [job(id="old", posted_on="2026-11-01"), job(id="new", posted_on="2026-11-20")]
    assert ids(search(jobs)) == ["new"]


def test_senior_copy_does_not_hide_fresher_copy():
    jobs = [job(id="senior", experience="5+ years", posted_on="2026-11-30"), job(id="fresh")]
    assert ids(search(jobs)) == ["fresh"]


def test_input_is_not_changed():
    jobs = [job(city="bangalore", posted_on="2026-11-01"), job(id="2", title="B")]
    before = copy.deepcopy(jobs)
    search(jobs)[0]["title"] = "changed"
    assert jobs == before


def test_empty_input():
    assert search([]) == []


def test_real_data():
    jobs = load(DATA)
    found = search(jobs)
    assert len(found) == len(fresher_feed(jobs))
    assert all(is_fresher(j) for j in found)
    dates = [j["posted_on"] for j in found]
    assert dates == sorted(dates, reverse=True)
    keys = [(j["company"].lower(), j["title"].lower(), j["city"]) for j in found]
    assert len(keys) == len(set(keys))
    assert all(j["city"] == normalize_city(j["city"]) for j in found)
    assert not any("utm_source" in j["url"] for j in found)


@pytest.mark.parametrize("text, years", [
    ("2.0 years", 2),
    ("3.0+ years", 3),
    ("1.5-3 years", 1.5),
    ("5 years, international clients", 5),
    ("2+ years, internal tools", 2),
    ("6 months", 0.5),
    ("6-12 months", 0.5),
    ("18 months", 1.5),
    ("6 months - 2 years", 0.5),
    ("2 years 6 months", 2.5),
    ("No experience required", 0),
    ("No prior experience", 0),
    ("Interns welcome", 0),
])
def test_experience_text(text, years):
    assert min_years(text) == years


def test_fresher_copy_wins_then_newest():
    jobs = [job(id="senior", experience="5+ years", posted_on="2026-11-30"),
            job(id="old", posted_on="2026-11-01"),
            job(id="new", posted_on="2026-11-20")]
    for found in (dedupe(jobs), fresher_feed(jobs), search(jobs), search(jobs, fresher_only=False)):
        assert ids(found) == ["new"]


def test_turning_the_filter_off_never_loses_posts():
    jobs = load(DATA)
    fresher = {j["id"] for j in search(jobs)}
    assert fresher <= {j["id"] for j in search(jobs, fresher_only=False)}
    assert fresher == {j["id"] for j in fresher_feed(jobs)}
