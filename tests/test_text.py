import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "collect"))
import text  # noqa: E402


@pytest.mark.parametrize("raw,year,expected", [
    ("January 2018", None, "2018-01"), ("Jul 2021", None, "2021-07"), ("September2025", None, "2025-09"), ("Q3 2022", None, "2022-Q3"),
    ("2027/06/30", None, "2027-06-30"), ("2018-12", None, "2018-12"), ("JAN", 2017, "2017-01"), ("2019", None, "2019"), ("TBA", None, None),
    ("September 2017 Release 1", None, "2017-09"), ("Q1", 2026, "2026-Q1"), ("", 2024, None),
])
def test_date(raw, year, expected):
    assert text.date(raw, year) == expected


def test_eta_ignores_race_years():
    assert text.eta("ETA Release Date: Q4 2027 (This is an estimate only)") == "2027-Q4"
    assert text.eta("Expected Arrival (ETA): JUNE 2027") == "2027-06"
    assert text.eta("Porsche 911 GT3 R 2024 IMSA Daytona 24 Hrs") is None


def test_limited():
    assert text.limited("Limited to 250 pcs") == 250
    assert text.limited("Limited Edition to 6960 pieces Worldwide") == 6960
    assert text.limited("Limited edition 1:64 scale die-cast model") is None


def test_exclusive():
    assert text.exclusive("MALAYSIA / INDONESIA Exclusive") == "Malaysia / Indonesia exclusive"
    assert text.exclusive("Mijo / USA Exclusive") == "Mijo exclusive (USA)"
    assert text.exclusive("RX-7 Tokyo Auto Salon 2024 Exclusive") == "Tokyo Auto Salon 2024"
    assert text.exclusive("RX-7 Tokyo Auto Salon 2024") is None  # a livery, not an exclusive
    assert text.exclusive("Hong Kong ToySoul", note=True) == "Toysoul"
    assert text.exclusive("[ HK Exclusive ]") == "Hong Kong exclusive"
    assert text.exclusive("Porsche 911") is None


@pytest.mark.parametrize("raw,expected", [
    ("[PRE-ORDER] MINI GT Nissan LB-Super Silhouette (S15) SILVIA Red Retro Liberty Walk Blister Packaging MGT01464-BL 1/64 Diecast", "Nissan LB-Super Silhouette (S15) SILVIA Red Retro Liberty Walk"),
    ("Pop Race 096 - Aston Martin Valkyrie", "Aston Martin Valkyrie"),
    ("Mini GT - Porsche 911 (992) Dakar Rallye Design Package 74 2024 - Scala 1/64 MGT01009-L", "Porsche 911 (992) Dakar Rallye Design Package 74 2024"),
    ("1/64 Nissan S-Cargo Red - Tarmac Works GLOBAL64", "Nissan S-Cargo Red"),
    ("(T64G-024-BL) - VERTEX Toyota Mark II JZX100 (Blue Metallic)", "VERTEX Toyota Mark II JZX100 (Blue Metallic)"),
    ("Mini GT Blister #1060: Porsche 911 (992) GT3 RS Weissach Package Guards Red", "Porsche 911 (992) GT3 RS Weissach Package Guards Red"),
    ("Tarmac Works 1/64 LB-Works Toyota Supra (A90)Black", "LB-Works Toyota Supra (A90) Black"),
    ("Mitsubishi Lancer Evolution IIIHong Kong Beijing Rally 1996 WinnerAri Vatanen", "Mitsubishi Lancer Evolution III Hong Kong Beijing Rally 1996 Winner Ari Vatanen"),
    ("McLaren 720S LB-Works Purple", "McLaren 720S LB-Works Purple"),
])
def test_name(raw, expected):
    assert text.name(raw) == expected
