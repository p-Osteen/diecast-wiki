import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "catalogue"))
import categories as c  # noqa: E402


def kind(brand, code, words="", groups=(), where=None, limited=None):
    return c.type_of(brand, code, words, set(groups), where, limited)


@pytest.mark.parametrize("args,expected", [
    (("MINI GT", "MGT00001"), "Regular"),
    (("MINI GT", "MGT00719", "Salao DieCast Dinner 2024"), "Dinner car"),
    (("MINI GT", "MGT00410", "Black Chrome Director's Gift"), "Gift car (not for sale)"),
    (("MINI GT", "24OEM04", "IMSA Gift version for pilot and crew"), "Gift car (not for sale)"),
    (("MINI GT", "22OEM54"), "OEM and dealer model"),
    (("MINI GT", "DM001A"), "Custom build"),
    (("MINI GT", "MGT00048", "", (), "Mijo exclusive (USA)"), "Exclusive"),
    (("MINI GT", "MGT00671", "", ("EXPO 1",)), "Event exclusive"),
    (("Tarmac Works", "T64G-074-GY", "TOC Members Only Model"), "Members only"),
    (("Pop Race", "PR640216", "Macau Dinner 2024"), "Dinner car"),
    (("Pop Race", "PRB001"), "Event exclusive"),
    (("Pop Race", "PRT004"), "Exclusive"),
])
def test_kind(args, expected):
    assert kind(*args) == expected


@pytest.mark.parametrize("brand,code,expected", [
    ("Tarmac Works", "T64G-073-RE", "GLOBAL64"), ("Tarmac Works", "T64R-076-RE", "ROAD64"), ("Tarmac Works", "T64-077-99MGP53", "HOBBY64"), ("Tarmac Works", "T64MC-009-24LM46", "COLLAB64"),
    ("Tarmac Works", "T64T-TL001-CC", "TRUCKS64"), ("Pop Race", "PRDC001", "Dark Chrome"), ("Pop Race", "PRE020", "Enigma"), ("Almost Real", "640009001", "AR Box 1:64"), ("Almost Real", "820120", "Almost Real 1:18"),
    ("MINI GT", "KHMG324", "Kaido House"), ("MINI GT", "BBR64001", "BBR × MINI GT"), ("MINI GT", "MGT01000", None),
])
def test_range(brand, code, expected):
    assert c.range_of(brand, code, "", [], set()) == expected


def test_every_kind_has_a_place():
    for brand in ("MINI GT", "Pop Race"):
        for t in c.BRANDS[brand]["types"]:
            assert c.BY_TYPE[t] in c.BRANDS[brand]["ranges"]


def test_partners():
    assert c.partners_of("Tarmac Works", "T64S-017-MG", "Porsche 911 RSR Martini", []) == ["Schuco"]
    assert "Tarmac Works" in c.partners_of("MINI GT", "MGT00145", "LB★WORKS Nissan GT-R", ["MINI GT x TARMAC / TarmacWorks Exclusive"])
    assert "BBR Models" in c.partners_of("Almost Real", "", "BBR x Almost Real Ferrari F80", [])
