"""Product codes. Every source writes them differently; this turns all spellings into one.

read(brand, text) returns [(code, [suffix, ...]), ...]: the code identifies the car, the
suffixes say which version of it was listed (steering side, blister, chase, language).
"""
import re

BRANDS = ("MINI GT", "Tarmac Works", "Pop Race", "Almost Real")

# Suffixes a listing adds to a code without it being another car
STEER = {"L": "LHD", "LHD": "LHD", "R": "RHD", "RHD": "RHD"}
PACK = {"BL": "Blister", "BLISTER": "Blister", "B": "Blister", "BOX": "Box", "MJ": "Mijo Exclusives packaging", "BLC": "Blister+Chase",
        "BLK": "Blister", "MJC": "Mijo Exclusives packaging+Chase", "C": "Chase", "CH": "Chase", "CHASE": "Chase"}
LANGUAGE = {"E": "English", "J": "Japanese", "G": "German", "F": "French", "S": "Spanish", "I": "Italian",
            "TC": "Traditional Chinese", "SC": "Simplified Chinese", "D": "Dutch", "SE": "Swedish", "H": None, "CH": "Chase"}

_MINI = re.compile(r"(?<![A-Z0-9])(MGT)?(KHMGT?|KHC|MGTS|MGTAC|MGTOM|MGT|QZ)[\s-]?(\d{2,6})((?:-?(?:LHD|RHD|BLISTER|BLC|BLK|BL|MJC|MJ|CHASE|CH|L|R|C))*)(?![A-Z])"
                   r"((?:-(?:007[A-Z]{0,2}|PV|CASE[\w-]*|\d{1,3}|LB|DAMAGED))*)", re.I)
_BBR = re.compile(r"\bBBR(?:[A-Z]{3})?[\s-]?(64\d{3})\b|\bBBR\s*Models?\b[^#\d]{0,12}#(?:64)?(\d{2,3})\b", re.I)
_MINI_HASH = re.compile(r"\bMINI[\s-]?GT\s+(?:(?:BLISTER|BOX)(?:\s+PACK(?:AGING)?)?\s*)?(?:NO\.?\s*)?(#?)\s?(\d{1,4})(?![\d/:.])", re.I)
_KAIDO_HASH = re.compile(r"\bKAIDO[\s*]*(?:HOUSE)?(?:\s*(?:X|×)\s*MINI\s?GT)?(?:\s*1[:/]64)?\s*#?\s?(?!510\b)(\d{3})(?![\d/:])", re.I)  # "Kaido 510 Wagon" is the Datsun, not a number
_POP = re.compile(r"(?<![A-Z0-9])(PR64|PRDC|PRCC|PRBB|PRSS|PRE|PRT|PRB)[\s-]?(\d{1,4})(?!\d)(?:-?(CHASE|C|WH)(?![A-Z0-9]))?", re.I)
# "PR64-185-GRY": in the first years the middle part was the car (185 = Celica ST185, 86 = AE86, 190 = 190E, 850 = Volvo), not the number 185
_POP_LONG = re.compile(r"(?<![A-Z0-9])(PR64-(?:850|185(?=-(?:WHT?|GRY|BLK|\d))|(?:86|190)(?=-\d\d[A-Z])|[A-Z]+[0-9]*[A-Z]*[0-9]*)-[A-Z0-9]+(?:-[A-Z]{2,})?)(?![A-Z0-9])", re.I)
_POP_WORKS = re.compile(r"(?<![A-Z0-9])W64-?0?(0\d{2})(?!\d)", re.I)  # WORKS, Pop Race's second line
_POP_BM = re.compile(r"(?<![A-Z0-9])(BM64[AB]\d{4}(?!\d)|PR43-[A-Z0-9]+-[A-Z0-9]+|PA64-[A-Z]+-[A-Z0-9]+|PR64R-[A-Z]+-[A-Z0-9]+)", re.I)
_POP_HASH = re.compile(r"\bPOP[\s-]?RACE\s+#?(\d{3})(?=\s*[-–:])", re.I)
_TARMAC = re.compile(r"(?<![A-Z0-9])(T64[A-Z]{0,2}|JC64|CWB64|T43[A-Z]?|T18)[\s-]?(TL\d{3}|F\d{3}|\d{3})[\s-]?([A-Z0-9]{1,12})((?:-(?:B|PV|CHASE|C|BL|\d{1,3}|SET|CASE[\w-]*)(?![A-Z0-9]))*)(?![A-Z0-9])", re.I)
_TARMAC_OLD = re.compile(r"(?<![A-Z0-9-])(T(?:0[1-9]|1[0-9]))-([A-Z0-9]{1,12})(?![A-Z0-9-])", re.I)


def _suffixes(text):
    out = []
    for part in re.findall(r"LHD|RHD|BLISTER|BLC|BLK|BL|MJC|MJ|CHASE|CH|L|R|C|B", text.upper()):
        for label in (STEER.get(part) or PACK.get(part) or "").split("+"):
            if label and label not in out:
                out.append(label)
    return out


def _mini(text, loose):
    found = [(f"BBR{m[1]}" if m[1] else f"BBR64{int(m[2]):03d}", []) for m in _BBR.finditer(text)]
    if found:
        return found
    for m in _MINI.finditer(text):
        kind, number = m[2].upper(), int(m[3])
        if kind in ("KHMG", "KHMGT"):
            code = f"KHMG{number:03d}"
        elif kind in ("MGTS", "KHC"):
            code = f"{kind}{number:04d}"
        elif kind in ("MGTAC", "MGTOM"):
            code = f"{kind}{number:02d}"
        elif kind == "QZ":
            code = f"QZ{number:05d}" if len(m[3]) > 3 else f"QUBE-{number:03d}"  # three digits are the number on the box, not the code (merge.py knows which is which)
        else:
            if len(m[3]) < 3 or number > 9999 and number // 1000 != 64:
                continue
            code = f"BBR{number}" if number // 1000 == 64 else f"MGT{number:05d}"
        suffixes = _suffixes(m[4])
        bond = re.search(r"-007([A-Z]{1,2})\b", m[5] or "", re.I)
        if bond and LANGUAGE.get(bond[1].upper()):
            suffixes.append(LANGUAGE[bond[1].upper()] + ("" if bond[1].upper() == "CH" else " packaging"))
        found.append((code, suffixes))
    if found or not loose:
        return found
    for m in _KAIDO_HASH.finditer(text):
        return [(f"KHMG{int(m[1]):03d}", [])]
    if re.search(r"kaido|qube", text, re.I):
        m = re.search(r"#(\d{3})(?!\d)", text) if re.search("kaido", text, re.I) else None
        return [(f"KHMG{m[1]}", [])] if m else []
    m = _MINI_HASH.search(text)
    # "Mini GT 2019 Honda" is a year, "Mini GT #2019" is a number, and small bare numbers are race numbers
    if m and int(m[2]) and (m[1] or len(m[2]) >= 3) and not (not m[1] and re.match(r"19\d\d|20[0-3]\d", m[2])):
        return [(f"MGT{int(m[2]):05d}", [])]
    return []


# Exclusives that XCarToys, the maker, numbers itself: S19-in88, S1-inWeibo, S43-HEC2025, S-SET3. Its plain numbers (S19-01) are the China box of a PR64 car
_XCAR = re.compile(r"(?<![A-Z0-9-])((?:S\d{1,2}-in[A-Z0-9]+)|(?:[SX]\d{1,2}-(?:HEC|APA\s?xpo|GTSHOW|VDX|CTE)20\d\d)|(?:S-SET[34]))(?![A-Z0-9])(?:\s*\((2nd) issue\))?", re.I)


def _pop(text, loose):
    text = re.sub(r"\bPR64-(?=(?:PRE|PRT|PRB|PRDC)\d)", "", text)  # a shop's "PR64-PRE017-CHASE"
    found = [(f"{m[1]}{' (VDX)' if m[2] or 'vdx' in text.lower() else ' (Beijing)' if m[1].lower() == 's19-in88' else ''}", []) for m in _XCAR.finditer(text)]
    for m in _POP_LONG.finditer(text):
        found.append((m[1].upper(), []))
    for m in _POP_BM.finditer(text):
        found.append((m[1].upper(), []))
    found += [(f"W640{m[1]}", []) for m in _POP_WORKS.finditer(text)]
    rest = _POP_LONG.sub(" ", text)
    for m in _POP.finditer(rest):
        kind, number = m[1].upper(), int(m[2])
        if kind != "PR64" and len(m[2]) < 2:
            continue
        code = f"PR64{number:04d}" if kind == "PR64" else f"{kind}{number:03d}"
        tail = (m[3] or "").upper()
        if tail == "WH":
            code += "-WH"
        found.append((code, ["Chase"] if tail in ("C", "CHASE") else []))
    if not found and loose:
        m = _POP_HASH.search(text)
        if m:
            return [(f"PR64{int(m[1]):04d}", [])]
    return found


def _tarmac(text, loose):
    found = []
    text = re.sub(r"\b(T64[A-Z]{0,2})-00(\d\d)-", r"\1-0\2-", text, flags=re.I)  # "T64-0013-18WTCR28": one zero too many
    for m in _TARMAC.finditer(text):
        line, tool, version = m[1].upper(), m[2].upper(), m[3].upper()
        version = re.sub(r"^0P(?=\d)", "OP", re.sub(r"^(\d\d)R0C(\d)", r"\1ROC\2", version))  # zero typed for O in "Race of Champions"
        if version in ("PV", "SCALE") or line == "T64" and version == "B" and not m[4]:
            continue
        found.append((f"{line}-{tool}-{version}", _suffixes(re.sub(r"-PV|-CASE[\w-]*|-SET", "", (m[4] or "").upper()).replace("-BL", "-BLISTER"))))
    found += [(f"TG-{m[1]}", []) for m in re.finditer(r"\bTG-?(51\d{3})\b", text, re.I)]  # with GreenLight
    if not found:
        found = [(f"{m[1].upper()}-{m[2].upper()}", []) for m in _TARMAC_OLD.finditer(text)]
    return found


_AR = re.compile(r"(?<![A-Z0-9.])(?:AL[MR]|AR-?(?:\d{3}-)?)?([468][1-9]\d{4}(?:\d{3})?|6K\d{7})(?:-\d{1,3})?(?![\d.,])", re.I)


def _almost_real(text, loose):
    # 6-4-0009-001: scale (4 = 1:43, 6 = 1:64, 8 = 1:18), car maker, model, colour. Older codes stop before the colour.
    return [(m[1].upper(), []) for m in _AR.finditer(re.sub(r"(?<=\d)[\s_](?=001\b)", "", text))]


def ar_scale(code):
    return {"4": "1:43", "6": "1:64", "8": "1:18"}.get(code[:1], "1:64")


def read(brand, text, loose=False):
    """All codes in a text. `loose` also accepts shop shorthand such as "Mini GT #1143"."""
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", (text or "").replace("\u0421", "C").replace("\xa0", " "))
    found = {"MINI GT": _mini, "Tarmac Works": _tarmac, "Pop Race": _pop, "Almost Real": _almost_real}[brand](text, loose)
    out = {}
    for code, suffixes in found:
        have = out.setdefault(code, [])
        have.extend(s for s in suffixes if s not in have)
    return list(out.items())


def key(code):
    """Same code whatever the punctuation."""
    return re.sub(r"[^A-Z0-9]", "", code.upper())
