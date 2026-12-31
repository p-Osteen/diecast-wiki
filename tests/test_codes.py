import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "collect"))
import codes  # noqa: E402

CASES = [
    ("MINI GT", "MGT01464-BL", [("MGT01464", ["Blister"])]),
    ("MINI GT", "MGT00857-R", [("MGT00857", ["RHD"])]),
    ("MINI GT", "MGT00293LHDMJ", [("MGT00293", ["LHD", "Mijo Exclusives packaging"])]),
    ("MINI GT", "MGT00773-BLC", [("MGT00773", ["Blister", "Chase"])]),
    ("MINI GT", "MGT01102-BL-CHASE", [("MGT01102", ["Blister", "Chase"])]),
    ("MINI GT", "MGT00909-007J", [("MGT00909", ["Japanese packaging"])]),
    ("MINI GT", "MGT00934-007TC", [("MGT00934", ["Traditional Chinese packaging"])]),
    ("MINI GT", "MGT0442-L", [("MGT00442", ["LHD"])]),
    ("MINI GT", "MGT001141-BL", [("MGT01141", ["Blister"])]),
    ("MINI GT", "MGTKHMG122", [("KHMG122", [])]),
    ("MINI GT", "KHMG276C", [("KHMG276", ["Chase"])]),
    ("MINI GT", "KHMG0185", [("KHMG185", [])]),
    ("MINI GT", "KH\u04210027", [("KHC0027", [])]),
    ("MINI GT", "MGTS0025", [("MGTS0025", [])]),
    ("MINI GT", "QZ00102-BL", [("QZ00102", ["Blister"])]),
    ("MINI GT", "MGT01464-L-100", [("MGT01464", ["LHD"])]),
    ("MINI GT", "PRIX 2ND 2019", []),
    ("MINI GT", "BBRFER64009 Ferrari 812 Competizione", [("BBR64009", [])]),
    ("MINI GT", "BBR Model #6417: Maserati MC12", [("BBR64017", [])]),
    ("MINI GT", "BBR Models #040: Ferrari 599XX EVO", [("BBR64040", [])]),
    ("MINI GT", "MGT64001", [("BBR64001", [])]),
    ("MINI GT", "QZ001", [("QUBE-001", [])]),
    ("Pop Race", "Pop Race X Cartoys 1/64 S19-in88 Skyline GT-R V8 Drift (Hakosuka) VDX 2024", [("S19-in88 (VDX)", [])]),
    ("Pop Race", "S19-in88", [("S19-in88 (Beijing)", [])]),
    ("Pop Race", "S43-HEC2025", [("S43-HEC2025", [])]),
    ("Pop Race", "S19-01", []),
    ("Pop Race", "PR640571", [("PR640571", [])]),
    ("Pop Race", "PR64-0432", [("PR640432", [])]),
    ("Pop Race", "PR64-96", [("PR640096", [])]),
    ("Pop Race", "PR64007", [("PR640007", [])]),
    ("Pop Race", "PR64-PRE006", [("PRE006", [])]),
    ("Pop Race", "PRDC-017", [("PRDC017", [])]),
    ("Pop Race", "PR64-850-PROT", [("PR64-850-PROT", [])]),
    ("Pop Race", "PR64-R8UL-13MGC01", [("PR64-R8UL-13MGC01", [])]),
    ("Pop Race", "PR640617-PV", [("PR640617", [])]),
    ("Pop Race", "PRE036CASEOF12X", [("PRE036", [])]),
    ("Pop Race", "Grand Prix PRO 66G", []),
    ("Tarmac Works", "T64G-073-RE-B", [("T64G-073-RE", ["Blister"])]),
    ("Tarmac Works", "T64G-TL053-GR", [("T64G-TL053-GR", [])]),
    ("Tarmac Works", "T64G012YL", [("T64G-012-YL", [])]),
    ("Tarmac Works", "T64G-F040DR2", [("T64G-F040-DR2", [])]),
    ("Tarmac Works", "T64G-F044-GR1", [("T64G-F044-GR1", [])]),
    ("Tarmac Works", "T64MC-009-24LM46-PV", [("T64MC-009-24LM46", [])]),
    ("Tarmac Works", "JC64-001-RD", [("JC64-001-RD", [])]),
    ("Almost Real", "ALM850602001", [("850602001", [])]),
    ("Almost Real", "AR-002-640009001-71", [("640009001", [])]),
    ("Almost Real", "AR640010001", [("640010001", [])]),
    ("Almost Real", "6K0000201", [("6K0000201", [])]),
    ("Almost Real", "Product# 820807 / 820808", [("820807", []), ("820808", [])]),
    ("Almost Real", "Porsche 911 GT2 2026 LE 300", []),
    ("Tarmac Works", "TG-51084", [("TG-51084", [])]),
    ("Pop Race", "PA64-SGR-GRN", [("PA64-SGR-GRN", [])]),
    ("Pop Race", "PR64R-GOZ-PNK", [("PR64R-GOZ-PNK", [])]),
    ("Tarmac Works", "T12-BL", [("T12-BL", [])]),
    ("Tarmac Works", "T64G-047-84R0C05", [("T64G-047-84ROC05", [])]),
]

LOOSE = [
    ("MINI GT", "Mini GT 1143 - 2025 Porsche 911 (992) GT3 R #77", "MGT01143"),
    ("MINI GT", "Mini GT #318 1:64 Ford Shelby Mustang GT500", "MGT00318"),
    ("MINI GT", "Kaido House X Mini GT #316 Volkswagen T1", "KHMG316"),
    ("MINI GT", "Mini GT Kaido 197 - Nissan Skyline GT-R (R34)", "KHMG197"),
    ("MINI GT", "Mini GT #33 LB Works Nissan GT-R Magic Bronze", "MGT00033"),
    ("MINI GT", "Mini GT 2019 Honda NSX", None),
    ("MINI GT", "Mini GT 1:64 Porsche 911 #77 AO Racing", None),
    ("Pop Race", "Pop Race 096 - Aston Martin Valkyrie", "PR640096"),
    ("Pop Race", "Pop Race 850 Volvo", None),
]


@pytest.mark.parametrize("brand,text,expected", CASES)
def test_read(brand, text, expected):
    assert codes.read(brand, text) == expected


@pytest.mark.parametrize("brand,text,expected", LOOSE)
def test_shop_shorthand(brand, text, expected):
    found = codes.read(brand, text, loose=True)
    assert (found[0][0] if found else None) == expected


def test_key_ignores_punctuation():
    assert codes.key("T64G-012-YL") == codes.key("t64g012yl")


def test_counted_pictures_do_not_change_the_number():
    import adapters
    assert codes.read("Pop Race", adapters.picture_names(["x/POPRace-Dark-PRDC0021.jpg", "x/POPRace-Dark-PRDC0022.jpg"], True))[0][0] == "PRDC002"
    assert codes.read("Tarmac Works", adapters.picture_names(["x/Ferrari348-TC-T64R-082-YL1.jpg"], True))[0][0] == "T64R-082-YL"
    assert codes.read("Tarmac Works", adapters.picture_names(["x/Tarmac-T64G-023-EVA01.jpg", "x/Tarmac-T64G-023-EVA01-b.jpg"], True))[0][0] == "T64G-023-EVA01"
    assert codes.read("Tarmac Works", adapters.picture_names(["x/T64G-F070-OP1.jpg", "x/T64G-F070-OP2.jpg"]))[0][0] == "T64G-F070-OP1"  # other shops: two real numbers


def test_early_pop_race_numbers_are_not_cut_short():
    read = lambda s: [c for c, _ in codes.read("Pop Race", s)]
    assert read("Toyota Celica GT-FOUR ST185 Grey Metallic PR64-185-GRY") == ["PR64-185-GRY"]
    assert read("Safari Rally 1994 Winner #3 PR64-185-94WRC03") == ["PR64-185-94WRC03"]
    assert read("AE86 Macau PR64-86-84M23") == ["PR64-86-84M23"]
    assert read("190E Macau 1991 PR64-190-91M09") == ["PR64-190-91M09"]
    assert read("Skyline R32 Chrome Gold PR64-190") == ["PR640190"]
    assert read("Pandem GR Yaris PR640086") == ["PR640086"]
    assert read("WORKS 1/64 R33 Raw Metal Hong Kong Toy Car Salon W640040") == ["W640040"]


@pytest.mark.parametrize("brand,text,expected", [
    ("Tarmac Works", "Porsche 917 KH 24h Le Mans 1971 Winner #22 CWB64-002-LMRF22", "CWB64-002-LMRF22"),
    ("Tarmac Works", "Tarmac Works 1:64 Ford RS200 Red T64PR-001-RE", "T64PR-001-RE"),
    ("Pop Race", "Works Model Lancer Evolution VI (W64-0021) | 2026 Thailand Diecast Expo", "W640021"),
    ("Pop Race", "WORKS W640041 Nissan 380RS", "W640041"),
    ("Pop Race", "POPRACE 1/43 Audi R8 LMS Bruce Lee 80TH PR43-R8LMS-BL80", "PR43-R8LMS-BL80"),
    ("Pop Race", "CHASE CAR Pandem GR Yaris PR64-PRE017-CHASE", "PRE017"),
])
def test_numbers_that_used_to_be_overlooked(brand, text, expected):
    assert codes.read(brand, text)[0][0] == expected
