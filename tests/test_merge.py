import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools", d) for d in ("collect", "catalogue")]
import merge  # noqa: E402

SHOPS = ["metro", "hlj", "treasured", "livecar"]


def listing(source, name, code="", **more):
    return {"source": source, "brand": more.pop("brand", "Tarmac Works"), "code": code, "name": name, "title": name, "url": f"https://example.org/{source}", "images": [], "versions": [], "maker": "", "barcode": "", **more}


def names(rows):
    return [r["name"] for r in merge.merge(rows)[0]]


def test_a_car_without_a_number_is_not_lost_because_another_colour_has_nearly_the_same_name():
    rows = [listing(s, "Ford RS200 White", "T64P-001-WH") for s in SHOPS] + [listing(s, "Ford RS200 Red") for s in SHOPS[:2]]
    assert sorted(names(rows)) == ["Ford RS200 Red", "Ford RS200 White"]


def test_a_chase_car_does_not_name_the_regular_car():
    rows = [listing(s, "BMW 3.0 CSL White", "MGT00863", brand="MINI GT") for s in SHOPS[:2]]
    rows.append(listing("livecar", "BMW 3.0 CSL Chrome Silver", "MGT00863", brand="MINI GT", title="CHASE CAR 1/64 BMW 3.0 CSL Chrome Silver", versions=["Chase"], images=["https://example.org/x.jpg"]))
    car, = merge.merge(rows)[0]
    assert "White" in car["name"] and len(car["chase"]) == 1 and not car["pictures"]


def test_the_scale_comes_from_the_title():
    assert merge.said_scale({"title": "1/43 Audi R8 LMS Macau 2017 #1"}) == "1:43"
    assert merge.said_scale({"title": "Porsche 911 1:64 #18"}) == "1:64"
