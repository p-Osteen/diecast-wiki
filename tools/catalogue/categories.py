"""Each maker sorts its releases differently, so each has its own ranges and its own kinds of release."""
import re

# id, name shown, file name, ranges, kinds of release. The order here is the order of the filters.
BRANDS = {
    "MINI GT": {"id": "minigt", "ranges": ["Regular releases", "Limited editions", "Special editions", "Exclusives", "Event exclusives", "Dinner cars", "Gift cars", "Charity cars", "OEM models", "Kaido House", "James Bond 007", "BBR × MINI GT", "Qube Carz", "Sets", "Custom builds"],
                "types": ["Regular", "Limited edition", "Special edition", "Exclusive", "Event exclusive", "Dinner car", "Gift car (not for sale)", "Charity car", "OEM and dealer model", "Custom build"]},
    "Tarmac Works": {"id": "tarmac", "ranges": ["HOBBY64", "HOBBY64+", "GLOBAL64", "ROAD64", "COLLAB64", "TRUCKS64", "HOBBY43", "HOBBY18"],
                     "types": ["Regular", "Special edition", "Exclusive", "Event model", "Dinner car", "Members only"]},
    "Pop Race": {"id": "poprace", "ranges": ["Regular releases", "Limited editions", "Special editions", "Exclusives", "Event exclusives", "Dinner cars", "Enigma", "Dark Chrome", "TS Exclusives", "Convention series", "WORKS"],
                 "types": ["Regular", "Limited edition", "Special edition", "Exclusive", "Event exclusive", "Dinner car"]},
    "Almost Real": {"id": "almostreal", "ranges": ["AR Box 1:64", "Kaizo 1:64", "Almost Real 1:43", "Almost Real 1:18"],
                    "types": ["Regular", "Limited edition", "Exclusive", "Event exclusive"]},
}

# MINI GT and Pop Race have no name for their ordinary cars, so those are sorted by the kind of release
BY_TYPE = {"Regular": "Regular releases", "Limited edition": "Limited editions", "Special edition": "Special editions", "Exclusive": "Exclusives", "Event exclusive": "Event exclusives", "Dinner car": "Dinner cars",
           "Gift car (not for sale)": "Gift cars", "Charity car": "Charity cars", "OEM and dealer model": "OEM models", "Custom build": "Custom builds"}

# Joint releases: who else's name is on the box
PARTNERS = [
    ("Kaido House", r"\bkaido\s?.?\s?house"), ("MINI GT", r"\bmini\s?-?gt\b"), ("Tarmac Works", r"\btarmac\b"), ("Pop Race", r"\bpop\s?-?race\b"), ("Almost Real", r"\balmost[\s-]?real\b"),
    ("BBR Models", r"\bBBR\b"), ("Schuco", r"\bschuco\b"), ("Minichamps", r"\bminichamps\b"), ("Kyosho", r"\bkyosho\b"), ("J Collection", r"\bj[\s-]?collection\b"), ("GreenLight", r"\bgreen\s?light\b"),
    ("EBBRO", r"\bebbro\b"), ("Tiny", r"\btiny\b"), ("PARA64", r"\bpara\s?64\b"), ("BM Creations", r"\bbm creations\b"), ("IXO", r"\bixo\b"), ("WERK83", r"\bwerk\s?83\b"),
    ("Enigma", r"\benigma\b"), ("Tokyo Station", r"\bts exclusives?\b|\btokyo station\b"), ("Lamley Group", r"\blamley\b"), ("Legion of Racers", r"\blegion of racers?\b"),
    ("Mooneyes", r"\bmoon\s?eyes\b|\bmoon equipped\b"), ("Hello Kitty", r"\bhello kitty\b|\bsanrio\b"), ("Mr. Men Little Miss", r"\bmr\.?\s?men\b|\blittle miss\b"), ("Peanuts", r"\bpeanuts\b|\bsnoopy\b|\bwoodstock\b"),
    ("One Piece", r"\bone piece\b"), ("Evangelion", r"\bEVA\b|\bevangelion\b"), ("Tamiya", r"\btamiya\b"), ("BAPE / AAPE", r"\bb\.?a\.?p\.?e\b|\baape\b|bathing a(?:pe|re)"), ("Coca-Cola", r"\bcoca[\s-]?cola\b|\bsprite\b|\bfanta\b"),
    ("Shmee150", r"\bshmee"), ("Jon Sibal", r"\bjon\s?sibal\b"), ("Joshua Vides", r"\bjoshua vides\b"), ("Sean Wotherspoon", r"\bwotherspoon\b"), ("New York Sunshine", r"\bnew york sunshine\b|\bNYS\b"),
    ("Larry Chen", r"\blarry chen\b"), ("DGK", r"\bDGK\b"), ("Anti Social Social Club", r"\banti[\s-]?social\b"), ("illest", r"\billest\b"), ("Rat Fink", r"\brat fink\b"), ("Billionaire Boys Club", r"\bbillionaire boys\b"),
    ("Shell", r"\bshell\b"), ("Forza Horizon", r"\bforza\b"), ("Disney", r"\bdisney\b"), ("Bobshark", r"\bbobshark\b"), ("Black Crow Customs", r"\bblack crow\b"), ("Auto Finesse", r"\bauto finesse\b"), ("Good On", r"\bgood on\b"),
]
PARTNERS = [(name, re.compile(words, re.I)) for name, words in PARTNERS]

DINNER = re.compile(r"\bdinner\b", re.I)
GIFT = re.compile(r"director.{0,2}s gift|\bgift car\b|dealer gift|not for sale|gift version|(?:as|special) a? ?gift|friends?\s*(?:and|&|/|\+)\s*famil|famil\w+\s*(?:and|&|/|\+)\s*friends?", re.I)
CHARITY = re.compile(r"\bcharity\b|\bmini gt give\b|make-?a-?wish|susan g", re.I)
SEASONAL = re.compile(r"\bchristmas\b|\bx-?mas\b|chinese new year|lunar new year|valentine", re.I)
MEMBERS = re.compile(r"members? only|owners club|\bTWOC\b", re.I)
SPECIAL = re.compile(r"\bspecial edition\b|\banniversary\b", re.I)
SHOW = re.compile(r"salon|xpo|festival|show|toy ?soul|ACGHK|convention|salão|con madrid|TMCS|meet|event|messe|fair|comic|exhibition|supercon|\bHEC\b|\bCTE\b|presentation version", re.I)
CUSTOM_CODE = re.compile(r"^(?:DM\d|DBW|DC\d|D\d|KHC|JS\d|M\d\d$|BR\d|C1\d)")
OEM_CODE = re.compile(r"OEM|^ST\d|^KWAM|^63-|^LMP|^BMW23")


def range_of(brand, code, name, lines, groups):
    if brand == "MINI GT":
        if CUSTOM_CODE.match(code) or "CUSTOM MODEL" in groups:
            return "Custom builds"
        if code.startswith("KHMG"):
            return "Kaido House"
        if code.startswith("BBR"):
            return "BBR × MINI GT"
        if code.startswith(("QZ", "QUBE")):
            return "Qube Carz"
        if code.startswith("MGTS"):
            return "Sets"
        if OEM_CODE.search(code):
            return "OEM models"
        return "James Bond 007" if "007 Movie Car" in groups or re.search(r"\b007\b|james bond", name, re.I) else None
    if brand == "Tarmac Works":
        if re.match(r"T64(?:S|MC|K)-|JC64|CWB64|TG-", code):
            return "COLLAB64"
        for prefix, line in (("T64G", "GLOBAL64"), ("T64R", "ROAD64"), ("T64T", "TRUCKS64"), ("T64P", "HOBBY64+"), ("T43", "HOBBY43"), ("T18", "HOBBY18")):
            if code.startswith(prefix):
                return line
        said = " ".join(lines).upper()
        return "COLLAB64" if "COLLAB64" in said else "HOBBY64"
    if brand == "Pop Race":
        if code.startswith("W640") or re.match(r"works\b", name, re.I):
            return "WORKS"
        return {"PRE": "Enigma", "PRDC": "Dark Chrome", "PRT": "TS Exclusives", "PRB": "Convention series"}.get(re.match(r"[A-Z]+", code or "X")[0])
    return "Kaizo 1:64" if code.startswith("6K") else {"4": "Almost Real 1:43", "8": "Almost Real 1:18"}.get(code[:1], "AR Box 1:64")


def type_of(brand, code, words, groups, where, limited):
    """`words` is everything trustworthy that was written about the release, `where` what it was exclusive to."""
    types = BRANDS[brand]["types"]
    if brand == "MINI GT" and (CUSTOM_CODE.match(code) or "CUSTOM MODEL" in groups):
        return "Custom build"
    if DINNER.search(words) and "Dinner car" in types:
        return "Dinner car"
    if brand == "MINI GT":
        if GIFT.search(words) or "DIRECTOR'S GIFT" in groups:
            return "Gift car (not for sale)"
        if CHARITY.search(words) or "CHARITY EVENT SPECIAL" in groups:
            return "Charity car"
        if OEM_CODE.search(code):
            return "OEM and dealer model"
    if brand == "Tarmac Works" and MEMBERS.search(words):
        return "Members only"
    event = where and SHOW.search(where) or groups & {"EXPO", "EXPO 1", "EXPO 2"} or brand == "Pop Race" and code.startswith("PRB") or brand == "Tarmac Works" and re.search(r"\| ?events? ?(?:\||$)", words, re.I)
    if event:
        return "Event model" if brand == "Tarmac Works" else "Event exclusive"
    if where is not None or groups & {"REGULAR EXCLUSIVE PRODUCT", "EXCLUSIVE", "Regional Exclusive Items"} or code.startswith("PRT") or re.match(r"BL\d", code):
        return "Exclusive"
    if "Special edition" in types and (SEASONAL.search(words) or "REGULAR GIFT BOX" in groups or brand != "MINI GT" and SPECIAL.search(words)):
        return "Special edition"
    if "Limited edition" in types and (limited or groups & {"LIMITED EDITION", "Limited Edition", "BLKLTD", "LTDEDN"}):
        return "Limited edition"
    return "Regular"


def partners_of(brand, code, titles, notes):
    """Names in a title count. A wiki's note only counts when it reads like a joint release ("MINI GT x TARMAC")."""
    words = titles + " | " + " | ".join(n for n in notes if re.search(r"\sx\s|×|exclusive", n, re.I))
    found = [name for name, pattern in PARTNERS if name != brand and pattern.search(words)]
    for prefix, name in (("KHMG", "Kaido House"), ("BBR", "BBR Models"), ("T64S", "Schuco"), ("T64MC", "Minichamps"), ("T64K", "Kyosho"), ("JC64", "J Collection"), ("CWB64", "Curitiba64"), ("TG-", "GreenLight"), ("PRE", "Enigma"), ("PRT", "Tokyo Station"), ("PA64", "PARA64"), ("BM64", "BM Creations")):
        if code.startswith(prefix) and name not in found:
            found.insert(0, name)
    return found
