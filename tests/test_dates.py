"""When is a car released, and since when? The rules in tools/catalogue/merge.py, on made-up sightings."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools", "catalogue"), os.path.join(ROOT, "tools", "collect")]

import adapters  # noqa: E402
import merge  # noqa: E402


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(merge, "NOW", "2026-12")
    monkeypatch.setattr(merge, "TODAY", merge.datetime.date(2026, 12, 30))


def car(source, **more):
    return {"source": source, "brand": "MINI GT", "code": "MGT09999", "name": "Test car", "title": "Test car", "url": "", "versions": [], "images": [], **more}


def read(*rows):
    rows = list(rows)
    when = merge.pick_date(rows[0]["brand"], rows)
    return when["date"], when["at"], when["basis"], merge.pick_status(rows, when)


ANNOUNCED = [car("myminigt", announced="2026-08"), car("dcs", announced="2026-08-03")]
WAITING = [car("anthonys", pre=True, first="2026-08-05", eta="2027-Q2"), car("gthobby", pre=True, first="2026-08-04", eta="2027-Q2")]


def test_an_announcement_is_not_a_release():
    assert read(*ANNOUNCED, *WAITING) == ("2027-Q2", None, "planned", "preorder")


def test_on_sale_in_a_shop_means_released_at_that_minute():
    assert read(*ANNOUNCED, *WAITING, car("supertoys", listed="2026-12-28T14:26:28+05:30", now=True)) == ("2026-12-28", "2026-12-28T14:26", "release", "released")


def test_the_first_shop_counts_and_times_are_indian():
    rows = [car("treasured", listed="2026-12-21T23:17:35+08:00"), car("krazy", listed="2026-12-28T17:00:00+05:30", now=True), car("karz", listed="2026-12-28T10:28:25+00:00", now=True)]
    assert read(*ANNOUNCED, *rows)[:2] == ("2026-12-21", "2026-12-21T20:47")


def test_a_listing_right_after_the_announcement_is_a_pre_order_nobody_marked():
    assert read(*ANNOUNCED, *WAITING, car("specialist", listed="2026-08-05T10:00:00+02:00"))[3] == "preorder"


def test_one_foreign_shop_alone_is_not_yet_a_confirmation():
    foreign = car("treasured", listed="2026-12-29T03:37:30+08:00")
    assert read(*ANNOUNCED, *WAITING, foreign) == ("2026-12-29", "2026-12-29T01:07", "first seen in shops", "released")
    assert read(*ANNOUNCED, *WAITING, foreign, car("krazy", listed="2026-12-30T10:00:00+05:30", now=True))[2] == "release"
    assert read(*ANNOUNCED, car("kaido", listed="2026-12-24T13:18:05-08:00"))[2] == "release"


def test_mainland_china_comes_first_and_counts_for_the_world():
    china = [car("myminigt-batches", name="", china="2026-12-17T11:37:49+00:00"), car("fanclub", name="", china="2026-12-17T15:32:00+05:30")]
    assert read(*ANNOUNCED, *WAITING, *china) == ("2026-12-17", "2026-12-17T15:32", "release", "released")
    assert read(*ANNOUNCED, car("wiki-minigt", date="2025-01"), car("krazy", listed="2026-12-28T17:00:00+05:30", now=True), *china)[1] == "2026-12-17T15:32"


def test_a_second_batch_in_china_is_a_restock():
    old = [car(shop, listed="2025-06-10T10:00:00+05:30") for shop in ("krazy", "treasured", "anthonys")]
    assert read(car("myminigt", announced="2025-01"), *old, car("fanclub", name="", china="2026-12-17T15:32:00+05:30"))[0] == "2025-06-10"


def test_shops_that_list_early_prove_nothing():
    assert read(*ANNOUNCED, *WAITING, car("mobilegarage", listed="2026-08-09T10:00:00+08:00", eta="2027-Q3"))[3] == "preorder"


def test_an_old_listing_shown_again_has_no_exact_time():
    assert adapters.on_sale_since("2026-03-16T16:32:00+05:30", "2026-12-14T11:47:41+05:30") == ("2026-12-14T11:47:41+05:30", False)
    assert adapters.on_sale_since("2026-12-28T14:22:00+05:30", "2026-12-28T14:26:28+05:30") == ("2026-12-28T14:26:28+05:30", True)
    assert read(*ANNOUNCED, car("303", listed="2026-12-14T11:47:41+05:30", again=True, now=True))[1] is None


def test_japan_gives_exact_days_but_month_ends_are_plans():
    assert read(car("hlj", date="2025-06-12"))[:3] == ("2025-06-12", None, "release")
    shops = [car("krazy", listed="2026-12-28T17:00:00+05:30", now=True), car("supertoys", listed="2026-12-28T14:26:28+05:30", now=True)]
    assert read(*ANNOUNCED, car("hlj", date="2026-11-30"), *shops)[0] == "2026-12-28"
    assert read(*ANNOUNCED, *WAITING, car("hlj", date="2026-11-30"))[3] == "preorder"


def test_cancelled_unless_somebody_sells_it():
    gone = car("wiki-minigt", cancelled=True)
    assert read(gone, *ANNOUNCED)[3] == "cancelled"
    assert read(gone, *ANNOUNCED, car("krazy", listed="2026-12-28T17:00:00+05:30", now=True))[3] == "released"


def test_old_cars_known_only_from_their_announcement_say_so():
    assert read(car("myminigt", announced="2020-05")) == ("2020-05", None, "announced", "released")


def test_newest_first():
    rows = [{"date": "2026-12", "at": None}, {"date": "2026-12-28", "at": "2026-12-28T14:26"}, {"date": "2026-12-28", "at": "2026-12-28T17:00"}, {"date": "2026-Q4", "at": None}, {"date": "2027-Q1", "at": None}, {"date": None, "at": None}]
    assert [r["at"] or r["date"] for r in sorted(rows, key=merge.newest, reverse=True)] == ["2027-Q1", "2026-12-28T17:00", "2026-12-28T14:26", "2026-12", "2026-Q4", None]
