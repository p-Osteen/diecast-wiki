import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import update


def car(id, **more):
    return {"id": id, "c": id, "n": f"Car {id}", "p": 1, **more}


def test_report_says_what_a_visitor_would_notice():
    before = {"Tarmac Works": {"A": car("A", s="preorder"), "B": car("B", p=0), "C": car("C"), "D": car("D")}}
    after = {"Tarmac Works": {"A": car("A"), "B": car("B"), "D": car("D"), "E": car("E", s="preorder", d="2027-Q1")}}
    lines = "\n".join(update.report(before, after))
    assert "1 new\n    Car E  [E]  pre-order, 2027-Q1" in lines
    assert "Car A  [A]  pre-order -> released" in lines
    assert "1 got their first photo\n    Car B" in lines
    assert "merged or hidden)\n    Car C" in lines
    assert "Car D" not in lines


def test_report_when_nothing_changed():
    same = {"Pop Race": {"A": car("A")}}
    assert update.report(same, same) == ["Pop Race: 1 releases, nothing new"]


def test_report_shortens_long_lists():
    lines = update.report({"MINI GT": {}}, {"MINI GT": {str(i): car(str(i)) for i in range(70)}}, limit=60)
    assert lines[-1].strip() == "... and 10 more"


def test_report_accepts_cars_without_a_number():
    lines = update.report({"Pop Race": {}}, {"Pop Race": {"x": {"id": "x", "n": "Dinner car"}}})
    assert lines[-1].strip() == "Dinner car  [no number]  released"
