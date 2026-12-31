import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "catalogue"))
import cars  # noqa: E402


@pytest.mark.parametrize("name,expected", [
    ("Porsche 911 GT3 R (992) #77 AO Racing 2025 IMSA Sebring", ("Porsche", "911 (992) GT3 R")),
    ("RWB 930 Purple Chrome", ("Porsche", "RWB 911 (930)")),
    ("LB★WORKS Nissan GT-R (R35) Type 2, Rear Wing ver 3", ("Nissan", "LB WORKS GT-R (R35)")),
    ("LB-Silhouette WORKS GT Nissan 35GT-RR Ver.1 White", ("Nissan", "LB-Silhouette WORKS GT 35GT-RR")),
    ("Nissan LB-Super Silhouette (S15) SILVIA Red", ("Nissan", "LB-Super Silhouette Silvia (S15)")),
    ("Mazda RX-7 VeilSide Fortune Orange Chrome", ("Mazda", "VeilSide Fortune RX-7")),
    ("Ford Mustang Shelby GT500 Grabber Lime", ("Ford", "Mustang Shelby GT500")),
    ("McLaren MCL60 British Grand Prix 2023 Lando Norris", ("McLaren", "MCL60")),
    ("Pagani Imola Blu Argentina", ("Pagani", "Imola")),
    ("Volkswagen T1 TAMIYA Sand Scorcher", ("Volkswagen", "T1 Panel Van / Kombi")),
    ("Brabus 900 Mercedes-Maybach S600 Diamond White", ("Brabus", "Maybach 900")),
    ("Skyline GT-R V8 Drift (Kenmeri) Raw Metal", ("Nissan", "Skyline GT-R V8 Drift (Kenmeri)")),
    ("Toyota Sprinter Trueno AE86 Widebody TRD", ("Toyota", "Sprinter Trueno (AE86)")),
    ("Porsche 911 GT3 R 2026 Shanghai #918 White Rabbit", ("Porsche", "911 GT3 R")),
    ("Volkswagen ID.Buzz #953 Porsche Centrum Gelderland", ("Volkswagen", "ID. Buzz")),
    ("Western Star 49X w/ Racing Transporter Corvette Racing C8.R", ("Western Star", "49X")),
    ("WORKS Nissan Fairlady Z NISMO 380RS Silver", ("Nissan", "Fairlady Z NISMO 380RS (Z33)")),
    ("Something else entirely", ("", "")),
])
def test_identify(name, expected):
    assert cars.identify(name) == expected
