"""Checks the finished site: run after tools/build.mjs."""
import glob
import json
import os
import re
import urllib.parse

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRANDS = ("minigt", "tarmac", "poprace", "almostreal")
DATA = {b: json.load(open(os.path.join(ROOT, "data", b + ".json"), encoding="utf-8")) for b in BRANDS}
ALL = [(b, r) for b in BRANDS for r in DATA[b]["releases"]]
page = lambda *path: open(os.path.join(ROOT, *path, "index.html"), encoding="utf-8").read()


def test_ids_are_unique_and_safe():
    ids = [r["id"].lower() for _, r in ALL]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9-]*", i) for i in ids)


def test_every_release_has_a_page_and_no_page_is_left_over():
    assert {r["id"] for _, r in ALL} == set(os.listdir(os.path.join(ROOT, "r"))) - {"index.html"}


@pytest.mark.parametrize("brand", BRANDS)
def test_categories_belong_to_the_brand(brand):
    d = DATA[brand]
    assert {r["g"] for r in d["releases"]} <= set(d["ranges"])
    assert {r.get("t", "Regular") for r in d["releases"]} <= set(d["types"])


def test_regular_releases_hold_only_regular_releases():
    for brand in ("minigt", "poprace"):
        assert {r.get("t", "Regular") for r in DATA[brand]["releases"] if r["g"] == "Regular releases"} == {"Regular"}


def test_dates_are_readable():
    assert all(re.fullmatch(r"20[12]\d(-(0[1-9]|1[0-2])(-\d\d)?|-Q[1-4])?", r["d"]) for _, r in ALL if r.get("d"))


def test_photos_are_local_webp_files():
    for path in glob.glob(os.path.join(ROOT, "img", "**", "*.*"), recursive=True):
        assert path.endswith(".webp") or os.sep + "icons" + os.sep in path, path
    for _, r in ALL:
        assert not r.get("h") or os.path.exists(os.path.join(ROOT, "img", "thumbs", r["id"] + ".webp")), r["id"]


def test_pages_load_nothing_from_elsewhere_and_links_work():
    for _, r in ALL:
        html = page("r", r["id"])
        assert not re.findall(r'(?:src|srcset)="https?://', html)
        for src in re.findall(r'<(?:img|script)[^>]+src="([^"]+)"', html) + re.findall(r'<link rel="stylesheet" href="([^"]+)"', html):
            assert os.path.exists(os.path.join(ROOT, "r", r["id"], urllib.parse.unquote(src))), (r["id"], src)
        for href in re.findall(r'href="(\.\./\.\./(?:r|models)/[^"#]+)"', html):
            assert os.path.exists(os.path.join(ROOT, "r", r["id"], urllib.parse.unquote(href), "index.html")), (r["id"], href)


def test_at_least_ten_independent_sources_per_brand():
    counts = [int(n) for n in re.findall(r"## [^\n]+: (\d+) independent sources", open(os.path.join(ROOT, "tools", "SOURCES.md"), encoding="utf-8").read())]
    assert len(counts) == 4 and min(counts) >= 10


def test_the_menu_numbers_are_right():
    numbers = json.loads(re.search(r"Object\.entries\((\{.*?\})\)", open(os.path.join(ROOT, "js", "counts.js"), encoding="utf-8").read())[1])
    assert numbers["all"] == len(ALL)
    order = json.load(open(os.path.join(ROOT, "data", "order.json"), encoding="utf-8"))
    assert {b: len(ids) for b, ids in order.items()} == {b: len(DATA[b]["releases"]) for b in BRANDS}


def test_nothing_of_the_old_project_is_left():
    for path in glob.glob(os.path.join(ROOT, "**", "*.*"), recursive=True):
        name = os.path.relpath(path, ROOT).replace(os.sep, "/")
        if name.startswith("cache/") or name == "tests/test_site.py" or not name.endswith((".html", ".js", ".mjs", ".css", ".json", ".py", ".md", ".yml", ".xml", ".txt", ".webmanifest", ".bat")):
            continue
        words = open(path, encoding="utf-8").read()
        assert not re.search(r"trends?[\s_-]?hobby", words, re.I), name
        assert name.startswith("tools/") or not re.search(r"hot ?wheels|main ?line\b", words, re.I), name
