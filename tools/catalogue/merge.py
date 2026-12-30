"""Turns the sightings of all sources into one catalogue, and says how well each release is confirmed.

    python tools/catalogue/merge.py

Reads cache/sightings/*.json and data/corrections.json, writes data/catalogue.json.
A source only counts as a confirmation when its name for the code agrees with the others,
and two sites of one company count once.
"""
import collections
import datetime
import glob
import json
import math
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "collect")]

import cars  # noqa: E402
import categories  # noqa: E402
import codes  # noqa: E402
from sources import BY_ID  # noqa: E402

TODAY = datetime.date.today()
NOW = TODAY.strftime("%Y-%m")
owner = lambda r: BY_ID[r["source"]].get("owner", r["source"])
rank = lambda r: BY_ID[r["source"]]["rank"]
# Listings of these shops never say "pre-order", so they do not prove that a car is out
SILENT = {"silkroad", "livecar", "momaco", "modelcars", "dmw", "bachmann", "supertoys", "kollectibles", "lot57", "minimodelshop"}

# ---------------------------------------------------------------- comparing names

SAME = [(r"lb\W{0,2}works|liberty\s?walk|lbwk|lb performance", " lbwk "), (r"gt\s?-\s?r\b", " gtr "), (r"rx\s?-\s?(\d)", r" rx\1 "), (r"cr-?x", " crx "), (r"mercedes[\s-]*(?:benz|amg)?", " mercedes "), (r"\bvw\b", " volkswagen "),
        (r"rauh\W*welt\W*begriff", " rwb "), (r"\bgrey\b", " gray "), (r"\b(\d)(?:st|nd|rd|th)\b", r" \1 "), (r"\b24\s?h(?:rs?|ours?)?\b", " 24h "), (r"\b12\s?h(?:rs?|ours?)?\b", " 12h "), (r"r\s?-?(3[2-5])\b", r" r\1 "), (r"\bs\s?-?(1[345])\b", r" s\1 "),
        (r"evo(?:lution)?\b", " evo "), (r"re\W?amemiya", " amemiya "), (r"\bmk\s?(?:ii|2)\b", " mk2 "), (r"moon\s?eyes", " mooneyes "), (r"coupe|coupé", " coupe "), (r"no\.\s?(\d)", r" #\1")]
STOP = set("the a an of and with w for in on by to x car model scale version ver type edition livery diecast series new 1 64 1/64 limited race racing team package pack packaging lhd rhd left right hand drive blister box official works".split())
COLOURS = set("white black red blue green yellow orange purple pink silver gold gray gunmetal holographic brown bronze beige chrome matte matt metallic pearl cyan teal navy raw carbon violet magenta turquoise burgundy".split())


def tokens(name):
    t = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    for pattern, word in SAME:
        t = re.sub(pattern, word, t)
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP}


SHOW_WORDS = set("exclusive event special expo xpo apa hobby china hec cte tas tashk tokyo auto salon hong kong toy toycar festival show 2023 2024 2025 2026 2027 23 24 25 26 malaysia mdx ide indonesia thailand tde pdx philippine philippines "
                 "supercon las vegas convention vancouver meet macau brazil taiwan japan korea limited only release exhibition presentation dinner hktcs tcs2025 tmcs singapore ats acghk ultimate x station apaxpo exclusives".split())


def car_only(words):
    return words - SHOW_WORDS - COLOURS


def same_colour(a, b, strict=False):
    a, b = a & COLOURS, b & COLOURS
    return a == b if strict else not a or not b or bool(a & b)


show_name = lambda where: re.sub(r"\s*20\d\d$", "", where or "")


class Weights:
    """Rare words such as a race number say more than common ones such as 'Nissan'."""

    def __init__(self, names):
        self.count, self.total = collections.Counter(w for n in names for w in set(n)), max(len(names), 1)

    def __getitem__(self, word):
        return math.log(1 + self.total / (1 + self.count[word]))

    def of(self, words):
        return sum(self[w] for w in words)

    def overlap(self, a, b):
        small = min(self.of(a), self.of(b))
        return self.of(a & b) / small if small else 0

    def likeness(self, a, b):
        both = self.of(a) + self.of(b)
        return 2 * self.of(a & b) / both if both else 0


# ---------------------------------------------------------------- dates

def month_number(date):
    """Months since year 0, taking a quarter as its last month and a bare year as its middle."""
    if not date:
        return None
    year = int(date[:4])
    part = date[5:7]
    return year * 12 + (int(part[1]) * 3 if part[:1] == "Q" else int(part) if part else 6)


exact = lambda d: 2 if len(d) >= 7 and d[5] != "Q" else 1 if len(d) >= 7 else 0
ORDER = {"MINI GT": ["myminigt", "wiki-minigt", "hlj"], "Tarmac Works": ["wiki-tarmac", "hobbysearch", "hlj"], "Pop Race": ["wiki-poprace", "hlj", "hobbysearch"], "Almost Real": ["hlj"]}


def pick_date(brand, rows):
    """(date, basis, owners who agree, dates that differ by more than half a year)"""
    said = {}
    for r in rows:
        if r.get("date") and (r["source"] not in said or exact(r["date"]) > exact(said[r["source"]])):
            said[r["source"]] = r["date"]
    if said:
        order = ORDER[brand]
        ranked = sorted(said, key=lambda s: (-(exact(said[s]) == 2), order.index(s) if s in order else 9))
        best = ranked[0]
        # The date most sources are close to wins over the usual order
        near = lambda s: sum(abs(month_number(said[o]) - month_number(said[s])) <= (6 if 0 in (exact(said[o]), exact(said[s])) else 4) for o in said)
        best = max(ranked, key=lambda s: (exact(said[s]) == 2, near(s), -ranked.index(s)))
        value = month_number(said[best])
        agree = {s for s in said if abs(month_number(said[s]) - value) <= (6 if exact(said[s]) == 0 else 4)}
        # Japan often gets a car months later and lists restocks again, so a later date there is no contradiction
        off = {s: said[s] for s in said if abs(month_number(said[s]) - value) > (12 if 0 in (exact(said[s]), exact(said[best])) else 6) and not (s in ("hlj", "hobbysearch") and month_number(said[s]) > value)}
        shop = min((r["listed"][:7] for r in rows if r.get("listed") and rank(r) == 6), default=None)
        if shop and -2 <= month_number(shop) - value <= 4:  # the first shops had it in stock around then
            agree.add("shops")
        return said[best], "release", agree, off
    waiting = [r for r in rows if r.get("eta") and r.get("pre")]
    if waiting:
        by = {}
        for r in waiting:
            by[owner(r)] = r["eta"]
        values = sorted(by.values(), key=month_number)
        return values[len(values) // 2], "planned", set(by), {}
    official = min((r["first"][:7] for r in rows if r["source"] in ("tarmac", "kaido") and r.get("first")), default=None)
    if official:
        return official, "maker's shop", {"tarmac"}, {}
    sold = sorted({owner(r): r["listed"][:7] for r in sorted(rows, key=lambda r: r.get("listed") or "", reverse=True) if r.get("listed")}.items(), key=lambda x: x[1])
    if sold:
        return sold[0][1], "first seen in shops", {sold[0][0]}, {}
    told = min((r["announced"][:7] for r in rows if r.get("announced")), default=None)
    return (told, "announced", {"dcs"}, {}) if told else (None, "", set(), {})


def pick_status(rows, date, basis):
    if any(r.get("cancelled") for r in rows) and not any(r["source"] == "tsm" and r.get("status") == "Released" for r in rows) and not (basis == "release" and any(r["source"] in ("hlj", "hobbysearch") and r.get("date") and not r.get("pre") and month_number(r["date"]) >= month_number("2024") for r in rows)):
        # Tarmac Works brought some cancelled cars back years later: then several shops have them
        if rows[0]["brand"] != "Tarmac Works" or len({owner(r) for r in rows if r.get("listed")}) < 2:
            return "cancelled"
    waiting = {owner(r) for r in rows if r.get("pre")}
    sold = {owner(r) for r in rows if r.get("listed") and r["source"] not in SILENT}
    maker = next((r.get("status") for r in rows if r["source"] == "tsm"), None)
    if basis in ("release", "planned") and date and month_number(date) > month_number(NOW):
        if len(sold) > len(waiting) and len(sold) >= 3:  # shops already have it, whatever was planned
            return "released"
        return "preorder" if waiting or sold or maker == "Pre-Order" else "announced"
    if maker == "Pre-Order" and len(sold) < 2 or basis == "planned" and len(waiting) >= len(sold) or waiting and len(waiting) > len(sold) and basis != "release":
        return "preorder"
    if basis == "release" and waiting and not sold and month_number(NOW) - month_number(date) <= 3 and len(waiting) >= 2:
        return "preorder"
    if basis == "announced" and not sold and month_number(NOW) - month_number(date) <= 15:
        return "announced"
    return "released"


# ---------------------------------------------------------------- one release

def vote(values):
    count = collections.Counter(values)
    return count.most_common(1)[0] if count else (None, 0)


def nice(name):
    name = re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"\s{2,}", " ", name))
    name = re.sub(r"\(\s+", "(", re.sub(r"\s*[|]\s*", " – ", name))
    name = re.sub(r"\s+[-–—]+\s+", " – ", name).strip(" -–—|:,;")
    name = re.sub(r"\bLB\s?[★☆*]\s?WORKS\b", "LB★WORKS", name, flags=re.I)
    name = re.sub(r"^(?:Kaido|Qube Carz)\s*#?\d{3}\s*(?:[:–-]|:)\s*|\s*–\s*Mini GT (?:Kaido House|Qube Carz)?\s*\d{3}$|^1[/:](?:43|64)\s+", "", name)
    name = re.sub(r"\s+1[:/](?:18|43|64)$|\s*[,/]?\s*(?:LE\s?)?\d{2,5}\s?pcs\.?$|\s*/\s*LE\s?\d+$|\s*(?:by )?Almost Real!?$|^AR\s+(?=[A-Z][a-z])", "", name)
    name = re.sub(r'\s*"\s*"\s*(?:series\b)?', " ", name, flags=re.I)
    name = re.sub(r"\s{2,}", " ", name).strip(" -–&")
    if name.count('"') % 2:
        name = name.replace('"', "")
    if name.count("(") > name.count(")"):
        name += ")"
    return name


def readable(name):
    letters = re.sub(r"[^A-Za-z]", "", name)
    return 7 <= len(name) <= 125 and letters and sum(c.isupper() for c in letters) / len(letters) < 0.62 and not re.search(r"\b(?:chase|set of|cancell?ed)\b", name, re.I)


PREFER = {"MINI GT": ["tsm", "hlj", "myminigt", "wiki-minigt", "bachmann"], "Tarmac Works": ["tarmac", "hlj", "hobbysearch", "wiki-tarmac"], "Pop Race": ["hlj", "wiki-poprace", "treasured", "anthonys"], "Almost Real": ["hlj", "treasured", "dcs", "gthobby", "anthonys"]}


def build(brand, code, rows, weights):
    """Everything the sources agree on about one code."""
    names = [(r, tokens(r["name"])) for r in rows if len(r["name"]) > 5]
    if not names:
        return None
    # The name most of the independent sources support; sightings that contradict it are set aside
    def support(a):
        return len({owner(r) for r, b in names if weights.overlap(a, b) >= 0.5})
    centre = max(names, key=lambda n: (support(n[1]), -rank(n[0]), weights.of(n[1])))[1]
    agree = [r for r, b in names if weights.overlap(centre, b) >= 0.5]
    nameless = [r for r in rows if len(r["name"]) <= 5]
    differ = [r for r, b in names if weights.overlap(centre, b) < 0.5]
    good = agree + nameless
    order = PREFER[brand]
    options = [r for r in agree if readable(r["name"])] or agree
    known = collections.Counter(w for r in agree for w in tokens(r["name"]))
    def shares(r):  # words nobody else uses are noise, words everybody uses are needed
        words = tokens(r["name"])
        return sum(weights[w] for w in words if known[w] > 1 or len(agree) < 3) - 0.8 * sum(weights[w] for w in words if known[w] == 1 and len(agree) >= 3)

    best = max(shares(r) for r in options)
    # The preferred sources word it, unless their name leaves out what most others say
    def quality(r):
        return (not cars.identify(r["name"])[1], shares(r) < 0.55 * best and rank(r) > 1, order.index(r["source"]) if r["source"] in order else 20, -shares(r))
    name = nice(min(options, key=quality)["name"])
    date, basis, dated, off = pick_date(brand, good)
    status = pick_status(good, date, basis)
    owners = {owner(r) for r in good}
    groups = {g for r in good for g in [r.get("group"), *r.get("groups", [])] if g}
    lines = [r["line"] for r in good if r.get("line")]
    # Exclusivity: a wiki, the maker or My MiniGT is enough, shops only when two say the same
    trusted = [r["exclusive"] for r in good if "exclusive" in r and rank(r) <= 3]
    shops = collections.Counter(x for _, x in {(owner(r), r["exclusive"]) for r in good if r.get("exclusive") and rank(r) > 3})
    sellers = len({owner(r) for r in good if rank(r) > 3})
    places = [x for x in trusted if x] + [x for x, n in shops.items() if n >= sellers * 0.34 and (n > 1 or sellers == 1)]
    shows = [x for x in places if categories.SHOW.search(x)]
    where = vote(shows or places)[0] if places else "" if trusted else None
    counts = collections.Counter(n for _, n in {(owner(r), r["limited"]) for r in good if r.get("limited")})
    limited, limited_by = counts.most_common(1)[0] if counts else (None, 0)
    words = " | ".join([name, *[r.get("note", "") for r in good], *[r["title"] for r in good if rank(r) <= 5]])
    shop_words = collections.Counter(w for _, w in {(owner(r), w) for r in good if rank(r) > 5 for w in re.findall(r"\b(?:dinner|members only|christmas|charity|special edition)\b", r["title"].lower())})
    words += " | " + " | ".join(w for w, n in shop_words.items() if n > 1)
    partner_words = collections.Counter(n for _, n in {(owner(r), n) for r in good if rank(r) > 5 for n, pattern in categories.PARTNERS if n != brand and pattern.search(r["title"])})
    make, model = cars.identify(name, next((r["make"] for r in good if r.get("make")), ""))
    versions = collections.defaultdict(set)
    for r in good:
        for v in r["versions"]:
            versions[v].add(owner(r))
    # Photos: the maker first, then catalogues, wikis and shops. A chase car's photos are kept apart
    pictures, chase, seen = [], [], set()
    for r in sorted(good, key=lambda r: (rank(r) if r["source"] not in ("dcs", "bachmann") else 8, -len(r["images"]))):
        only_chase = "Chase" in r["versions"] and re.search(r"\bchase\b", r["title"], re.I) and not re.search(r"chance", r["title"], re.I)
        for url in r["images"]:
            file = re.sub(r"[^a-z0-9]", "", re.sub(r"(_\d{8,}|-\d+x\d+|\.\w+$)", "", url.split("?")[0].split("/revision")[0].rsplit("/", 1)[-1].lower()))
            if file in seen:
                continue
            seen.add(file)
            (chase if only_chase else pictures).append({"url": url, "source": r["source"]})
    # Nicknames: words that three or more sources use and the chosen name does not
    spoken = collections.Counter(w for _, w in {(owner(r), w) for r in good for w in re.findall(r"[a-z0-9#'é]{3,}", r["name"].lower())})
    shown = re.sub(r"[^a-z0-9]", "", name.lower())
    also = [w for w, n in spoken.most_common() if n >= 3 and re.sub(r"[^a-z0-9]", "", w) not in shown and w not in STOP and w not in ("mini", "tarmac", "works", "pop")][:14]
    evidence = {}
    for r in good:
        have = evidence.setdefault(r["source"], {"url": r["url"], "says": []})
        for what, there in (("code", r["code"]), ("date", r.get("date")), ("photo", r["images"]), ("run size", r.get("limited") == limited and limited)):
            if there and what not in have["says"]:
                have["says"].append(what)
        if r.get("date"):
            have["date"] = r["date"]
        if codes.key(r["url"]).find(codes.key(code or "-")) >= 0:
            have["url"] = r["url"]
    line = categories.range_of(brand, code, name, lines, groups)
    # One shop prints "Limited Edition to 6,960 pieces" on ordinary cars: a run size makes a limited edition only when the maker, a catalogue, a wiki or the news gives it
    kind = categories.type_of(brand, code, words, groups, where, any(r.get("limited") for r in good if rank(r) <= 5))
    line = line or categories.BY_TYPE[kind]
    scale = codes.ar_scale(code) if brand == "Almost Real" else vote([r.get("scale") or "1:64" for r in good])[0]
    return {
        "brand": brand, "code": code, "name": name, "make": make, "model": model, "range": line, "type": kind, "status": status, "scale": "1:43" if code.startswith("T43") else scale,
        "date": date, "basis": basis, "dated": len({BY_ID[s].get("owner", s) if s in BY_ID else s for s in dated}), "dates": off,
        "exclusive": where or "", "limited": limited, "limited_by": limited_by, "with": categories.partners_of(brand, code, " | ".join([name, *lines, *[r["title"] for r in good if rank(r) <= 5], *[w for w, n in partner_words.items() if n > 1 or sellers == 1]]), [r.get("note", "") for r in good]), "versions": {k: len(v) for k, v in versions.items()},
        "maker": vote([r["maker"] for r in good if r.get("maker")])[0], "barcode": sorted({r["barcode"] for r in good if r.get("barcode")}),
        "pictures": pictures, "chase": chase, "confirmed": len(owners), "coded": len({owner(r) for r in good if r["code"]}), "evidence": evidence,
        "differ": [{"source": r["source"], "name": r["name"], "url": r["url"]} for r in {r["source"]: r for r in differ}.values()], "words": centre, "also": also, "why": max((r.get("why", "") for r in good), key=len, default=""),
    }


# ---------------------------------------------------------------- the catalogue

ALIASES = {"BL2126": "19OEM38", "BL2127": "19OEM39", "BL2128": "19OEM40", "T64-005-16BH": "T64-005-BH16"}
NOTHING = re.compile(r"not presented|^check cancelled|^(?:cancelled model|tba|tbd|unknown|coming soon|new releases?|deliveries|greenlight collectibles)\W*$|pr[io]?o?d?u?[iou]?c?u?c?t\s?#|^celebrate|^\W*-?\d+\W*$", re.I)
UNSEEN = "Cancelled before it was shown"
PARTS = re.compile(r"\b(?:containers? set|set of 2 containers?|garage tools?|pit garage|pitbox|diorama|figures?(?: set)?|figurine|display turntable|service tent|car hauler|dry container|parking lot|canopy|wheels? (?:set|sl)|rail art|container base|loose set|tents?|blind box|pack of \d+ cards|capsule 0\d|team crew|combo-?\s?\d+|assortment|celý mix|figurky|strap|t[ -]?shirt|white hat|plate|mascot|golf|clear case|protector|turntable|set di \d)\b", re.I)


def load():
    rows = []
    for path in glob.glob(os.path.join(ROOT, "cache", "sightings", "*.json")):
        if os.path.basename(path)[:-5] in BY_ID:
            rows += json.load(open(path, encoding="utf-8"))
    out, known = [], {codes.key(r["code"]) for r in rows if r["brand"] == "Tarmac Works"}
    for r in rows:
        if r["brand"] == "Tarmac Works" and re.search(r"[A-Z0-9]C$", r["code"]) and re.search(r"\bchase\b", r["title"], re.I) and codes.key(r["code"][:-1]) in known:
            r["code"] = r["code"][:-1]  # some shops add a C to the code of the chase car
            r["versions"] = [*r["versions"], *(["Chase"] if "Chase" not in r["versions"] else [])]
        r["code"] = ALIASES.get(r["code"], r["code"])
        if re.match(r"T64(?:A|C|D|F|W)-", r["code"]) or re.match(r"T64(?:TL|SW|PR)-", r["code"]) and not r.update(code=""):
            if re.match(r"T64(?:A|C|D|F|W)-", r["code"]):
                continue
        if re.match(r"AC\d|MGTAC|MGTOM|PRSS|PRAS|T18", r["code"]):
            continue
        if re.fullmatch(r"(?i)\W*cancell?ed(?: model| set)?\W*", r["name"]):  # the number was given to a car that nobody has seen
            if r["source"] != "myminigt":
                continue
            r.update(name=UNSEEN, images=[], cancelled=True)
        r["name"] = re.sub(r"^(?:cancell?ed (?:model|set)|chase car|cancell?ed\W)\W*|\s+cancell?ed$", "", r["name"], flags=re.I).strip() if r["name"] != UNSEEN else r["name"]
        r["name"] = re.sub(r"\bD MODEL (?:MODIFICATION|BEAUTY ON WHEELS|CRAFT)\b", "", re.sub(r"^(?:DM|DBW|DC)\d+\w?(?:/\w)?\s+", "", r["name"]), flags=re.I).strip()
        r["name"] = re.sub(r"^BBR(?:FER|MAS|[A-Z]{3})?64\d{3}\s*|^BBR Models?\W*(?:#\d+)?\W*", "", r["name"], flags=re.I)
        if NOTHING.search(r["name"]) or PARTS.search(r["name"]) and not re.search(r"\b(?:with|w/|\+)\s", r["name"], re.I):
            continue
        out.append(r)
    return out


def merge(rows):
    releases, notes = [], collections.Counter()
    for brand in categories.BRANDS:
        mine = [r for r in rows if r["brand"] == brand]
        weights = Weights([tokens(r["name"]) for r in {(r["code"] or r["name"], r["source"]): r for r in mine}.values()])
        aliases = {codes.key(r["old"]): codes.key(r["code"]) for r in mine if r.get("old") and r["code"]}
        groups = collections.defaultdict(list)
        for r in mine:
            if r["code"]:
                k = codes.key(r["code"])
                groups[aliases.get(k, k)].append(r)
        if brand == "Almost Real":  # 850604 and 850604001 are the same car
            for k in [k for k in groups if len(k) == 6 and k + "001" in groups]:
                groups[k + "001"] += groups.pop(k)
        made = {}
        for k, group in groups.items():
            code = vote([r["code"] for r in sorted(group, key=rank)])[0]
            gone = [r for r in group if r.get("cancelled")]
            kept = [r for r in group if not r.get("cancelled")]
            if gone and kept:  # makers give the number of a cancelled car to another one: then both are listed
                named = [r for r in gone if len(r["name"]) > 8 and r["name"] != UNSEEN]
                sure = [r for r in kept if r["source"] in ("tsm", "myminigt")]
                if not named and any(r["name"] == UNSEEN for r in gone):
                    group = kept
                elif named and sure and any("replaced" in r.get("why", "").lower() or weights.likeness(tokens(r["name"]), tokens(sure[0]["name"])) < 0.6 for r in named):
                    one = build(brand, code, named, weights)
                    if one:
                        one.update(id_suffix="-cancelled", status="cancelled")
                        releases.append(one)
                    group = kept
            one = build(brand, code, group, weights)
            if one:
                made[k] = (one, group)
        # A shop's typing error in the code ("T64-017-MG" for T64S-017-MG): one shop only, the same name, nearly the same code
        for k in [k for k, (one, group) in made.items() if one["confirmed"] == 1 and all(rank(r) == 6 for r in group)]:
            one, group = made[k]
            tail = re.sub(r"^(?:T64[A-Z]{0,2}|JC64)", "", k)
            twins = [o for o, (other, _) in made.items() if o != k and other["confirmed"] >= 1 and (brand == "Tarmac Works" and re.sub(r"^(?:T64[A-Z]{0,2}|JC64)", "", o) == tail or len(o) == len(k) and sum(a != b for a, b in zip(o, k)) == 1)
                     and weights.likeness(one["words"], other["words"]) >= 0.72 and (other["make"], other["model"]) == (one["make"], one["model"]) and same_colour(tokens(one["name"]), tokens(other["name"]), True)]
            if len(twins) == 1:
                for r in group:
                    r["code"] = ""
                made[twins[0]] = (build(brand, made[twins[0]][0]["code"], made[twins[0]][1] + group, weights), made[twins[0]][1] + group)
                del made[k]
                notes[f"{brand}: code typed wrong by a shop"] += 1
        # Listings without a code: attach them to the release they clearly describe
        index = collections.defaultdict(set)
        for k, (one, _) in made.items():
            for w in one["words"] | tokens(one["name"]):
                index[w].add(k)
        lost = []
        for r in mine:
            if r["code"] or len(r["name"]) < 8:
                continue
            words = tokens(r["name"])
            near = collections.Counter(k for w in words if len(index[w]) < 400 for k in index[w])
            scored = sorted(((max(weights.likeness(words, made[k][0]["words"]), weights.likeness(words, tokens(made[k][0]["name"]))), k) for k, _ in near.most_common(60)), reverse=True)
            if scored and scored[0][0] >= 0.74 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.05):
                one, group = made[scored[0][1]]
                other = tokens(one["name"]) | one["words"]
                numbers = {w for w in words if w.isdigit() and len(w) < 4}, {w for w in other if w.isdigit() and len(w) < 4}
                colours = words & COLOURS, other & COLOURS
                if (not all(numbers) or numbers[0] & numbers[1]) and (not all(colours) or colours[0] & colours[1]) and (r.get("scale") or one["scale"]) in (one["scale"], "?"):
                    group.append(r)
                    notes[f"{brand}: matched by name"] += 1
                    continue
            # A show car: the same model from the same show, in a colour that fits, is the same car
            place, car = show_name(r.get("exclusive")), cars.identify(r["name"])
            if (r.get("exclusive") is not None or categories.DINNER.search(r["title"])) and car[1]:
                fits = [k for k, (one, _) in made.items() if (one["make"], one["model"]) == car and one["scale"] == (r.get("scale") or "1:64")
                        and same_colour(words, tokens(one["name"]) | one["words"]) and "set" not in r["title"].lower()
                        and (place and show_name(one["exclusive"]) == place or weights.likeness(car_only(words), car_only(tokens(one["name"]))) >= 0.9 and not one["exclusive"] and one["type"] != "Regular")]
                if len(fits) == 1:
                    made[fits[0]][1].append(r)
                    notes[f"{brand}: show car matched"] += 1
                    continue
            lost.append((r, words))
        for k, (one, group) in made.items():
            made[k] = (build(brand, one["code"], group, weights), group)
        # Cars that nobody gives a code for, when at least two independent sources describe the same one
        rest = []
        for r, words in lost:
            home = next((c for c in rest if weights.likeness(c[0], words) >= 0.82 or same_colour(c[0], words, True) and weights.likeness(car_only(c[0]), car_only(words)) >= 0.75
                         and show_name(c[1][0].get("exclusive")) == show_name(r.get("exclusive")) and ("set" in c[1][0]["title"].lower()) == ("set" in r["title"].lower())
                         and {w for w in c[0] if w.isdigit()} - SHOW_WORDS == {w for w in words if w.isdigit()} - SHOW_WORDS), None)
            if home:
                home[1].append(r)
            else:
                rest.append((words, [r]))
        extra = 0
        for words, group in rest:
            special = any(r.get("exclusive") is not None or categories.DINNER.search(r["title"]) for r in group)
            if len({owner(r) for r in group}) < 2 and not special or cars.identify(group[0]["name"]) == ("", ""):
                continue
            if any(weights.likeness(words, one["words"]) > (0.7 if special else 0.66) for one, _ in made.values()):
                continue
            one = build(brand, "", group, weights)
            if one:
                releases.append(one)
                extra += 1
        notes[f"{brand}: no code known"] = extra
        notes[f"{brand}: listings that match nothing"] = sum(len(g) for _, g in rest) - extra
        releases += [one for one, _ in made.values()]
    return releases, notes


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"-{2,}", "-", re.sub(r"[^A-Za-z0-9]+", "-", text)).strip("-")


def finish(releases, corrections):
    """Ids, corrections by hand, and the gaps shown on the site."""
    seen, out = set(), []
    for r in releases:
        r["id"] = slug(r["code"]) + r.pop("id_suffix", "") if r["code"] else (categories.BRANDS[r["brand"]]["id"] + "-" + slug(r["name"])[:70]).lower()
        while r["id"] in seen:
            r["id"] += "-2"
        seen.add(r["id"])
        fix = corrections.get(r["id"], {})
        if fix.get("hide"):
            continue
        r.update({k: v for k, v in fix.items() if k not in ("why", "same_as")})
        if fix and "same_as" not in fix:
            r["corrected"] = fix.get("why", "")
        # How sure is it? 3: three or more sources, and two agree on the date. 2: at least two sources. 1: one source only
        r["level"] = 3 if r["confirmed"] >= 3 and r["dated"] >= 2 else 2 if r["confirmed"] >= 2 else 1
        r["gaps"] = [g for g, missing in (("code", not r["code"]), ("date", r["basis"] not in ("release", "planned") and r["status"] != "cancelled"), ("photo", not r["pictures"] and not r["chase"]), ("dates differ", r["dates"])) if missing]
        r.pop("words", None)
        out.append(r)
    # The photos showed that these are one car listed twice (photos.py): what their sources say goes to the release that stays
    path = os.path.join(ROOT, "data", "same.json")
    same, by_id = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}, {r["id"]: r for r in out}
    same.update({i: fix["same_as"] for i, fix in corrections.items() if "same_as" in fix})
    for twin, stays in same.items():
        while stays in same:
            stays = same[stays]
        if twin in by_id and stays in by_id:
            a, b = by_id[stays], by_id[twin]
            for s, e in b["evidence"].items():
                a["evidence"].setdefault(s, e)
            a["confirmed"] = len({BY_ID[s].get("owner", s) for s in a["evidence"]})
            a["level"] = 3 if a["confirmed"] >= 3 and a["dated"] >= 2 else 2 if a["confirmed"] >= 2 else 1
            a["exclusive"] = a["exclusive"] or b["exclusive"]
            if a["type"] == "Regular" and b["type"] != "Regular":
                a["type"] = b["type"]
                a["range"] = categories.BY_TYPE[b["type"]] if a["range"] == "Regular releases" else a["range"]
            out.remove(b)
    order = list(categories.BRANDS)
    out.sort(key=lambda r: (order.index(r["brand"]), -(month_number(r["date"]) or 0), r["code"]))
    return out


def main():
    path = os.path.join(ROOT, "data", "corrections.json")
    corrections = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    rows = load()
    releases, notes = merge(rows)
    releases = finish(releases, corrections)
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "cache", "catalogue.json"), "w", encoding="utf-8") as f:
        json.dump(releases, f, ensure_ascii=False, indent=0)
    with open(os.path.join(ROOT, "cache", "sources.json"), "w", encoding="utf-8") as f:
        json.dump({"read": TODAY.isoformat(), "sightings": len(rows), "brands": {b: {**v, "name": b} for b, v in categories.BRANDS.items()},
                   "sources": {i: {k: s[k] for k in ("name", "home", "kind", "country", "owner") if k in s} for i, s in BY_ID.items()}}, f, ensure_ascii=False)
    print(len(rows), "sightings,", len(releases), "releases")
    for brand in categories.BRANDS:
        mine = [r for r in releases if r["brand"] == brand]
        used = {BY_ID[s].get("owner", s) for r in mine for s in r["evidence"]}
        print(f"\n{brand}: {len(mine)} releases, {len(used)} independent sources")
        for field in ("level", "status", "range", "type", "basis"):
            print("  ", field, dict(collections.Counter(str(r[field]) for r in mine).most_common()))
        print("   gaps", dict(collections.Counter(g for r in mine for g in r["gaps"])), "| no make", sum(not r["make"] for r in mine), "| no model", sum(not r["model"] for r in mine))
    print("\n", dict(notes))


if __name__ == "__main__":
    main()
