"""One reader per kind of source. Each yields sightings: what one source says about one product, nothing merged."""
import datetime
import html
import json
import os
import re
import urllib.parse

from bs4 import BeautifulSoup

import codes
import net
import text

OURS = re.compile(r"mini[\s-]?gt|kaido|\bBBR\b.{0,12}(?:#|64)|tarmac|pop[\s-]?race|\bT(?:64|43)[A-Z]{0,2}-|PR64|\bMGT\d|KHMG|\bmijo\b|almost[\s-]?real|\bar\s?-?box\b", re.I)
OTHER_MAKERS = re.compile(r"\b(?:inno\s?(?:64|models?)|era car|hot wheels|matchbox|majorette|tomica|greenlight|jada|m2 machines|bburago|maisto|time ?micro|solido|spark|gcd|dcm|mega gear|"
                          r"focal horizon|hobby japan|kyosho|tiny city|para64|street weapon|star model|error404|johnny lightning|cm model|veloce|master model|ghost player|"
                          r"minichamps?(?:\s?64)?|werk\s?83|kj miniatures|curitiba\s?64|fuelme|stance hunters|finclassically|time model|fast speed|private goods|top speed|topspeed|sparky|bm creations|unique model|action city|liberty64|rhino model|xf model|ignition model)\b", re.I)


def brand_of(title, vendor="", kind="", sku=""):
    """Which of the three makers a listing is for, or None."""
    ar = r"almost[\s-]?real|\bar\s?-?box\b"
    for source in (sku, title):
        for brand in codes.BRANDS[:3]:
            if codes.read(brand, source):
                return brand
    if re.match(r"\W*schuco\b", title or "", re.I) and not re.search(r"tarmac", title, re.I):  # Schuco's own cars, which Tarmac only sells
        return None
    if re.search(ar, f"{title} | {vendor} | {kind}", re.I) and not re.search(r"arrma|spektrum", f"{vendor} {title}", re.I):
        return "Almost Real"
    for source in (title, kind, vendor):
        if re.search(r"tarmac", source or "", re.I):
            return "Tarmac Works"
        if re.search(r"pop\s?-?race", source or "", re.I):
            return "Pop Race"
        if re.search(r"mini\s?-?gt(?!\d)|kaido\s?.?\s?house", source or "", re.I):
            return "MINI GT"
        if OTHER_MAKERS.search(source or ""):
            return None
    return None


def scale_of(title, code="", kind=""):
    if code.startswith("T43"):
        return "1:43"
    if code.startswith("T18"):
        return "1:18"
    m = re.search(r"\b1\s?[:/]\s?(\d\d)\b", f"{title} {kind}")
    return f"1:{m[1]}" if m else "1:64"


def sighting(brand, title, url, code="", versions=(), images=(), **more):
    return {"brand": brand, "code": code, "name": text.name(title), "title": re.sub(r"\s+", " ", html.unescape(title or "")).strip(), "url": url,
            "versions": [v for v in versions if v], "images": [i for i in images if i], **{k: v for k, v in more.items() if v not in (None, "", [], False)}}


# ---------------------------------------------------------------- shops

def on_sale_since(created, published):
    """(moment, sure): when a listing went on sale. A shop that shows an old listing again only proves that it had the car by then."""
    if not published:
        return created or "", bool(created)
    if not created or published <= created:
        return published, True
    days = (datetime.datetime.fromisoformat(published) - datetime.datetime.fromisoformat(created)).days
    return published, days <= 10


def picture_names(images, counts=False):
    """The pictures' file names, which often hold the product number. One shop (`counts`) numbers its pictures right behind it: "PRDC0021.jpg", "PRDC0022.jpg" are two of PRDC002."""
    names = [re.sub(r"\.\w+$", "", i.rsplit("/", 1)[-1].split("?")[0]).replace("_", " ") for i in images[:3]]
    counted = counts and len(names) > 1 and re.search(r"[^0]1$", names[0]) and names[1] == names[0][:-1] + "2"
    alone = counts and len(names) == 1 and re.search(r"(?:-[A-Z]{2,4}|\bPR640\d{3}|\bPR(?:DC|E|T)\d{3}|\bALM\d{9})1$", names[0])
    return " ".join(n[:-1] for n in names) if counted or alone else " ".join(names)


def _listing(source, title, url, sku="", vendor="", kind="", tags=(), body="", images=(), listed=None, available=None, variants=(), waiting=False, sure=True, first=None):
    """Shared by every shop: turns one product into sightings, or nothing if it is not one of our cars."""
    title = html.unescape(title or "")
    proof = f"{sku} {picture_names(images, source.get('counts_pictures'))}" if OTHER_MAKERS.search(title) else sku  # a Minichamps x Tarmac car, when only its pictures carry Tarmac's number
    brand = brand_of(title, vendor, kind, proof)
    if not brand or OTHER_MAKERS.search(title) and not codes.read(brand, f"{proof} {title}"):
        return
    if text.SKIP.search(title) and not text.KEEP.search(title) or re.search(r"\bdamaged?\b", f"{sku} {' '.join(tags)}", re.I):
        return
    scale = scale_of(title, "", kind)
    if brand == "Almost Real":  # they make three sizes; the code says which
        found = next(iter(codes.read(brand, sku) or codes.read(brand, title)), None)
        said = re.search(r"\b1\s?[:/]\s?(\d\d)\b", f"{title} {kind}")
        scale = codes.ar_scale(found[0]) if found else scale if said else "?"
    elif scale not in ("1:64", "1:43") and not (brand == "Tarmac Works" and scale == "1:18"):
        return
    if not title.strip():
        return
    if re.search(r"\bset of (?:[4-9]|\d\d)\b|\bcomplete set\b|\bcase of\b|\b\d+\s?pcs? (?:set|case)\b|\blot of\b|\bfull set\b", title, re.I) and not re.search(r"MGTS\d", f"{sku} {title}"):
        return
    skus = [sku, *[v.get("sku") or "" for v in variants]]
    found = {}
    for part in [*skus, title]:
        for code, versions in codes.read(brand, part):
            have = found.setdefault(code, [])
            have.extend(v for v in versions if v not in have)
        if found and part is title:
            break
    if not found and brand == "MINI GT" and source.get("number_last"):  # "... Gulf Blue with Black Livery #1365 BOX"
        m = re.search(r"#(?:KHM)?(\d{3,4})\s*\(?(?:BOX|BLISTER)?\)?\s*(?:\W*pre-?\s?order\W*)?$", title, re.I)
        if m:
            found[f"KHMG{m[1]}" if re.search(r"kaido", title, re.I) else f"MGT{int(m[1]):05d}"] = []
    if not found and brand == "Pop Race" and source.get("pop_numbers"):  # "LB-Super Silhouette S15 #585 Indonesia Diecast Expo 2026", "RX-8 Re-Amemiya 471 Tokyo Auto Salon"
        numbers = re.findall(r"#\s?([1-6]\d\d)\b", title) or [n for n in re.findall(r"(?<![\w#])([1-6]\d\d)(?=\s+tokyo auto|\s*\.|\s*$)", title, re.I) if n not in ("190", "620")]
        if numbers:
            found[f"PR640{numbers[-1]}"] = []
    if len(found) == 2 and brand == "Pop Race":  # one car with Pop Race's own number and the one XCarToys gives it
        own = [c for c in found if c.startswith("PR64")]
        if len(own) == 1 and any(re.match(r"[SX]\d", c) for c in found):
            found = {own[0]: found[own[0]]}
    if not found:
        for code, versions in codes.read(brand, " ".join(skus), loose=True) or codes.read(brand, title, loose=True) or codes.read(brand, picture_names(images, source.get("counts_pictures"))):
            found[code] = versions
            break
    if any(re.match(r"MGTAC|MGTOM|T64[ACDFW]-", c) for c in found):  # tools, containers, dioramas, figures and wheels
        return
    if len(found) > 2:  # a listing for several cars says nothing certain about any of them
        return
    plain = re.sub(r"<[^>]+>", " ", html.unescape(body or ""))
    chase = bool(re.search(r"\bchase\b", re.sub(r"chance of(?: a)? chase|chase possible|possible chase", "", title, flags=re.I), re.I))
    pre = waiting or bool(text.PREORDER.search(" ".join([title, *skus, *tags])))
    promised = text.eta(f"{title} . {plain[:1500]}") or (pre and next((d for d in (text.date(t) for t in tags if re.search(r"20[23]\d", t)) if d), None)) or None
    if pre and not promised:
        promised = text.date(" ".join(s for s in skus if "PRE-ORDER" in s.upper()).replace("-", " ")) or None
    for code, versions in found.items() or [("", [])]:
        versions = [*versions, *(["Chase"] if chase and "Chase" not in versions else [])]
        if re.search(r"\bblister\b", title, re.I) and "Blister" not in versions:
            versions.append("Blister")
        for side, word in (("LHD", r"\bLHD\b|left[- ]hand"), ("RHD", r"\bRHD\b|right[- ]hand")):
            if re.search(word, title, re.I) and side not in versions:
                versions.append(side)
        yield sighting(brand, title, url, code, versions, images, pre=pre, eta=promised, listed=None if pre else listed, first=(first or listed or "")[:10],
                       now=bool(source.get("stock") and available and not pre), again=bool(listed and not pre and not sure),
                       limited=text.limited(title) or text.limited(plain[:2500], prose=True), exclusive=text.exclusive(f"{title} | {' | '.join(tags)}"), scale=scale if scale != "1:64" else None)


def shopify(source):
    host, fresh = source["host"], 0.5 if source.get("stock") else 3.0
    rows, waiting = {}, set()
    for shelf in source.get("waiting", []):  # shops that keep their pre-orders apart and do not say so in the name
        for page in range(1, 40):
            data = net.get_json(f"https://{host}/collections/{shelf}/products.json?limit=250&page={page}", max_age_days=fresh)
            if not data or not data.get("products"):
                break
            waiting |= {p["id"] for p in data["products"]}
    for shelf in source.get("arrived", []):
        for page in range(1, 40):
            data = net.get_json(f"https://{host}/collections/{shelf}/products.json?limit=250&page={page}", max_age_days=fresh)
            if not data or not data.get("products"):
                break
            waiting -= {p["id"] for p in data["products"]}
    for path in [""] + [f"/collections/{c}" for c in source.get("collections", [])]:
        for page in range(1, 101):
            data = net.get_json(f"https://{host}{path}/products.json?limit=250&page={page}", max_age_days=fresh)
            if not data or not data.get("products"):
                break
            for p in data["products"]:
                rows[p["id"]] = p
    for p in rows.values():
        variants = p.get("variants") or []
        tags = p.get("tags") or []
        head = " ".join([p["title"], p.get("vendor") or "", p.get("product_type") or "", *[v.get("sku") or "" for v in variants]])
        if not OURS.search(head):
            continue
        since, sure = on_sale_since(p.get("created_at"), p.get("published_at"))
        deposit = any(o.get("name", "").lower() == "deposit" for o in p.get("options") or []) or any(t.lower().startswith("deposit=") for t in tags)
        yield from _listing(source, p["title"], f"https://{host}/products/{p['handle']}", (variants[0].get("sku") or "") if variants else "", p.get("vendor") or "", p.get("product_type") or "",
                            tags, p.get("body_html") or "", [i["src"].split("?")[0] for i in p.get("images", []) if i.get("src")], since, any(v.get("available") for v in variants), variants,
                            waiting=deposit or p["id"] in waiting, sure=sure, first=p.get("created_at"))


def _embedded(page):
    """The product a Shopify page carries in its scripts, as the shop itself describes it."""
    best = None
    for m in re.finditer(r"product[\"']?\s*:\s*(?=\{\s*[\"']id[\"']\s*:\s*\d+)|<script[^>]*json[^>]*>\s*(?=\{\s*\"id\"\s*:\s*\d+)", page):
        try:
            p = json.JSONDecoder(strict=False).raw_decode(page, m.end())[0]
        except ValueError:
            continue
        if p.get("variants") and len(p) > len(best or {}):
            best = p
    return best


def archived_shop(source):
    """A maker's own product pages that left its shop, as kept by the Internet Archive."""
    host = source["host"]
    pages = {}
    for scope in (f"www.{host}/*", f"{host}/*"):
        listing = net.get_json(f"https://web.archive.org/cdx/search/cdx?url={scope}&output=json&fl=original,timestamp&collapse=urlkey&filter=statuscode:200&filter=mimetype:text/html"
                               "&filter=original:.*/products/[^/?.]%2B$&limit=40000", max_age_days=30) or []
        for address, moment in listing[1:]:
            handle = urllib.parse.unquote(address.rsplit("/", 1)[-1]).lower()
            english = not re.search(r"/(?:en-)?[a-z]{2}(?:-[a-z]{2})?/", address)
            if (english, moment) > pages.get(handle, ((False, ""), ""))[0]:
                pages[handle] = ((english, moment), address)
    for handle, ((_, moment), address) in sorted(pages.items()):
        if re.search(r"american-diorama|figures?-set|t-shirt|-tee\b|\bcap\b|catalog|collectors-guide|sticker|poster-|keychain|lanyard|tote", handle):
            continue
        page = net.get(f"https://web.archive.org/web/{moment}id_/{address}", max_age_days=9999)
        p = _embedded(page or "")
        if not p:
            continue
        variants = p.get("variants") or []
        images = [re.sub(r"^//", "https://", i if isinstance(i, str) else i.get("src") or "").split("?")[0] for i in p.get("images") or p.get("media") or []]
        made = (p.get("created_at") or p.get("published_at") or "")[:10]
        for row in _listing(source, p.get("title") or "", f"https://web.archive.org/web/{moment}/{address}", (variants[0].get("sku") or "") if variants else "", p.get("vendor") or "", p.get("type") or "",
                            [t for t in p.get("tags") or [] if isinstance(t, str)], p.get("description") or "", images, None, False, variants):
            row.pop("pre", None)
            row["listed"] = row["first"] = made  # it was in the shop by then; merge.py uses that only when nobody else gives a date
            yield row


def woocommerce(source):
    for query in source["queries"]:
        for page in range(1, 40):
            raw = net.get(f"https://{source['host']}/wp-json/wc/store/v1/products?search={urllib.parse.quote(query)}&per_page=100&page={page}", max_age_days=0.5 if source.get("stock") else 3.0) or ""
            start = raw.find('[{"id"')  # some shops print markup before the data
            data = json.loads(raw[start:]) if start >= 0 else None
            if not isinstance(data, list) or not data:
                break
            for p in data:
                shelves = " ".join(c.get("name", "") for c in p.get("categories") or [])
                day = re.match(r"TW-(\d\d)(\d\d)(\d\d)-", p.get("sku") or "") if source.get("dated_sku") else None  # Tooney Wheels numbers its listings by day
                yield from _listing(source, p.get("name"), p.get("permalink"), p.get("sku") or "", kind=shelves, available=p.get("is_in_stock") and p.get("is_purchasable"), waiting=bool(re.search(r"pre-?\s?order", shelves, re.I)),
                                    listed=f"20{day[3]}-{day[2]}-{day[1]}" if day else None,
                                    tags=[t.get("name", "") for t in p.get("tags") or []], body=f"{p.get('short_description')} {p.get('description')}", images=[i["src"] for i in p.get("images") or [] if i.get("src")])
            if len(data) < 100:
                break


def karzanddolls(source):
    for path in source["paths"]:
        page = net.get(f"https://{source['host']}/{path}", max_age_days=0.5)
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page or "", re.S)
        if not m:
            continue
        for value in json.loads(m[1])["props"]["pageProps"].values():
            for p in value if isinstance(value, list) else []:
                if isinstance(p, dict) and p.get("pro_name"):
                    yield from _listing(source, p["pro_name"], f"https://{source['host']}/{path}", p.get("sku") or "", waiting="pre-order" in path or bool(p.get("is_preorder")), available=bool(p.get("in_stock")),
                                        listed=min((i["created_at"].split(".")[0] + "+00:00" for i in p.get("prd_images") or [] if isinstance(i, dict) and i.get("created_at")), default=None),  # the photos are added when the car goes on sale
                                        images=[source["images"] + i["pro_images"] for i in p.get("prd_images") or [] if isinstance(i, dict) and i.get("pro_images")])


def onesixtyfour(source):
    """1isto64.com: names and stock on its brand pages, no codes and no dates."""
    for shelf, brand in source["paths"].items():
        seen = set()
        for page in range(1, 20):
            soup = BeautifulSoup(net.get(f"https://{source['host']}/collections/{shelf}" + (f"?page={page}" if page > 1 else ""), max_age_days=0.5) or "", "lxml")
            fresh = [a for a in soup.select('a[href*="/products/"]') if a["href"] not in seen]
            if not fresh:
                break
            for a in fresh:
                if a["href"] in seen:
                    continue
                seen.add(a["href"])
                card = a
                while card.parent and len({x["href"] for x in card.parent.select('a[href*="/products/"]')}) == 1:
                    card = card.parent
                words, img = re.sub(r"\s+", " ", card.get_text(" ")).strip(), card.select_one("img[alt]")
                name = max((x.get_text(" ", strip=True) for x in card.select('a[href*="/products/"]')), key=len, default="") or (img["alt"] if img else "")
                if len(name) < 8:
                    continue
                yield from _listing(source, name, urllib.parse.urljoin(f"https://{source['host']}", a["href"]), vendor=brand, waiting=bool(re.search(r"coming soon|pre-?order", words, re.I)),
                                    available="sold out" not in words.lower())


def prestashop(source):
    """momaco.fr"""
    for path in source["paths"]:
        for page in range(1, 60):
            soup = BeautifulSoup(net.get(f"https://{source['host']}/{path}?page={page}") or "", "lxml")
            rows = soup.select(".product_list-reference")
            if not rows:
                break
            fresh = False
            for ref in rows:
                box = ref
                while box and not box.select_one("h5.product-name a"):
                    box = box.parent
                while box and not box.select_one("img"):
                    box = box.parent
                if not box:
                    continue
                link, img = box.select_one("h5.product-name a"), box.select_one("img")
                fresh = True
                src = img.get("data-src") or img.get("data-full-size-image-url") or img.get("src") or ""
                yield from _listing(source, link.get_text(" ", strip=True), link["href"], ref.get_text(" ", strip=True).replace("Reference:", "").strip(), vendor=source["paths"][path], images=[src] if src.startswith("http") else [])
            if not fresh or not soup.select(f'a[href*="page={page + 1}"]'):
                break


def cards(source):
    """Shops whose shelves are plain pages of cards: a link with the name, and a picture. `paths` gives each shelf its maker, or the show its cars were made for."""
    for path, about in source["paths"].items():
        maker, event = (about, "") if about in codes.BRANDS else ("", about)
        seen = set()
        for page in range(60):
            soup = BeautifulSoup(net.get(f"https://{source['host']}/{path}" + (source["next"].format(page=page + 1, offset=page * 60) if page else "")) or "", "lxml")
            fresh = 0
            for card in soup.select(source["card"]):
                link, img = card.select_one(source["link"]), card.select_one("img")
                if not link or not link.get("href") or link["href"] in seen:
                    continue
                seen.add(link["href"])
                fresh += 1
                planned = bool(source.get("sold")) and not re.search(source["sold"], card.get_text(" "), re.I)  # an old catalogue: this car was announced, and the shop never had it
                title = (link.get("title") or (img.get("title") or img.get("alt") if img else "") or link.get_text(" ", strip=True)).strip()
                number = re.match(r"\W*(?:\[[^\]]*\]\W*)*#(\d{1,4})\s+(MINI\s?GT|KAIDO)", title, re.I)  # "[UNSEALED] #741 MINI GT ..."
                sku = "" if not number else f"KHMG{int(number[1]):03d}" if number[2].upper() == "KAIDO" or re.search(r"kaido\s?house", title, re.I) else f"MGT{int(number[1]):05d}"
                src = (img.get("data-full-size-image-url") or img.get("data-src") or img.get("src") or "") if img else ""
                for row in _listing(source, title + (f" | {event} exclusive" if event and event.lower() not in title.lower() else ""), link["href"], sku, vendor=maker, images=[src] if src.startswith("http") else []):
                    if planned:
                        row.update(pre=True, planned=True, images=[])  # the pictures show the real car
                    yield row
            if not fresh:
                break


def bigcommerce(source):
    """livecarmodel.com, fairfieldcollectibles.com: the code is on the product card."""
    for path, vendor in source["paths"].items():
        for page in range(1, 80):
            soup = BeautifulSoup(net.get(f"https://{source['host']}/{path}{'' if path.endswith('.html') else '/'}?page={page}") or "", "html.parser")
            cards = [c for c in soup.select("article.card, li.product .card") if not c.select_one("article.card")]
            if not cards:
                break
            for card in cards:
                link = card.select_one(".card-title a, h4 a, h3 a")
                if not link:
                    continue
                words = card.get_text(" ", strip=True)
                sku = re.search(r"sku:\s*([^\s|]+(?:\s\w+)?)", words, re.I)
                img = card.select_one("img")
                src = (img.get("data-src") or (img.get("data-srcset") or "").split(" ")[0] or img.get("src") or "") if img else ""
                src = re.sub(r"/stencil/[^/]+/", "/stencil/1280x1280/", src)
                alt = (img.get("alt") or "").split(" ")[-1] if img else ""  # some shops only put the code in the picture's description
                yield from _listing(source, link.get_text(" ", strip=True), urllib.parse.urljoin(f"https://{source['host']}", link["href"]), sku[1] if sku else alt if re.search(r"\d{3}", alt) else "", vendor=vendor,
                                    tags=["pre-order"] if re.search(r"pre-?order now", words, re.I) else [], images=[src.replace("/500x659/", "/1280x1280/")] if src.startswith("http") else [])
            if not soup.select('.pagination-item--next a, a[rel="next"], link[rel="next"]'):
                break


def bachmann(source):
    for page in range(1, 40):
        soup = BeautifulSoup(net.get(f"https://{source['host']}/category/die-cast-and-readymade/minigt?page={page}") or "", "lxml")
        cards = soup.select(".thumbnail")
        if not cards:
            break
        for card in cards:
            link, img = card.select_one("h3 a"), card.select_one("img")
            code = codes.read("MINI GT", card.get_text(" ", strip=True))
            if link and code:
                yield from _listing(source, link.get_text(" ", strip=True), link["href"], (re.search(r"(?:MGT|KHMG)[\w-]+", card.get_text(" "), re.I) or [""])[0], vendor="MINI GT",
                                    images=[urllib.parse.urljoin(f"https://{source['host']}", img["src"])] if img else [])


# ---------------------------------------------------------------- catalogues

def modelcar(source):
    """modelcar.com, a price guide: names, codes and the year of the real car. No dates."""
    for path, brand in source["paths"].items():
        for page in range(1, 60):
            page_html = net.get(f"https://{source['host']}/modelcars/{path}?page={page}")
            links = re.findall(r'<a href="(https://www\.modelcar\.com/modelcars/[^"]+)"\s+title="([^"]+)".*?<img[^>]+?src="([^"]*)"', page_html or "", re.S)
            if not links:
                break
            for url, title, image in links:
                for code, versions in codes.read(brand, title)[:1]:
                    scale = codes.ar_scale(code) if brand == "Almost Real" else scale_of(title)
                    # Its pictures are small, so only a car that nobody else has a picture of needs them
                    yield sighting(brand, title, url, code, versions, [image] if "/pricewatch/" in image else [], scale=scale if scale != "1:64" else None)


def hlj(source, budget=80):
    """HobbyLink Japan: exact release dates and barcodes. The site is slow, so a run keeps what is known and reads a limited number of new or upcoming items."""
    base = f"https://{source['host']}"
    path = os.path.join(net.ROOT, "cache", "sightings", source["id"] + ".json")
    known = {r["url"]: r for r in json.load(open(path, encoding="utf-8"))} if os.path.exists(path) else {}
    links = set(known)
    for query in ("mini+gt&Maker2=MINI+GT", "tarmac+works&Maker2=Tarmac+Works", "pop+race&Maker2=POP+RACE", "kaido+house"):
        for page in range(1, 4):  # the newest items come first
            found = re.findall(r'<p class="product-item-name\s*">\s*<a\s+href="(/[^"]+)"', net.get(f"{base}/search/?Word={query}&Page={page}") or "")
            links |= {base + link for link in found if re.search(r"-(?:mng|tmw|ppr)", link) and not re.search(r"mgtom|t-shirt|sweatshirt|keyring", link)}
    listed = os.path.join(net.ROOT, "cache", "hlj_links.json")  # item pages already read on this computer
    if os.path.exists(listed):
        links |= {base + link for link in json.load(open(listed, encoding="utf-8")) if net.on_disk(base + link, 60)}
    today = text.datetime.date.today().isoformat()
    for url in sorted(links, key=lambda u: (u in known, known.get(u, {}).get("date", "") < today, u)):
        page = net.get(url, max_age_days=60) if net.on_disk(url, 60) else None
        if not page and budget > 0 and (url not in known or known[url].get("date", "") >= today):
            budget -= 1
            page = net.get(url, max_age_days=60)
        row = _hlj_item(page, url) if page else None
        if row or url in known:
            yield row or known[url]


def _hlj_item(page, url):
    m = re.search(r'<script type="application/ld\+json">(\s*\{.*?"@type": "Product".*?)</script>', page, re.S)
    if not m:
        return None
    words = re.sub(r"\s+", " ", BeautifulSoup(page, "lxml").get_text(" "))
    title = html.unescape(json.loads('"' + re.search(r'"name": "((?:[^"\\]|\\.)*)"', m[1])[1] + '"'))
    sku = re.search(r'"sku": "([^"]+)"', m[1])[1]
    maker = (re.search(r"Manufacturer:\s*(.{2,30}?)\s*(?:×|Item Size|$)", words) or ["", ""])[1]
    brand = brand_of(title, maker, "", re.sub(r"^(?:MNG|TMW|PPR)(?=[A-Z])", "", sku))
    if not brand or text.SKIP.search(title) and not text.KEEP.search(title) or scale_of(title) not in ("1:64", "1:43"):
        return None
    found = codes.read(brand, re.sub(r"^(?:MNG|TMW|PPR)(?=[A-Z])", "", sku)) or codes.read(brand, title) or [("", [])]
    code, versions = found[0]
    if re.match(r"MGTAC|MGTOM", code):
        return None
    for side, word in (("LHD", r"left[- ]hand"), ("RHD", r"right[- ]hand")):
        if re.search(word, title, re.I) and side not in versions:
            versions.append(side)
    day = text.date((re.search(r"Release Date:\s*([\d/]+)", words) or ["", ""])[1])
    waiting = bool(re.search(r"preorder|Future Release|Expected release date", words[:6000], re.I))
    images = list(dict.fromkeys("https:" + i for i in re.findall(r'(?:https:)?(//www\.hlj\.com/productimages/[^"\'?]+)', page)))
    return sighting(brand, title, url, code, versions, images, date=day, barcode=(re.search(r"JAN Code:\s*(\d{12,13})", words) or ["", ""])[1],
                    pre=waiting and bool(day) and day > text.datetime.date.today().isoformat(), exclusive=text.exclusive(title))


def myminigt(source):
    index = net.get("https://myminigt.com/sitemap.xml", max_age_days=10) or ""
    for url in [html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", index) if "modelId=" in u]:
        page = net.get(url, max_age_days=60)
        m = re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page or "", re.S)
        if not m:
            continue
        node = next((n for n in json.loads(m[1]).get("@graph", []) if n.get("@type") == "Product"), None)
        if not node:
            continue
        title = re.sub(r"\s+", " ", node["name"].replace("\u0421", "C")).strip()
        sku, said, group = str(node.get("sku") or "").strip(), (node.get("description") or "").lower(), (node.get("category") or "").strip()
        found = codes.read("MINI GT", title) or codes.read("MINI GT", sku)
        if not found and re.fullmatch(r"0\d\d", sku):
            found = codes.read("MINI GT", f"QZ{sku}")
        if not found and re.fullmatch(r"S\d{4}", sku, re.I):
            found = [(f"MGT{sku.upper()}", [])]
        if not found and re.fullmatch(r"64\d{3}", sku):
            found = [(f"BBR{sku}", [])]
        if not found and sku.isdigit():
            found = [(f"MGT{int(sku):05d}", [])]
        if not found:
            found = [(sku.upper(), [])] if re.search(r"\d", sku) else [("", [])]
        code, versions = found[0]
        if re.match(r"MGTAC|MGTOM", code):
            continue
        name = re.sub(r"^(?:KHMG|KHC|MGTS?|KH)\s?-?\d+\w*\s*[-–:]*\s*", "", title)
        yield sighting("MINI GT", name, url, code, versions, [node.get("image")], announced=text.date(node.get("releaseDate")), group=group if group.upper() != "REGULAR" else None,
                       pre="pre order" in said or "pre-order" in said, cancelled="cancelled" in said, make=(node.get("brand") or {}).get("name"), exclusive=text.exclusive(f"{title} | {group}"))


def official_minigt(source):
    base = "https://minigt.tsm-models.com/index.php"
    groups = {}
    for i, label in re.findall(r'<a[^>]+action=product-list&(?:amp;)?b_id=(\d+)[^>]*>(.*?)</a>', net.get(base + "?action=product", max_age_days=9) or "", re.S):
        label = re.sub(r"\s+", " ", BeautifulSoup(label, "lxml").get_text(" ")).strip()
        groups[i] = groups.get(i) or label
    seen = {}
    for group, label in groups.items():
        for page in range(1, 200):
            ids = set(re.findall(r"action=product-detail&(?:amp;)?id=(\d+)", net.get(f"{base}?action=product-list&b_id={group}&p={page}", max_age_days=9) or ""))
            if not ids:
                break
            for i in ids:
                seen.setdefault(i, []).append(label)
    for i, labels in seen.items():
        url = f"{base}?action=product-detail&id={i}"
        soup = BeautifulSoup(net.get(url, max_age_days=60) or "", "lxml")
        title, info = soup.find(class_="pro-name"), soup.find(class_=re.compile(r"info[-_]list", re.I))
        if not title or not info:
            continue
        facts = {}
        for li in info.find_all("li"):
            words = li.get_text(" ", strip=True)
            for label in ("Item No.", "Scale", "Marque", "Status"):
                if words.lower().startswith(label.lower()):
                    facts[label] = words[len(label):].strip(" :")
        found = codes.read("MINI GT", facts.get("Item No.", ""))
        code, versions = found[0] if found else (facts.get("Item No.", ""), [])
        if not code or re.match(r"MGTAC|MGTOM|A[C\d]", code) or "64" not in facts.get("Scale", "1:64"):
            continue
        images = []
        for box in soup.find_all(class_="product_box"):
            if box.find_parent(class_="related_pro"):
                continue
            img = box if box.name == "img" else box.find("img")
            src = (img.get("src") or img.get("data-src") or "") if img else ""
            if re.search(r"product_pic_big|upload/picfile", src):
                images.append(urllib.parse.urljoin("https://minigt.tsm-models.com/", src))
        status = facts.get("Status", "")
        yield sighting("MINI GT", title.get_text(" ", strip=True), url, code, versions, dict.fromkeys(images), make=facts.get("Marque"), pre=bool(re.search("pre", status, re.I)),
                       cancelled=bool(re.search("cancel", status, re.I)), groups=[g for g in labels if re.search(r"kaido|qube|007|exclusive|limited|\bset\b", g, re.I)],
                       official=True, status=status)


# ---------------------------------------------------------------- news

def diecastsociety(source):
    posts = {}
    for query in ("mini gt", "kaido house", "tarmac works", "pop race"):
        for page in range(1, 30):
            data = net.get_json(f"https://diecastsociety.com/wp-json/wp/v2/posts?search={query.replace(' ', '+')}&per_page=50&page={page}&_fields=id,date,link,title,content", max_age_days=9)
            if not data:
                break
            posts.update((p["id"], p) for p in data)
            if len(data) < 50:
                break
    for page in range(1, 30):  # their Almost Real section
        data = net.get_json(f"https://diecastsociety.com/wp-json/wp/v2/posts?categories=123&per_page=50&page={page}&_fields=id,date,link,title,content", max_age_days=9)
        if not data:
            break
        posts.update((p["id"], {**p, "ar": True}) for p in data)
        if len(data) < 50:
            break
    for p in posts.values():
        soup = BeautifulSoup(p["content"]["rendered"], "lxml")
        images = [re.sub(r"-\d+x\d+(\.\w+)$", r"\1", i.get("src") or i.get("data-src") or "") for i in soup.find_all("img")]
        body = soup.get_text("\n")
        title = html.unescape(re.sub(r"<[^>]+>", "", p["title"]["rendered"]))
        promised = text.eta(body[:1500])
        brands = [b for b, words in (("MINI GT", r"mini\s?gt|kaido|tsm"), ("Tarmac Works", "tarmac"), ("Pop Race", r"pop\s?-?race"), ("Almost Real", r"almost[\s-]?real|\bAR\b")) if re.search(words, title, re.I)]
        if p.get("ar"):
            brands = ["Almost Real"]
        # "Product# 620412001" under a headline that names the car
        numbers = re.search(r"pr[io]o?u?d?uc?t\s?#([^\n]*)", body, re.I)
        alone = {b: codes.read(b, numbers[1]) for b in brands} if numbers and len(brands) == 1 else {}
        for line in {re.sub(r"\s+", " ", l).strip() for l in body.split("\n")}:
            for brand in codes.BRANDS:
                if brand == "Almost Real" and brands != ["Almost Real"]:  # bare numbers mean nothing elsewhere
                    continue
                found = codes.read(brand, line)
                if len(found) != 1 or brands and brand not in brands:
                    continue
                code, versions = found[0]
                name = text.name(line)
                if len(name) < 6 and alone.get(brand) == found:  # the only car of the post: its name is the headline
                    line = re.sub(r"\s*\((?:UPDATE|PREVIEW)[^)]*\)|\s*\|\s*1[:/]\d\d|^(?:REVIEW|FIRST LOOK|PHOTO GALLERY|PREVIEW|UP CLOSE)\W+|\bNew(?: Colou?r)?\b", " ", title, flags=re.I)
                    name = text.name(re.sub(r"^\W*(?:Almost Real|AR)\b\W*(?:AR Box)?\W*", "", line, flags=re.I)) if brand == "Almost Real" else text.name(line)
                    numbers = None
                if len(name) < 6 or len(name) > 160 or re.search(r"product\s?#|see (?:above|image)|new releases?$|announcements?|catalogue", line, re.I) or re.match(r"MGTAC|MGTOM|T64[ACDFW]-", code):
                    continue
                plain = codes.key(code).lower()
                yield sighting(brand, line, p["link"], code, versions, [i for i in images if plain in codes.key(i.rsplit("/", 1)[-1]).lower()][:4], announced=p["date"][:10], eta=promised, scale=codes.ar_scale(code) if brand == "Almost Real" else None,
                               exclusive=text.exclusive(f"{line}"), limited=text.limited(line))


# ---------------------------------------------------------------- fan wikis

def _grid(table):
    """Rows of cells with row and column spans filled in, so columns stay aligned."""
    rows, carried = [], {}
    for tr in table.find_all("tr"):
        if tr.find_parent("table") is not table:
            continue
        cells, row = tr.find_all(["td", "th"], recursive=False), []
        while cells or any(c >= len(row) for c in carried):
            col = len(row)
            if col in carried:
                cell, left = carried[col]
                row.append(cell)
                if left == 1:
                    del carried[col]
                else:
                    carried[col] = (cell, left - 1)
            elif not cells:
                row.append(None)
            else:
                cell = cells.pop(0)
                down, across = (int(re.sub(r"\D", "", cell.get(a, "")) or 1) for a in ("rowspan", "colspan"))
                for _ in range(across):
                    if down > 1:
                        carried[len(row)] = (cell, down - 1)
                    row.append(cell)
        if row:
            rows.append(row)
    return rows


def _cell(row, i):
    return re.sub(r"\s+", " ", row[i].get_text(" ", strip=True)).strip() if 0 <= i < len(row) and row[i] is not None else ""


def _pictures(cell):
    out = []
    for img in cell.find_all("img") if cell is not None else []:
        src = img.get("data-src") or img.get("src") or ""
        if "static.wikia" in src or "vignette" in src:
            out.append(re.sub(r"(/revision/latest).*$", r"\1", src))
    return list(dict.fromkeys(out))


def _columns(headers):
    col = {}
    for i, h in enumerate(h.lower().strip() for h in headers):
        for name, test in (("code", h in ("code", "sku", "item", "model #", "model#", "#", "item no.", "product code")), ("name", h in ("name", "model", "model name")),
                           ("about", h in ("description", "livery", "color", "colour", "variation")), ("make", h in ("make", "brand", "marque")), ("line", h in ("series", "line")),
                           ("photo", h in ("photo", "image", "picture", "regular")), ("chase", h == "chase"), ("maker", h == "manufacturer"), ("side", h == "lhd/rhd"), ("count", h == "quantity"),
                           ("note", h in ("notes", "note", "event", "event venue", "status")), ("eta", "expected" in h or "anticipated" in h), ("date", h in ("release", "year", "date", "release date"))):
            if test and name not in col:
                col[name] = i
    return col


def fandom(source):
    host, brand = source["host"], source["brand"]
    pages, more = [], ""
    while True:
        data = net.get_json(f"https://{host}/api.php?action=query&list=allpages&apnamespace=0&apfilterredir=nonredirects&aplimit=500&format=json" + (f"&apcontinue={urllib.parse.quote(more)}" if more else ""), max_age_days=9)
        if not data:
            break
        pages += [p["title"] for p in data["query"]["allpages"]]
        more = data.get("continue", {}).get("apcontinue", "")
        if not more:
            break
    skip = re.compile(source["skip"], re.I)
    for page in pages:
        if skip.search(page):
            continue
        data = net.get_json(f"https://{host}/api.php?action=parse&page={urllib.parse.quote(page)}&format=json&prop=text", max_age_days=30)
        if not data or "parse" not in data:
            continue
        soup = BeautifulSoup(data["parse"]["text"]["*"], "lxml")
        url = f"https://{host}/wiki/{urllib.parse.quote(page.replace(' ', '_'))}"
        year = re.search(r"(?:^|\s)(20[12]\d)(?:\s+models)?$", page, re.I)
        year = int(year[1]) if year and re.fullmatch(r"20[12]\d(?: models)?", page, re.I) else None
        shelf = source.get("shelves", {}).get(page)  # a page that lists one kind of exclusive
        intro = re.sub(r"\s+", " ", " ".join(p.get_text(" ") for p in soup.find_all("p")[:3]))[:300]
        for table in soup.find_all("table"):
            rows = _grid(table)
            if len(rows) < 2:
                continue
            # A page about one model stacks its facts: a "Description" banner, the text, then Date, SKU, Series ...
            if _cell(rows[0], 0).lower() == "description" and any(_cell(r, 0).lower() == "sku" for r in rows):
                facts = {_cell(r, 0).lower(): r[1] for r in rows if len(r) > 1}
                headers, body = ["description", *[k for k in facts if k != "description"]], [[rows[1][0], *[v for k, v in facts.items() if k != "description"]]]
            else:
                headers, body = [_cell(rows[0], i) for i in range(len(rows[0]))], rows[1:]
            col = _columns(headers)
            if "code" not in col or not ("name" in col or "about" in col):
                continue
            at = lambda r, k: _cell(r, col[k]) if k in col else ""
            for row in body:
                raw, title, about = at(row, "code"), at(row, "name"), at(row, "about")
                found = codes.read(brand, raw.replace("?", ""))
                if not found and not (re.search(r"\d", raw) and len(raw) < 24 and source.get("odd_codes") and re.match(source["odd_codes"], raw)):
                    continue
                code, versions = found[0] if found else (raw.upper().split(" ")[0], [])
                if re.match(r"MGTAC|MGTOM|T64[ACDFW]-", code):
                    continue
                photo = row[col["photo"]] if "photo" in col and col["photo"] < len(row) else None
                caption = re.sub(r"\s+", " ", photo.get_text(" ", strip=True)) if photo is not None else ""
                said = " | ".join(re.sub(r"\b(?:related|same casting as)\s*:?\s*[A-Z]*\d*[\w-]+(?:\s*\([^)]*\))?", " ", x, flags=re.I) for x in (raw, caption, at(row, "note"), at(row, "line") if "exclusive" in at(row, "line").lower() else "", intro if len(body) == 1 else "") if x)
                if brand == "Tarmac Works" and "name" not in col:
                    car = re.sub(r"\s*\([^)]*\)", "", page).strip()
                    own = codes.key(car.split(" ")[0]) == codes.key(code) or bool(codes.read(brand, page)) or re.search(r"festival|salon|expo|garage 20|collection|exclusive|^20\d\d$|diecast", page, re.I)
                    title = about if own or not about or car.lower() in about.lower() else f"{car} {about}"
                elif about and len(about) <= 60 and about.lower() not in title.lower():
                    title = f"{title} - {about}" if title else about
                gone = bool(re.search(r"cancell?ed|discontinued and", " ".join([raw, about, at(row, "note"), at(row, "line"), page]), re.I) or re.match(r"\W*(?:probably )?cancell?ed(?! edition)", caption, re.I))
                why = next((w for w in (at(row, "note"), caption) if gone and re.search(r"cancel|discontinu|decision|licens|replaced", w, re.I) and len(w) > 12), "")
                if not title or gone and re.fullmatch(r"(?i)cancell?ed", title):
                    if not gone:
                        continue
                    title = page
                side = at(row, "side").upper()
                versions = [*versions, *[s for s in ("LHD", "RHD") if s in side and s not in versions]]
                if "chase" in col and (at(row, "chase") or _pictures(row[col["chase"]])) and "Chase" not in versions:
                    versions.append("Chase")
                if re.search(r"\bblister\b", said, re.I) and "Blister" not in versions:
                    versions.append("Blister")
                count = re.sub(r"\D", "", at(row, "count"))
                yield sighting(brand, title, url, code, versions, _pictures(photo) + (_pictures(soup) if photo is None and len(body) == 1 else []), date=None if gone else text.date(at(row, "date"), year),
                               eta=text.date(at(row, "eta")), make=at(row, "make"), line=re.sub(r"(?<=\b\w) (?=\w\b)", "", at(row, "line")), maker=at(row, "maker"),
                               limited=int(count) if count and 50 <= int(count) <= 50000 else text.limited(said), exclusive=shelf or text.exclusive(said, note=True) or text.exclusive(title), cancelled=gone, why=re.sub(r"^(?:File:\S+\s*)+", "", why)[:220], note=said[:240],
                               pre=bool(re.search(r"pre-?\s?order", at(row, "note"), re.I)) or page.lower() == "pre-order", old=(re.search(r"Old SKU:\s*(T[\w-]+)", intro) or ["", ""])[1] if len(body) == 1 else None)


def snapshot(source):
    """A list saved from a site that only opens in a normal browser. Its rows have no codes, so they only confirm releases known from elsewhere."""
    rows = json.load(open(source["file"], encoding="utf-8"))["rows"]
    for row in rows:
        if text.SKIP.search(row["name"]) or re.search(r"container base|canopy|garage tool|figures? |wheel|set of 2|roof accessor|box set|trading cards? combo", row["name"], re.I):
            continue
        yield sighting(row["brand"], row["name"], source["home"], row.get("code", ""), date=row.get("date"), pre=row.get("planned") or row.get("pre"), eta=row.get("eta"), now=row.get("now"), rough=bool(source.get("rough")), versions=["Chase"] if re.search(r"chase", row["name"], re.I) else [])


def batches(source):
    """MINI GT reaches the shops of mainland China first, a batch at a time. `china` is when a batch came out there."""
    if source.get("file"):
        for batch in json.load(open(source["file"], encoding="utf-8"))["batches"]:
            for code in batch["codes"]:
                yield sighting("MINI GT", "", source["home"], code, china=batch["at"])
        return
    index = net.get("https://myminigt.com/sitemap.xml", max_age_days=3) or ""
    for url in [html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", index) if re.search(r"post=new-release-\d\w\w-batch-of-", u)]:
        for data in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', net.get(url, max_age_days=7) or "", re.S):
            for node in json.loads(data).get("@graph", []):
                if node.get("@type") == "Article" and node.get("datePublished"):
                    for code, _ in codes.read("MINI GT", node.get("articleBody", "").replace("*", " ")):
                        yield sighting("MINI GT", "", url, code, china=node["datePublished"].split(".")[0].replace("Z", "") + "+00:00")


READERS = {f.__name__: f for f in (batches, snapshot, shopify, archived_shop, woocommerce, cards, karzanddolls, onesixtyfour, prestashop, bigcommerce, bachmann, modelcar, hlj, myminigt, official_minigt, diecastsociety, fandom)}
