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
import urllib.parse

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
        return math.fsum(self[w] for w in words)  # the same whatever order the words come in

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
ORDER = {"MINI GT": ["hlj", "wiki-minigt"], "Tarmac Works": ["wiki-tarmac", "hobbysearch", "hlj"], "Pop Race": ["hlj", "hobbysearch", "wiki-poprace"], "Almost Real": ["hlj"]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
# These shops put a car up when it is announced and do not say that it is a pre-order, so a listing there proves nothing about its release
EARLY = {"mch", "downskale", "minigteu", "mobilegarage", "metro", "hanzdriven", "lot57", "jrcollectibles", "littlelucas", "topcollectibles", "awesomediecast", "minimodelshop", "torquetribe", "weye"}
# Shops that were added for the rare cars they list: they fill gaps, and never change what other sources say about a date, a status or a name
EXTRA = {"dailydiecast", "toysplanet", "minichampsfr", "megamo", "horizon", "diecasttalk", "kaiskollectibles", "gpminiauto", "modelmatic", "canadiandiecast", "lmtf", "drivenby", "diecasttoyz", "foundry", "myguy", "anykine", "flipn", "evosparks", "tarmac-archive", "tokyostation", "carbromc", "hiltaway", "jtoys", "agrmodels", "jdmdiecast"}
UNDATED = {"grandprix", "yxcarmodel", "jdmdiecast"}  # moved to a new shop system, which dates old cars like new ones and does not mark pre-orders
LEAD = {"Almost Real": 1.0}  # months between the announcement and the first cars in the shops: hardly ever less than this ...
LATE = {"Pop Race": 24}      # ... and a shop that lists it even later (15 months, Pop Race takes longer) is selling old stock


def moment(listed):
    """A shop's time stamp as Indian time: '2026-12-28T14:20', or '2026-12-28' when only the day is known."""
    if len(listed) <= 10:
        return listed
    return datetime.datetime.fromisoformat(listed).astimezone(IST).strftime("%Y-%m-%dT%H:%M")


def months(date):
    """Like month_number, with the day as a fraction."""
    return None if not date else month_number(date) + (int(date[8:10]) / 31 if len(date) >= 10 and date[5] != "Q" else 0.5)


SOLD_AT_ONCE = {"Custom build", "Event exclusive", "Event model", "Dinner car", "Gift car (not for sale)", "Members only"}  # shown and handed over on the same day


def said_date(r):
    """A date a catalogue or wiki gives. Japanese shops write the last day of the month when they only know the month."""
    d = r["date"]
    if len(d) == 10 and (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).day == 1:
        return d[:7]
    return d


def vague(r):
    """A listing without a code that only resembles this car: good enough for a photo, not for saying that the car is out."""
    return not r["code"] and r.get("match", 1) < 0.9


def arrivals(brand, rows, told):
    """[(moment, row)]: when shops had the car in stock, earliest first."""
    out = []
    for r in rows:
        if not r.get("listed") or r.get("pre") or r.get("again") or vague(r) or r["source"] in UNDATED:
            continue
        at, eta = moment(r["listed"]), r.get("eta") or ""
        if exact(eta) and month_number(eta) > month_number(at) + 1:  # it still promises a later arrival
            continue
        lead = months(at) - told if told else None
        if not r.get("now"):
            if r["source"] in EARLY and lead is None or lead is not None and not LEAD.get(brand, 1.5) <= lead <= LATE.get(brand, 15):
                continue
        elif lead is not None and lead > LATE.get(brand, 15):
            continue
        out.append((at, r))
    out.sort(key=lambda x: x[0] if len(x[0]) > 10 else x[0] + "U")  # on the same day, a listing with the time comes first
    # The first listing needs company: another shop within ten weeks. One that stands alone long before the others was a pre-order
    for i, (at, r) in enumerate(out):
        if len({owner(x) for _, x in out}) == 1 or r["source"] in ("tarmac", "kaido") or any(owner(x) != owner(r) and months(a) - months(at) <= 2.5 for a, x in out[i:]):
            return out[i:]
    return out[-1:]


def pick_date(brand, rows):
    """What the sources know about the release: date, moment (Indian time), basis, owners who agree, dates that differ by more than half a year, first announcement"""
    told = min((months(d) for d in [*(r["announced"] for r in rows if r.get("announced")), *(r["first"] for r in rows if r.get("pre") and r.get("first"))]), default=None)
    news = min((r["announced"][:7] for r in rows if r.get("announced")), key=month_number, default=None)
    shops = arrivals(brand, rows, told)
    said = {}
    for r in rows:
        if r.get("date") and not r.get("pre") and month_number(r["date"]) <= month_number(NOW) and not (len(r["date"]) == 10 and r["date"] > TODAY.isoformat()):
            d = said_date(r)
            # Checked against what shops had: Japan's exact days are right, but the last day of a month is only a plan, and so are the quarters in Pop Race's wiki
            plan = r["source"] in ("hlj", "hobbysearch") and d != r["date"] or r["source"] == "wiki-poprace" and exact(d) < 2
            if plan and (shops or month_number(NOW) - month_number(d) <= 9) or told and exact(d) and not 0.5 <= months(d) - told <= 24 and r["source"] in ("hlj", "hobbysearch"):
                continue
            if r["source"] not in said or exact(d) > exact(said[r["source"]]) or exact(d) == exact(said[r["source"]]) and d < said[r["source"]]:
                said[r["source"]] = d
    result = dict(date=None, at=None, basis="", dated=set(), off={}, told=news, shops=shops)
    if said:
        order = ORDER[brand]
        ranked = sorted(said, key=lambda s: (-(exact(said[s]) == 2), order.index(s) if s in order else 9))
        near = lambda s: sum(abs(month_number(said[o]) - month_number(said[s])) <= (6 if 0 in (exact(said[o]), exact(said[s])) else 4) for o in said)
        best = said[max(ranked, key=lambda s: (exact(said[s]) == 2, near(s), -ranked.index(s)))]  # the date most sources are close to wins over the usual order
        result.update(date=best, basis="release")
    if shops:
        first, date = shops[0][0], result["date"]
        gap = months(first) - months(date) if date else 0
        many = len({owner(r) for at, r in shops if months(at) - months(first) <= 2.5}) >= 4
        # A shop's time stamp is the most exact proof, unless a catalogue knows of an earlier day, or of a month well before it and few shops say otherwise
        if not date or exact(date) < 2 and gap <= 6 or gap <= (0 if len(date) == 10 else 1.6) or many and len(date) < 10:
            # Confirmed: a shop whose shelves were read today sells it, the maker's own shop has it, a catalogue agrees, or two shops do
            alone = not date and len({owner(r) for _, r in shops}) == 1 and not any(r.get("now") or r["source"] in ("tarmac", "kaido") for _, r in shops)
            result.update(date=first[:10], at=first if len(first) > 10 else None, basis="first seen in shops" if alone else "release")
    # The release in mainland China comes first and counts for the whole world. Planned dates of wikis don't matter then, only a car that shops had long before is a restock
    china = min((moment(r["china"]) for r in rows if r.get("china")), default=None)
    if china and len({owner(r) for at, r in shops if months(china) - months(at) > 2}) < 3:
        said = {s: d for s, d in said.items() if len(d) == 10}
        result.update(date=china[:10], at=china, basis="release")
    if result["date"]:
        value = month_number(result["date"])
        result["dated"] = {BY_ID[s].get("owner", s) for s in said if abs(month_number(said[s]) - value) <= (6 if exact(said[s]) == 0 else 4)} | {owner(r) for at, r in shops if abs(month_number(at) - value) <= 4} | {owner(r) for r in rows if r.get("china")}
        result["off"] = {s: said[s] for s in said if abs(month_number(said[s]) - value) > (12 if 0 in (exact(said[s]), exact(result["date"])) else 6) and not (s in ("hlj", "hobbysearch") and month_number(said[s]) > value)}
        return result
    waiting = {owner(r): r["eta"] for r in rows if r.get("eta") and (r.get("pre") or r["source"] in EARLY)}
    waiting.update({owner(r): said_date(r) for r in rows if r.get("date") and (r.get("pre") or r["source"] in ("hlj", "hobbysearch", "wiki-poprace"))})
    if waiting and (not told or month_number(NOW) - told <= 24):
        values = sorted(waiting.values(), key=month_number)
        return result | dict(date=values[len(values) // 2], basis="planned", dated=set(waiting))
    late = min((moment(r["listed"]) for r in rows if r.get("listed") and not r.get("pre") and r["source"] not in EARLY | UNDATED), default=None)
    if news:
        return result | dict(date=news, basis="announced")
    if late:
        return result | dict(date=late[:7], basis="first seen in shops")
    return result


def pick_status(rows, when):
    date, basis = when["date"], when["basis"]
    if rows and all(r.get("planned") for r in rows):  # only known from a catalogue of plans
        return "announced"
    selling = any(r.get("now") and not vague(r) or r.get("china") for r in rows)  # a shop whose shelves were read today sells it, or it came out in China
    if any(r.get("cancelled") for r in rows) and not selling and not any(r["source"] == "tsm" and r.get("status") == "Released" for r in rows):
        # Some cancelled cars came back years later: then several shops have them, or Japan gives the exact day
        if len({owner(r) for _, r in when["shops"]}) < 2 and not any(r["source"] in ("hlj", "hobbysearch") and r.get("date") and not r.get("pre") and len(said_date(r)) == 10 for r in rows):
            return "cancelled"
    waiting = {owner(r) for r in rows if r.get("pre")}
    maker = next((r.get("status") for r in rows if r["source"] == "tsm"), None)
    if selling or basis == "release":
        return "released"
    if maker == "Released" and basis != "planned":
        return "released"
    if basis == "planned":
        if month_number(NOW) - month_number(date) >= 12 and any(r.get("listed") and not r.get("pre") for r in rows):  # planned for long ago, and shops have it
            return "released"
        return "preorder" if waiting or maker == "Pre-Order" else "announced"
    age = month_number(NOW) - month_number(when["told"] or date) if when["told"] or date else 99
    if age <= 14 and basis != "first seen in shops":
        return "preorder" if waiting or maker == "Pre-Order" else "announced"
    return "released"


# ---------------------------------------------------------------- one release

def vote(values):
    count = collections.Counter(values)
    return count.most_common(1)[0] if count else (None, 0)


def nice(name):
    name = re.sub(r"\s*\[(?:event edition|exclusive|combo)\]\s*|\s*>>\s*$|^scale (?=[A-Z])", " ", name, flags=re.I)
    name = re.sub(r"\bPR64-[A-Z0-9]+-[A-Z0-9]+\b(?:\s*[–-]\s*)?", " ", name, flags=re.I)
    name = re.sub(r"^\W*1[/:](?:18|43|64)\s+|\s*[–-]\s*(?:HOBBY|GLOBAL|ROAD|COLLAB)\d\d\b|\s*[–-]\s*T\d\d-[A-Z0-9]+$|^(?:minichamps|ixo models?)\s*x?\s*(?:tarmac works)?\s+(?=[A-Z])", " ", name, flags=re.I)
    if re.search(r"[A-Za-z]{4}", name):  # the English name is enough
        name = re.sub(r"\s*[–/-]?\s*(?:\d{4})?[\u3000-\u30ff\u3400-\u9fff\uff00-\uffef]+[^A-Za-z]*", " ", name)
    name = re.sub(r"^(?:tarmac works)\s+", "", re.sub(r"\s+", " ", name).strip(" -–/"), flags=re.I)
    if re.match(r"\W*(?:1[/:]\d\d\s+)?(?:almost\s?real|AR)\b", name, re.I):  # "1/18 Almost Real AlmostReal ... Diecast Car Model Limited 399"
        name = re.sub(r"^\W*(?:1[/:]\d\d\s+)?(?:(?:almost\s?real|AR)\b\W*)+", "", name, flags=re.I)
        name = re.sub(r"\s*(?:\b(?:diecast|car|model|limited|pieces|resin|metal|MSRP)\b(?:\s\d{2,4}\b)?\W*)+$", "", name, flags=re.I)
    name = re.sub(r"\bMercedes-Benz (?:Mercedes|MB)\b", "Mercedes-Benz", re.sub(r"\bGTR GT R\b", "GT R", name))
    name = re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"\s{2,}", " ", name))
    name = re.sub(r"\(\s+", "(", re.sub(r"\s*[|]\s*", " – ", name))
    name = re.sub(r"\s+[-–—]+\s+", " – ", name).strip(" -–—|:,;")
    name = re.sub(r"\bLB\s?[★☆*]\s?WORKS\b", "LB★WORKS", name, flags=re.I)
    name = re.sub(r"^(?:Kaido|Qube Carz)\s*#?\d{3}\s*(?:[:–-]|:)\s*|\s*–\s*Mini GT (?:Kaido House|Qube Carz)?\s*\d{3}$|^1[/:](?:43|64)\s+", "", name)
    name = re.sub(r"\s+1[:/](?:18|43|64)$|\s*[,/]?\s*(?:LE\s?)?\d{2,5}\s?pcs\.?$|\s*/\s*LE\s?\d+$|\s*(?:by )?Almost Real!?$|^AR\s+(?=[A-Z][a-z])", "", name)
    name = re.sub(r'\s*"\s*"\s*(?:series\b)?', " ", name, flags=re.I)
    name = re.sub(r"\s+–\s+(?:Tarmac Works(?: HOBBY\d\d)?|Pop ?Race)(?= \(|$)|^(?:Poprace|Mini GT)\s+(?=[A-Z][a-z])|(?<=\s)\*(?=\s?[A-Z])|(?<=[A-Za-z])\*(?=\s)", "", name)
    name = re.sub(r"\s{2,}", " ", name).strip(" -–&")
    name = re.sub(r"\b(Z-Tune)(?:\s+\1)+\b", r"\1", name, flags=re.I)
    if name.count('"') % 2:
        name = name.replace('"', "")
    if name.count("(") > name.count(")"):
        name += ")"
    return name


def readable(name):
    letters = re.sub(r"[^A-Za-z]", "", name)
    return 7 <= len(name) <= 125 and letters and sum(c.isupper() for c in letters) / len(letters) < 0.62 and not re.search(r"\b(?:chase|set of|cancell?ed)\b", name, re.I)


PREFER = {"MINI GT": ["tsm", "hlj", "myminigt", "wiki-minigt", "bachmann"], "Tarmac Works": ["tarmac", "hlj", "hobbysearch", "wiki-tarmac"], "Pop Race": ["hlj", "wiki-poprace", "treasured", "anthonys"], "Almost Real": ["hlj", "treasured", "dcs", "gthobby", "anthonys", "grandprix", "livecar"]}


def said_scale(r):
    """'1:43' when the title says 1/43, else the usual size."""
    m = re.search(r"(?<!\d)1\s?[:/]\s?(18|43)\b", r["title"])
    return f"1:{m[1]}" if m else "1:64"


def is_chase(r):
    """A listing of the chase car alone, not of a car that comes with a chance of one."""
    return "Chase" in r["versions"] and bool(re.search(r"\bchase\b", r["title"], re.I)) and not re.search(r"chance", r["title"], re.I)


def build(brand, code, rows, weights):
    """Everything the sources agree on about one code."""
    names = [(r, tokens(r["name"])) for r in rows if len(r["name"]) > 5]
    if not names:
        return None
    # The name most of the independent sources support; sightings that contradict it are set aside
    def support(a):
        return len({owner(r) for r, b in names if weights.overlap(a, b) >= 0.5})
    centre = max(names, key=lambda n: (support(n[1]), -rank(n[0]), weights.of(n[1])))[1]
    # Almost Real and WORKS give every car its own number, and shops word these cars very differently: the make has to fit, not the name
    makes = collections.Counter(cars.identify(r["name"])[0] for r, _ in names) if code and (brand == "Almost Real" or code.startswith("W640")) else {}
    fits = lambda r, b: bool(code) and is_chase(r) or weights.overlap(centre, b) >= 0.5 or bool(makes) and cars.identify(r["name"])[0] == makes.most_common(1)[0][0] != ""
    agree = [r for r, b in names if fits(r, b)]
    nameless = [r for r in rows if len(r["name"]) <= 5]
    differ = [r for r, b in names if not fits(r, b)]
    good = agree + nameless
    order = PREFER[brand]
    named = [r for r in agree if not is_chase(r)] or agree  # a chase car has other colours
    options = [r for r in named if readable(r["name"]) and not r.get("rough")] or [r for r in named if not r.get("rough")] or named
    known = collections.Counter(w for r in agree for w in tokens(r["name"]))
    def shares(r):  # words nobody else uses are noise, words everybody uses are needed
        words = tokens(r["name"])
        return sum(weights[w] for w in words if known[w] > 1 or len(agree) < 3) - 0.8 * sum(weights[w] for w in words if known[w] == 1 and len(agree) >= 3)

    best = max(shares(r) for r in options)
    # The preferred sources word it, unless their name leaves out what most others say
    def quality(r):
        return (r["source"] in EXTRA, not cars.identify(r["name"])[1], shares(r) < 0.55 * best and rank(r) > 1, order.index(r["source"]) if r["source"] in order else 40 if r["source"] == "modelcar" else 20, -shares(r))
    name = nice(min(options, key=quality)["name"])
    timed = [r for r in good if r["source"] not in EXTRA]
    if not any(r.get(k) for r in timed for k in ("listed", "date", "eta", "announced", "china", "now", "status", "cancelled")):
        timed = good
    when = pick_date(brand, timed)
    status = pick_status(timed, when)
    if status == "released" and when["basis"] == "planned":  # on sale before the planned month; no shop says since when
        when.update(date=when["told"], basis="announced" if when["told"] else "")
    owners = {owner(r) for r in good}
    groups = {g for r in good for g in [r.get("group"), *r.get("groups", [])] if g}
    lines = [r["line"] for r in good if r.get("line")]
    # Exclusivity: a wiki, the maker or My MiniGT is enough, shops only when two say the same
    trusted = [r["exclusive"] for r in good if "exclusive" in r and rank(r) <= 3]
    shops = collections.Counter(x for _, x in sorted({(owner(r), r["exclusive"]) for r in good if r.get("exclusive") and rank(r) > 3}))
    sellers = len({owner(r) for r in good if rank(r) > 3})
    places = [x for x in trusted if x] + [x for x, n in shops.items() if n >= sellers * 0.34 and (n > 1 or sellers == 1)]
    shows = [x for x in places if categories.SHOW.search(x)]
    where = vote(shows or places)[0] if places else "" if trusted else None
    counts = collections.Counter(n for _, n in sorted({(owner(r), r["limited"]) for r in good if r.get("limited")}))
    limited, limited_by = counts.most_common(1)[0] if counts else (None, 0)
    words = " | ".join([name, *[r.get("note", "") for r in good], *[r["title"] for r in good if rank(r) <= 5]])
    shop_words = collections.Counter(w for _, w in sorted({(owner(r), w) for r in good if rank(r) > 5 for w in re.findall(r"\b(?:dinner|members only|christmas|charity|special edition)\b", r["title"].lower())}))
    words += " | " + " | ".join(w for w, n in shop_words.items() if n > 1)
    partner_words = collections.Counter(n for _, n in sorted({(owner(r), n) for r in good if rank(r) > 5 for n, pattern in categories.PARTNERS if n != brand and pattern.search(r["title"])}))
    make, model = cars.identify(name, next((r["make"] for r in good if r.get("make")), ""))
    versions = collections.defaultdict(set)
    for r in good:
        for v in r["versions"]:
            versions[v].add(owner(r))
    # Photos: the maker first, then catalogues, wikis and shops. A chase car's photos are kept apart
    pictures, chase, seen = [], [], set()
    for r in sorted(good, key=lambda r: (rank(r) if r["source"] not in ("dcs", "bachmann") else 8, -len(r["images"]))):
        only_chase = is_chase(r)
        for url in r["images"]:
            file = re.sub(r"[^a-z0-9]", "", re.sub(r"(_\d{8,}|-\d+x\d+|\.\w+$)", "", url.split("?")[0].split("/revision")[0].rsplit("/", 1)[-1].lower()))
            if file in seen:
                continue
            seen.add(file)
            (chase if only_chase or re.search(r"chase", urllib.parse.unquote(url.split("?")[0].split("/revision")[0].rsplit("/", 1)[-1]), re.I) else pictures).append({"url": url, "source": r["source"]})
    # Nicknames: words that three or more sources use and the chosen name does not
    spoken = collections.Counter(w for _, w in sorted({(owner(r), w) for r in good for w in re.findall(r"[a-z0-9#'é]{3,}", r["name"].lower())}))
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
    if status == "announced" and when["basis"] == "announced" and kind in SOLD_AT_ONCE:
        status = "released"
    scale = codes.ar_scale(code) if brand == "Almost Real" and code else vote([r["scale"] if r.get("scale") not in (None, "", "?") else said_scale(r) for r in good])[0]
    if brand == "Almost Real" and not code and scale != "1:64":
        line = f"Almost Real {scale}"
    if line == "HOBBY64" and scale in ("1:43", "1:18"):  # the first years had one row of numbers for all sizes
        line = {"1:43": "HOBBY43", "1:18": "HOBBY18"}[scale]
    return {
        "aliases": [] if code else sorted({nameless_id(brand, nice(r["name"])) for r in good}),
        "brand": brand, "code": code, "name": name, "make": make, "model": model, "range": line, "type": kind, "status": status, "scale": "1:43" if code.startswith("T43") else "1:18" if code.startswith("T18") else scale,
        "date": when["date"], "at": when["at"], "announced": when["told"], "basis": when["basis"], "dated": len(when["dated"]), "dates": when["off"],
        "exclusive": where or "", "limited": limited, "limited_by": limited_by, "with": categories.partners_of(brand, code, " | ".join([name, *lines, *[r["title"] for r in good if rank(r) <= 5], *[w for w, n in partner_words.items() if n > 1 or sellers == 1]]), [r.get("note", "") for r in good]), "versions": {k: len(v) for k, v in versions.items()},
        "maker": vote([r["maker"] for r in good if r.get("maker")])[0], "barcode": sorted({r["barcode"] for r in good if r.get("barcode")}),
        "pictures": pictures, "chase": chase, "confirmed": len(owners), "coded": len({owner(r) for r in good if r["code"]}), "evidence": evidence,
        "differ": [{"source": r["source"], "name": r["name"], "url": r["url"]} for r in {r["source"]: r for r in differ}.values()], "words": centre, "also": also, "why": max((r.get("why", "") for r in good), key=len, default=""),
    }


# ---------------------------------------------------------------- the catalogue

ALIASES = {"MGTS1912": "MGTS0019", "S61-HEC2026": "PR640499", "MGT05440": "MGT00544", "BL2126": "19OEM38", "BL2127": "19OEM39", "BL2128": "19OEM40", "T64-005-16BH": "T64-005-BH16"}
NOTHING = re.compile(r"not presented|^check cancelled|^(?:cancelled model|tba|tbd|unknown|coming soon|new releases?|deliveries|greenlight collectibles)\W*$|pr[io]?o?d?u?[iou]?c?u?c?t\s?#|^celebrate|^\W*-?\d+\W*$", re.I)
UNSEEN = "Cancelled before it was shown"
PARTS = re.compile(r"\b(?:containers? set|set of 2 containers?|garage tools?|pit garage|pitbox|diorama|figures?(?: set)?|figurine|display turntable|service tent|car hauler|dry container|parking lot|canopy|wheels? (?:set|sl)|rail art|container base|loose set|tents?|blind box|pack of \d+ cards|capsule 0\d|team crew|combo-?\s?\d+|assortment|celý mix|figurky|strap|t[ -]?shirt|white hat|plate|mascot|golf balls?|clear case|protector|turntable|set di \d)\b", re.I)


def nameless_id(brand, name):
    """The id of a release without a code."""
    return (categories.BRANDS[brand]["id"] + "-" + slug(name)[:70]).lower()


def known_twins():
    """Listings without a code that turned out to be a car with one: by their photos (same.json) or by hand (corrections.json)."""
    twins = {}
    for name, read in (("same.json", dict.items), ("corrections.json", lambda d: ((k, v["same_as"]) for k, v in d.items() if "same_as" in v))):
        path = os.path.join(ROOT, "data", name)
        if os.path.exists(path):
            twins.update(read(json.load(open(path, encoding="utf-8"))))
    return twins


RELEASE_N = re.compile(r"[-–]\s*Release \d+$")


def published():
    """The ids that are on the website now."""
    ids = set()
    for about in categories.BRANDS.values():
        path = os.path.join(ROOT, "data", about["id"] + ".json")
        if os.path.exists(path):
            ids |= {r["id"] for r in json.load(open(path, encoding="utf-8"))["releases"]}
    return ids


def own_cars():
    """Cars without a number that data/corrections.json describes: they are never folded into another one."""
    path = os.path.join(ROOT, "data", "corrections.json")
    fixes = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    return {i for i, fix in fixes.items() if fix.get("name") and not fix.get("same_as") and not fix.get("hide")}


def load():
    rows, twins = [], known_twins()
    for path in glob.glob(os.path.join(ROOT, "cache", "sightings", "*.json")):
        if os.path.basename(path)[:-5] in BY_ID:
            rows += json.load(open(path, encoding="utf-8"))
    out, known = [], {codes.key(r["code"]) for r in rows if r["brand"] == "Tarmac Works"}
    # The yearly pages of Tarmac's wiki only say "Release 2" where the car's own page gives the colour
    better = {(r["source"], codes.key(r["code"])) for r in rows if r["code"] and not RELEASE_N.search(r["name"])}
    rows = [r for r in rows if not (RELEASE_N.search(r["name"]) and (r["source"], codes.key(r["code"])) in better)]
    boxes = {m[1]: r["code"] for r in rows if r["code"].startswith("QZ") and (m := re.search(r"Qube Carz\W*#(\d{3})\b", r["title"], re.I))}  # Qube Carz: the number on the box and the code
    for r in rows:
        if r["code"].startswith("QUBE-"):
            r["code"] = boxes.get(r["code"][5:], r["code"])
        if r["brand"] == "Tarmac Works" and re.search(r"[A-Z0-9]C$", r["code"]) and re.search(r"\bchase\b", r["title"], re.I) and codes.key(r["code"][:-1]) in known:
            r["code"] = r["code"][:-1]  # some shops add a C to the code of the chase car
            r["versions"] = [*r["versions"], *(["Chase"] if "Chase" not in r["versions"] else [])]
        r["code"] = ALIASES.get(r["code"], r["code"])
        other = twins.get(slug(r["code"])) if r["code"] else None  # a mistyped or an old number: everything said there counts for the right one
        while other in twins:
            other = twins[other]
        if other and not other.startswith(categories.BRANDS[r["brand"]]["id"] + "-"):
            r["code"] = other
        if re.match(r"T64(?:A|C|D|F|W)-", r["code"]) or re.match(r"T64(?:TL|SW)-", r["code"]) and not r.update(code=""):
            if re.match(r"T64(?:A|C|D|F|W)-", r["code"]):
                continue
        if re.match(r"AC\d|MGTAC|MGTOM|PRSS|PRAS", r["code"]):
            continue
        if re.fullmatch(r"(?i)\W*cancell?ed(?: model| set)?\W*", r["name"]):  # the number was given to a car that nobody has seen
            if r["source"] != "myminigt":
                continue
            r.update(name=UNSEEN, images=[], cancelled=True)
        r["name"] = re.sub(r"^(?:cancell?ed (?:model|set)|chase car|cancell?ed\W)\W*|\s+cancell?ed$", "", r["name"], flags=re.I).strip() if r["name"] != UNSEEN else r["name"]
        r["name"] = re.sub(r"\bD MODEL (?:MODIFICATION|BEAUTY ON WHEELS|CRAFT)\b", "", re.sub(r"^(?:DM|DBW|DC)\d+\w?(?:/\w)?\s+", "", r["name"]), flags=re.I).strip()
        r["name"] = re.sub(r"^BBR(?:FER|MAS|[A-Z]{3})?64\d{3}\s*|^BBR Models?\W*(?:#\d+)?\W*", "", r["name"], flags=re.I)
        if not r["code"]:  # its dates and photos then count for the car itself
            other = twins.get(nameless_id(r["brand"], nice(r["name"])))
            while other in twins:
                other = twins[other]
            if other and not other.startswith(categories.BRANDS[r["brand"]]["id"] + "-"):
                r["code"] = ALIASES.get(other, other)
        if NOTHING.search(r["name"]) or PARTS.search(r["name"]) and not re.search(r"\b(?:with|w/|\+)\s", r["name"], re.I):
            continue
        out.append(r)
    return out


def merge(rows):
    own = own_cars()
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
        for k in [k for k, (one, group) in made.items() if one["confirmed"] == 1 and all(rank(r) == 6 for r in group) and brand != "Almost Real"]:  # there one digit is another colour
            one, group = made[k]
            tail = re.sub(r"^(?:T64[A-Z]{0,2}|JC64)", "", k)
            twins = [o for o, (other, _) in made.items() if o != k and other["confirmed"] >= 1 and (brand == "Tarmac Works" and re.sub(r"^(?:T64[A-Z]{0,2}|JC64)", "", o) == tail or len(o) == len(k) and sum(a != b for a, b in zip(o, k)) == 1 and (brand != "Tarmac Works" or re.search(r"\d*$", o)[0] == re.search(r"\d*$", k)[0]) or re.fullmatch(re.escape(o) + r"(?:01|\d|WH)", k))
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
            if re.match(r"(?:DM|DBW)\d", k):  # one-off custom builds: a shop that means one gives its number
                continue
            for w in one["words"] | tokens(one["name"]):
                index[w].add(k)
        lost = []
        for r in mine:
            if r["code"] or len(r["name"]) < 8:
                continue
            words = tokens(r["name"])
            if nameless_id(brand, nice(r["name"])) in own:  # described by hand as a car of its own
                lost.append((r, words))
                continue
            near = collections.Counter(k for w in words if len(index[w]) < 400 for k in index[w])
            scored = sorted(((max(weights.likeness(words, made[k][0]["words"]), weights.likeness(words, tokens(made[k][0]["name"]))), k) for k, _ in sorted(near.items(), key=lambda x: (-x[1], x[0]))[:60]), reverse=True)
            if scored and scored[0][0] >= 0.74 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.05):
                one, group = made[scored[0][1]]
                other = tokens(one["name"]) | one["words"]
                numbers = {w for w in words if w.isdigit() and len(w) < 4}, {w for w in other if w.isdigit() and len(w) < 4}
                colours = words & COLOURS, other & COLOURS
                if r.get("pre") and (one["basis"] == "release" and scored[0][0] < 0.9 or any(x.get("listed") and month_number(NOW) - month_number(x["listed"][:7]) > 12 for x in group)):  # still to come, so not the car that is out already
                    lost.append((r, words))
                    continue
                if (not all(numbers) or numbers[0] & numbers[1]) and (not all(colours) or colours[0] & colours[1]) and (r.get("scale") or one["scale"]) in (one["scale"], "?"):
                    group.append(r | {"match": scored[0][0]})
                    notes[f"{brand}: matched by name"] += 1
                    continue
            # A show car: the same model from the same show, in a colour that fits, is the same car
            place, car = show_name(r.get("exclusive")), cars.identify(r["name"])
            if (r.get("exclusive") is not None or categories.DINNER.search(r["title"])) and car[1]:
                fits = [k for k, (one, _) in made.items() if (one["make"], one["model"]) == car and one["scale"] == (r.get("scale") or "1:64")
                        and same_colour(words, tokens(one["name"]) | one["words"]) and "set" not in r["title"].lower()
                        and (place and show_name(one["exclusive"]) == place or weights.likeness(car_only(words), car_only(tokens(one["name"]))) >= 0.9 and not one["exclusive"] and one["type"] != "Regular")]
                if len(fits) == 1:
                    made[fits[0]][1].append(r | {"match": 0.75})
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
            described = any(nameless_id(brand, nice(r["name"])) in own for r in group)
            if len({owner(r) for r in group if r["source"] not in EXTRA}) < 2 and not special and not described or cars.identify(group[0]["name"]) == ("", ""):
                continue
            car, numbers = cars.identify(group[0]["name"]), {w for w in words if w.isdigit() and len(w) < 4}
            if not described and any(weights.likeness(words, one["words"]) > (0.7 if special else 0.66) and (one["make"], one["model"]) == car and same_colour(words, one["words"] | tokens(one["name"]))
                                     and (not numbers or not (other := {w for w in one["words"] if w.isdigit() and len(w) < 4}) or numbers & other) for one, _ in made.values()):
                continue  # the same car, told too vaguely to be sure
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


def newest(r):
    if not r["date"]:
        return ""
    if exact(r["date"]) == 2:
        return r.get("at") or r["date"]
    return f"{r['date'][:4]}-{int(r['date'][6]) * 3:02d}" if exact(r["date"]) else f"{r['date']}-00"


# What sets two releases of the same car in the same colour apart, the most telling first
TELLS = (
    lambda r: (r["exclusive"] or "") + (" dinner car" if r["type"] == "Dinner car" else "") if r["exclusive"] or r["type"] == "Dinner car" else "",
    lambda r: {"Qube Carz": "Qube Carz", "OEM models": "OEM", "Custom builds": "custom build", "Dark Chrome": "Dark Chrome", "TRUCKS64": "", "Enigma": "Enigma"}.get(r["range"], ""),
    lambda r: f"#{int(m[1])}" if r["brand"] == "Tarmac Works" and "#" not in r["name"] and (m := re.search(r"-\d\d[A-Z]+(\d{1,3})$", r["code"] or "")) else "",
    lambda r: r["type"] if r["type"] != "Regular" else "",
    lambda r: f"{r['date'][:4]} release" if r["date"] and r["status"] == "released" else "",
    lambda r: r["code"] or r["id"],
)


def distinct(releases):
    """No two releases of a brand share one name: the event, the shop, the race number, the year or, at last, the product number is added."""
    for tell in TELLS:
        groups = collections.defaultdict(list)
        for r in releases:
            if r["status"] != "cancelled" and r["name"] != UNSEEN:
                groups[r["brand"], r["scale"], re.sub(r"\W+", " ", r["name"].lower()).strip()].append(r)
        for group in groups.values():
            said = [tell(r).strip() for r in group]
            if len(group) > 1 and len(set(said)) > 1:
                for r, what in zip(group, said):
                    if what and what.lower() not in r["name"].lower():
                        r["name"] += f" – {what}"


LOGO = re.compile(r"momaco\.fr/img/m/|/(?:no-?image|coming-?soon|placeholder)[^/]*$", re.I)


def own_photos(releases):
    """A shop's page for several cars shows them all. A picture whose file name gives another car's number goes, and one that two cars share comes last."""
    codes_of, shared = collections.defaultdict(set), collections.Counter(p["url"].split("?")[0] for r in releases for p in r["pictures"])
    for r in releases:
        if r["code"]:
            codes_of[r["brand"]].add(codes.key(r["code"]))
    plain = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    tail = lambda code: re.sub(r"^t64[a-z]{0,2}?(?:tl)?(?=\d{3})", "", plain(code))
    for r in releases:
        r["pictures"] = [p for p in r["pictures"] if not LOGO.search(p["url"])]
        if r["code"] and not re.search(r"\bsets?\b", r["name"], re.I) and not r["code"].startswith("MGTS"):  # a set shows its cars
            mine, known = tail(r["code"]), codes_of[r["brand"]]
            def foreign(p):
                file = urllib.parse.unquote(p["url"].split("?")[0].split("/revision")[0].rsplit("/", 1)[-1]).rsplit(".", 1)[0]
                said = [c for c, _ in codes.read(r["brand"], file.replace("_", " ")) if codes.key(c) in known and plain(c) in plain(file)]
                return bool(said) and mine not in plain(file) and not any(tail(c).startswith(mine) or mine.startswith(tail(c)) for c in said)
            r["pictures"] = [p for p in r["pictures"] if not foreign(p)] or r["pictures"]
        r["pictures"].sort(key=lambda p: shared[p["url"].split("?")[0]] > 1)


def finish(releases, corrections):
    """Ids, corrections by hand, and the gaps shown on the site."""
    own_photos(releases)
    seen, out, online = set(), [], published()
    for r in releases:
        r["id"] = slug(r["code"]) + r.pop("id_suffix", "") if r["code"] else nameless_id(r["brand"], r["name"])
        if not r["code"]:  # its name can change from week to week; its address and its corrections must not
            r["id"] = min([r["id"], *r["aliases"]], key=lambda i: (not (corrections.get(i, {}).get("name") or corrections.get(i, {}).get("hide")), i not in online, "same_as" not in corrections.get(i, {}), i != r["id"], i))
        r.pop("aliases")
        while r["id"] in seen:
            r["id"] += "-2"
        seen.add(r["id"])
        fix = corrections.get(r["id"], {})
        if fix.get("hide"):
            continue
        r.update({k: v for k, v in fix.items() if k not in ("why", "same_as", "photos")})
        if fix.get("name") and not {"make", "model"} & set(fix):  # the name by hand tells the car better
            found = cars.identify(fix["name"], r["make"])
            r["make"], r["model"] = found if found[1] else (found[0] or r["make"], r["model"])
        if fix.get("photos") == []:  # none of the pictures shows the model
            r["pictures"], r["chase"] = [], []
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
    distinct(out)
    order = list(categories.BRANDS)
    out.sort(key=lambda r: r["code"], reverse=True)
    out.sort(key=newest, reverse=True)  # by day and time; a month without a day comes after the days of that month
    out.sort(key=lambda r: order.index(r["brand"]))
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
