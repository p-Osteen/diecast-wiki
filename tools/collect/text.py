"""Reading dates, run sizes and exclusives out of free text, and tidying product names."""
import datetime
import html
import re

MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_MONTH = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_YEAR = r"(20[12]\d)"
THIS_YEAR = datetime.date.today().year


def date(text, year=None):
    """'2027-06-30', '2027-06', '2027-Q2' or '2027', as exact as the text allows. None when there is no date."""
    t = re.sub(r"\s+", " ", str(text or "")).strip().lower()
    if not t:
        return None
    if m := re.search(rf"\b{_YEAR}[-/.](\d\d?)[-/.](\d\d?)\b", t):
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if 1 <= int(m[2]) <= 12 and 1 <= int(m[3]) <= 31 else m[1]
    if m := re.search(rf"\b{_YEAR}[-/.](\d\d?)\b", t):
        return f"{m[1]}-{int(m[2]):02d}" if 1 <= int(m[2]) <= 12 else m[1]
    if m := re.search(rf"\b{_MONTH}\.?,?\s*(?:\d{{1,2}}(?:st|nd|rd|th)?,?\s+)?{_YEAR}", t):
        return f"{m[2]}-{MONTHS[m[1][:3]]:02d}"
    if m := re.search(rf"\b{_YEAR}\s*{_MONTH}\b", t):
        return f"{m[1]}-{MONTHS[m[2][:3]]:02d}"
    if m := re.search(rf"\bq([1-4])[\s,/-]*{_YEAR}", t) or re.search(rf"\b([1-4])(?:st|nd|rd|th)? quarter(?: of)? {_YEAR}", t):
        return f"{m[2]}-Q{m[1]}"
    if m := re.search(rf"\b{_YEAR}[\s,/-]*q([1-4])\b", t):
        return f"{m[1]}-Q{m[2]}"
    if year and (m := re.search(rf"\b{_MONTH}\b", t)):
        return f"{year}-{MONTHS[m[1][:3]]:02d}"
    if year and (m := re.search(r"\bq([1-4])\b", t)):
        return f"{year}-Q{m[1]}"
    if m := re.search(rf"(?<!\d){_YEAR}(?!\d)", t):
        return m[1]
    return str(year) if year else None


def eta(text):
    """The arrival a shop promises for a pre-order. Only read next to words such as ETA, never from the name."""
    t = re.sub(r"\s+", " ", text or "")
    m = re.search(r"\b(?:ETA|expected|estimated|scheduled|arriv\w+|release(?:\s+date)?|releasing|ship(?:s|ping|ment)?|available|deliver\w+)\b[^.;|]{0,60}?"
                  rf"((?:{_MONTH}|Q[1-4])\.?[\s,/-]*{_YEAR}|{_YEAR}[\s,/-]*(?:Q[1-4]))", t, re.I)
    return date(m[1]) if m else None


def limited(text, prose=False):
    """Pieces made, when a source states them. In a shop's description (`prose`) the word pieces is required: "limited to 112 units" is usually the real car."""
    t = re.sub(r"\s+", " ", text or "")
    if prose:
        m = re.search(r"limited(?:\s+\w+){0,4}?\s+to\s+(?:only\s+)?([\d,.]{2,7})\s*(?:pcs|pieces|sets)\b|\b([\d,.]{2,7})\s*(?:pcs|pieces)\b[^.]{0,25}(?:worldwide|limited|produced)", t, re.I)
        digits = re.sub(r"\D", "", (m[1] or m[2])) if m else ""
        return int(digits) if digits and 50 <= int(digits) <= 50000 else None
    for p in (r"limited(?:\s+\w+){0,4}?\s+to\s+(?:only\s+)?([\d,.]{2,7})\s*(?:pcs|pieces|units|pc|sets|worldwide|only)?",
              r"\b([\d,.]{2,7})\s*(?:pcs|pieces|units)\b[^.]{0,25}(?:worldwide|limited|only|made|produced)",
              r"\bLE\s?(\d{2,5})\b(?!\s*mans)",
              r"limited[^.]{0,20}?\b([\d,.]{2,7})\s*(?:pcs|pieces|units|sets)\b"):
        if m := re.search(p, t, re.I):
            digits = re.sub(r"\D", "", m[1])
            if digits and 50 <= int(digits) <= 50000 and not re.fullmatch(r"(19|20)\d\d", m[1]):
                return int(digits)
    return None


REGIONS = (r"USA?|U\.S\.A?\.?|North America|China|Hong Kong|HK|Japan|Malaysia|Indonesia|Thailand|Singapore|Philippines|Taiwan|Korea|Macau|Vietnam|India|Australia|"
           r"Europe(?:an)?|EU|UK|Germany|France|Italy|Mexico|Brazil|Canada|Asia|Middle East|Spain")


def exclusive(text, note=False):
    """What an exclusive was exclusive to, e.g. 'Malaysia exclusive', 'Mijo exclusive (USA)', 'Tokyo Auto Salon 2024'. '' when only 'exclusive' is said.

    A show in a car's name is often just its livery, so it only counts next to a word such as
    exclusive or event, or in a wiki's note about the release (`note`)."""
    t = re.sub(r"\s+", " ", html.unescape(text or ""))
    if re.search(r"\bmijo\b.{0,12}\bexclusive", t, re.I):
        return "Mijo exclusive (USA)"
    if m := re.search(r'\bToys\W?R\W?Us\b(?:\s+Japan)?', t, re.I):
        return 'Toys"R"Us Japan'
    if m := re.search(rf"\b7[\s-]?(?:eleven|11)\b(?:\s+({REGIONS}))?(?:\s+{_YEAR})?", t, re.I) if re.search(r"exclusive|special edition|\bfor 7", t, re.I) else None:
        return "7-Eleven" + (f" {tidy_caps(m[1])}" if m[1] else "") + (f" {m[2]}" if m[2] else "")
    if m := re.search(rf"\b((?:{REGIONS})(?:\s*(?:/|&|and|,)\s*(?:{REGIONS}))*)\s+(?:special\s+)?(?:limited\s+)?(?:edition\s+)?(?:market\s+)?(?:event\s+)?exclusive", t, re.I):
        where = re.sub(r"\s*(/|&|,)\s*", r" \1 ", tidy_caps(m[1])).replace(" , ", ", ")
        return {"HK": "Hong Kong", "U.S.A.": "USA", "US": "USA", "japan": "Japan"}.get(where, where) + " exclusive"
    if m := re.search(rf"\bexclusive(?:ly)?\s+(?:to|for|in|at|from)\s+(?:the\s+)?([A-Z][\w&'’.\- ]{{2,40}}?)(?=[.,;()|]|$|\s+(?:only|in|and|limited)\b)", t):
        return m[1].strip()
    special = note or re.search(r"\bexclusive|\bevent\b|\blimited\b|\bedition\b|\bdinner\b|\b(?:HEC|CTE|IDE|MDX|HKTCS|TDE|PDX|TAS|TASHK|TMCS|ATS|APA\s?XPO|ACGHK)\s*(?:20)?\d\d|exhibition|presentation version", t, re.I)
    for name, pattern in EVENTS if special else ():
        if m := re.search(pattern, t, re.I):
            year = re.search(rf"{_YEAR}", t[m.start():m.end() + 8]) or re.search(rf"{_YEAR}\s*$", t[:m.start()])
            city = re.match(r"\s+(Hong Kong|Kuala Lumpur|Taiwan)\b", t[m.end():]) if name == "MiniCar Festival" else None
            if city and not year:
                year = re.match(rf"\s+{_YEAR}", t[m.end() + len(city[0]):])
            return name + (f" {city[1]}" if city else "") + (f" {year[1]}" if year else "")
    if note and (m := re.search(r"(?:^|[|/\]])\s*([A-Z][\w'&.★ -]{1,38}?)\s+(?:Exclusive|exclusive)\b", t)) and not re.search(r"^(?:event|limited|the|an?|meant)\b|\d{5}", m[1], re.I):
        return m[1].strip()
    return "" if re.search(r"\bexclusive\b", t, re.I) else None


# Fairs and shows that have had their own models
EVENTS = [
    ("Shizuoka Hobby Show", r"\bShizuoka Hobby Show\b"), ("Hobby Expo China", r"\bHEC\b(?:\s*20\d\d)?"), ("China Toy Expo", r"\bCTE\b(?:\s*20\d\d)?|\bChina Toy(?: Car)? Expo\b(?:\s*20\d\d)?"), ("APA Expo", r"\bAPA\s?X?-?(?:XPO|expo)\b(?:\s*20\d\d)?"), ("Amazing Toy Show", r"\bAmazing Toy Show\b|\bATS\s*20\d\d"), ("Cool Car Show", r"\bCool Car Show\b"), ("Thailand Diecast Expo", r"\bTDE\s*20\d\d"), ("Philippine Diecast Expo", r"\bPDX\s?(?:20\d\d)?\b|\bPhilippines? (?:Diecast )?Expo\b(?:\s*20\d\d)?"), ("Tokyo Auto Salon Hong Kong", r"\bTASHK\b(?:\s*20\d\d)?|\bTokyo Auto Salon Hong Kong\b(?:\s*20\d\d)?"), ("Exotics on Broadway", r"\bExotics on Broadway\b"), ("TMCS Singapore", r"\bTMCS Singapore\b(?:\s*20\d\d)?"), ("NISMO Festival", r"\bNISMO Festival\b"), ("Australian Diecast Expo", r"\bAustralian Diecast Expo\b"), ("Salão Diecast Brasil", r"\bSal[aã]o Die\s?cast\b"),
    ("Essen Motor Show", r"\bEssen Motor Show\b"), ("Diecast Con Madrid", r"\bDiecast Con Madrid\b"), ("Tokyo Auto Salon Kuala Lumpur", r"\bTokyo Auto Salon Kuala Lumpur\b"), ("TMCS Malaysia", r"\bTMCS\b"), ("Vintage Diecast Exhibition", r"\bVDX\b"),
    ("Diecast Super Convention", r"\bSuper\s?con\b(?:.{0,12}20\d\d)?|\bDiecast Super Convention\b"), ("Vancouver Meet", r"\bVancouver\b.{0,16}(?:Meet|Edition|Event)|\bEvent Vancouver\b"), ("Los Angeles event", r"\bSpecial Event Los Angeles\b"),
    ("Tokyo Auto Salon", r"\bTokyo Auto Salon\b(?:\s*20\d\d)?|\bTAS\s*'?20[12]\d"), ("Osaka Auto Messe", r"\bOsaka Auto Messe\b"),
    ("Hong Kong Toy Festival", r"\bHong Kong Toys? Festival\b"), ("ACGHK", r"\bACG\s?HK\b|\bAni-?Com|Animation-Comic-Game Hong Kong"),
    ("Toysoul", r"\bToy\s?soul\b"), ("Hong Kong ToyCar Salon", r"\bHong Kong Toy\s?Car Salon\b|\bHKTCS\b"), ("Toy Car Salon Macau", r"\bToy\s?Car Salon Macau\b"),
    ("Malaysia Diecast Expo", r"\bMalaysia Diecast Expo\b|\bMDX\b"), ("MiniCar Festival", r"\bMini\s?Car Festival\b"),     ("Indonesia Diecast Expo", r"\bIndonesia Diecast Expo\b|\bIDE\s*20[12]\d"), ("Bangkok Auto Salon", r"\bBangkok (?:International )?Auto Salon\b"), ("SEMA Show", r"\bSEMA\b"),
    ("Nürnberg Toy Fair", r"\bN(?:ü|ue|u)r(?:n|em)berg (?:Spielzeugmesse|Toy Fair)\b|\bSpielwarenmesse\b"), ("Wonder Festival", r"\bWonder Festival\b"), ("Taipei Game Show", r"\bTaipei\b.{0,12}(?:Expo|Show|Festival)"),
    ("Tokyo Comic Con", r"\bTokyo Comic Con\b"), ("Shanghai Comic Con", r"\bSHCC\b"), ("Thailand Toy Expo", r"\bThailand Toy Expo\b"), ("Hobby Expo China", r"\bHobby Expo China\b"),
    ("Hong Kong Auto Show", r"\bHong Kong (?:International )?Auto Show\b"), ("Philippines Diecast Expo", r"\bManila\b.{0,12}Expo\b"), ("Vietnam Diecast Expo", r"\bVi[eê]t\s?nam(?:e)? Diecast Expo\b|\bVNDX\b"), ("Canadian Diecast Expo", r"\bCanad(?:a|ian) Diecast Expo\b|\bCDX\b"),
    ("Singapore Diecast Collectors Convention", r"\bSingapore Diecast Collectors Convention\b|\bSDCC\b"), ("Stance Garage Taiwan", r"\bStance\s?garage Taiwan\b|\bSGT\s?VII\b|\bSGT7\b"), ("GT Show", r"\bGT Show\b"), ("Salão Diecast Brasil", r"\bSal[aã]o Diecast\b"),
]

PREORDER = re.compile(r"\bpre[\s-]?orders?\b|\bcoming soon\b|\b预订|\bPO\b(?=\s*[-:)\]])", re.I)
# Not a car: clothing, cards, spare parts, cases, dioramas, mystery boxes, damaged goods, deposits, sold as a lot
SKIP = re.compile(
    r"\b(?:t-?shirts?|tee|sweatshirts?|hoodies?|jackets?|caps?\b(?!\s*racing)|hat|socks|keyrings?|key ?chains?|lanyards?|stickers?|decals?|posters?|art print|canvas|mug|tote|backpack|towel|"
    r"trading cards?|tarmac cards?|hobby box|blaster box|card box|plush|bag charm|acrylic|display (?:case|box|stand)|illumicase|mystery|blind bag|random|damaged?|loose mint|open(?:ed)? box|"
    r"case only|empty box|gift card|deposit only|balance payment|bundle|diorama|garage tent|\btent\b|figures? set|figurines?|parking lot|traffic cones?|wheels? set|rims?(?: with|\b)|"
    r"carabiner|puzzle|notebook|membership|ticket|air ?freshener|umbrella|pins?\b|patch(?:es)?|catalog(?:ue)?|magazine|protector (?:pack|case)|wooden|tool box|mouse ?pad|desk mat)\b", re.I)
KEEP = re.compile(r"\b(?:with|w/|\+|incl\w*)\s.{0,30}figure", re.I)

_NOISE = [
    r"^\W*(?:distribution|dealer)\s*-\s*", r"\(?\s*approx\.? release date\b.*$", r"\*{2,}[^*]*\*{2,}", r"\bchase cars? (?:are|is) randomly packed\b", r"\bhobby64\+",
    r"[\[(*{]*\s*\bpre[\s-]?orders?\b\s*[\])*}]*\s*[:|-]?", r"\bETA\b[^|()\]]{0,30}?(?:20[12]\d|Q[1-4])\b", r"\(?\bchance of chase\b!?\)?", r"\b(?:factory )?sealed\b", r"\bfree shipping\b",
    r"\b(?:1\s?[:/]\s?64|1-64|scala 1/64)(?:th)?(?:\s+scale)?(?:\s+model\s+car)?\b", r"\bscale model car\b", r"\bdie-?cast(?:\s+(?:model|car|cars|scale|toy|metal))*\b(?:\s+model)?",
    r"\(?\bbl(?:is|si)ter(?:\s+(?:pack(?:aging)?|version|card))?\)?", r"\(?\bbox(?:ed)?\s+(?:pack(?:aging)?|version)\)?", r"\(box\)|\[box\]", r"\b(?:english|japanese|german|french|spanish|italian|chinese) packaging\b",
    r"[-–]?\s*\bmijo exclusives?\b(?:\s+(?:usa?|packaging))?", r"\blimited edition(?: to [\d,]+ pieces(?: worldwide)?)?\b", r"\b[\d,]+\s*(?:pcs|pieces) worldwide\b",
    r"\bmodel car\b", r"\bnew release\b", r"[\"“”]\s*[\"“”]\s*series\b", r"\bformula one F1\b(?= [\"“])", r"[-–]\s*tarmac\s*(?:works)?\s*(?:x\s*[\w ]+)?$", r"\blimited [\d,]+ (?:pieces|pcs)\b", r"\bna kart[eě]\b", r"\*?bargain item\*?", r"\bdie cast\b", r"\(\s*\d+\s*\)\s*$", r"\(?\b(?:in stock|sold out)\b\)?", r"\bspecial edition\b(?=\s*$)", r"[（(]\s*(?:LHD|RHD|left[- ]hand drive|right[- ]hand drive|LHD\s*/\s*RHD)\s*[)）]", r"\b(?:LHD|RHD)\b",
    r"\b(?:HOBBY|GLOBAL|ROAD|COLLAB|TRUCKS?|PARTS)\s?64\+?\b", r"\(\s*with chase(?: car)?\s*\)", r"\bwholesale\b",
]
_MAKER = r"(?:mini\s?-?gt(?:\s*(?:x|×|\*)\s*kaido\s?[*★-]?\s?house)?|kaido\s?[*★-]?\s?house(?:\s*(?:x|×|\*)\s*mini\s?-?gt)?|tarmac(?:\s+works)?|pop\s?-?race|(?:x\s?-?cartoys|xcartoys)\s*(?:x|×)?\s*(?:pop\s?-?race)?|almost[\s-]?real(?:\s*\W?\s*ar\s?-?box)?|ar\s?-?box(?:\s*\(?almost[\s-]?real\)?)?|tsm)"


def tidy_caps(name):
    keep = {"RWB", "LBWK", "EVO", "DLS", "NSX", "LPI", "AMG", "EVA", "HKS", "BMW", "STO", "USA", "SGT", "IMSA", "GTD", "GTP", "SUV", "ADVAN", "BRE", "WRC", "WRT", "DTM", "RHD", "LHD", "LBW", "KAI", "SSR", "NERV", "FFZ",
            "GTR", "GTS", "GTI", "RSR", "CSL", "SLS", "SLR", "FXX", "JDM", "HRC", "STI", "TRD", "WTAC", "BTCC", "JTCC", "GTO", "GTB", "SVJ", "SV", "SVR", "TCR", "TME", "BTC", "ACGHK", "HKTCS", "AAPE", "BAPE", "ABT", "UPS", "DHL", "NASA", "JPS", "KCMG", "HWA", "RLL", "UK", "EU", "HK", "AO", "MC", "RDH", "PSO", "GMA", "KUHL", "AAI"}
    return re.sub(r"(?<![A-Z0-9])[A-Z]{3,}(?![A-Z0-9])", lambda m: m[0] if m[0] in keep else m[0].capitalize(), name)


_NEXT = r"White|Black|Red|Blue|Green|Yellow|Orange|Purple|Pink|Silver|Gold|Gr[ea]y|Brown|Beige|Bronze|Dark|Light|Matte?|Metallic|Chrome|Tarmac Works|Hong Kong"


def unjoin(name):
    """Puts back the spaces that some shops lose where the maker's name had a new line: "(A90)Black", "Winner" + driver."""
    name = re.sub(r"(?<=\w)(?=\((?:[A-Z]{1,4}\d+|\d{3})\))|(?<=\))(?=[A-Za-z])|(?<=[a-z]Winner)(?=[A-Z][a-z])|(?<=\bWinner)(?=[A-Z][a-z])", " ", name)
    return re.sub(rf"(?<=[a-z0-9IZ])(?=(?:{_NEXT})\b)(?<![-/#])", " ", name).replace("MonteCarlo", "Monte Carlo")


def name(title, codes=()):
    """The car's name as a source writes it, without the maker, the code, the scale and shop phrases."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", title or "")).replace("\xa0", " ")
    t = re.sub(r"[‘’´`]", "'", re.sub(r"[“”″]", '"', t))
    for noise in _NOISE:
        t = re.sub(noise, " ", t, flags=re.I)
    t = re.sub(r"(?<![A-Z0-9])(?:KHMG?T?|KHC|MGTS?|MGT|QZ|PR64|PRDC|PRCC|PRE|PRT|PRB|BM64[AB]?|T64[A-Z]{0,2}|JC64|T43|T18)-?[A-Z]{0,2}\d[\w-]*", " ", t, flags=re.I)
    t = re.sub(r"(?<![A-Z0-9-])(?:S\d{1,2}-in\w+|[SX]\d{1,2}-[A-Z]+\s?20\d\d|S-SET\d)", " ", t, flags=re.I)
    t = re.sub(r"(?<![\w.])(?:AL[MR]|AR)?-?(?:[468][1-9]\d{4}(?:\d{3})?|6K\d{7})(?![\w.])", " ", t, flags=re.I)
    t = re.sub(r"^\W*product\s?#\W*", " ", t, flags=re.I)
    t = re.sub(rf"\b(?:by|from)\s+{_MAKER}\b.*$", " ", t, flags=re.I)
    t = re.sub(rf"^\W*(?:{_MAKER}\W+)+(?:(?:exclusive|collab\w*|factory|truck)\b\W*)*(?:#?\d{{2,4}}\b(?=\s*[:|–-])\W*)?", " ", t, flags=re.I)
    t = re.sub(rf"[\s|–:x×-]+{_MAKER}\s*$", " ", t, flags=re.I)
    t = re.sub(r"^\W*(?:\[?(?:HEC|CTE|TAS|IDE|MDX|TDE|PDX|ATS)\s?20\d\d\]?|chase\s*!|\[chase\]|works \(pop race\)|x(?=\s+[A-Z]))\s*[-–:]?\s*", " ", t.strip(), flags=re.I)
    t = re.sub(rf"^\W*(?:{_MAKER}\W+)+(?=\w)", " ", t, flags=re.I)
    t = re.sub(r"^\W*#\d{1,4}(?:\s*/\s*#?\d{1,4})?\b\W*", " ", t)
    t = re.sub(r"\(\s*[-/#]?\s*\)|\[\s*\]", " ", t)
    t = re.sub(r"\s*[-–—]{1,2}\s*[-–—]+\s*", " - ", t)
    t = re.sub(r"\s+", " ", t).strip(" -–—|:,;*/_+~·&")
    t = re.sub(r"\s*\b(?:diecast\s+)?car model(?: limited)?(?: \d+)?$", "", re.sub(r"^\[\[|(?<!\[)\]+(?=\s|$)|^no box\b\W*(?:1/\d\d\s+)?", "", t, flags=re.I) if "[[" in t or t.lower().startswith("no box") else t, flags=re.I)
    t = re.sub(r"[\s–-]*\bspecial edition for (7-?eleven)( taiwan)?( 20\d\d)?", lambda m: " – 7-Eleven" + (" Taiwan" if m[2] else "") + (m[3] or ""), t, flags=re.I)
    letters = re.sub(r"[^A-Za-z]", "", t)
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.75:
        t = tidy_caps(t)
    return unjoin(t.replace(" ,", ","))
