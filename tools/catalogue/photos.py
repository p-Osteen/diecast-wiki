"""Checks the photos and keeps compressed WebP copies in the project, so the site needs no other server.

    img/releases/<id>/1.webp, 2.webp, 3.webp   up to three photos, 900 px
    img/releases/<id>/c1.webp                  the chase car, when a source shows it
    img/thumbs/<id>.webp                       the first photo again for the cards, 480 px

A photo is refused when it does not open, is tiny, repeats another photo of the same release, or is the same picture
on several different cars (a "coming soon" card, a logo). Then the next one is tried. data/photos.json remembers what was kept,
so nothing is fetched twice and a photo keeps its file name. To choose photos again for a release, delete its entry there.

    python tools/catalogue/photos.py            everything still missing
    python tools/catalogue/photos.py MGT00001   only these
"""
import collections
import concurrent.futures
import io
import json
import os
import random
import shutil
import sys
import threading
import time
import urllib.parse

import requests
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FULL, THUMBS, INDEX = os.path.join(ROOT, "img", "releases"), os.path.join(ROOT, "img", "thumbs"), os.path.join(ROOT, "data", "photos.json")
MOST, WIDE, QUALITY = 3, 900, 68
_session = requests.Session()
_session.headers["User-Agent"] = "Mozilla/5.0 (compatible; diecast-catalogue/1.0)"
_session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=40))
_locks, _guard, _refused = {}, threading.Lock(), {}
AT_ONCE = {"cdn.shopify.com": 8, "static.wikia.nocookie.net": 4, "cdn11.bigcommerce.com": 4, "minigt.tsm-models.com": 6, "files.myminigt.com": 4, "www.hlj.com": 1}


def small(url):
    """The address of a reduced copy, where the host makes one."""
    host = urllib.parse.urlsplit(url).netloc
    if host == "cdn.shopify.com":
        return url + ("&" if "?" in url else "?") + f"width={WIDE}"
    if host == "static.wikia.nocookie.net":
        return url + f"/scale-to-width-down/{WIDE}" if url.endswith("/revision/latest") else url
    return url


def fetch(url):
    host = urllib.parse.urlsplit(url).netloc
    if _refused.get(host, 0) > 25:
        return None
    with _guard:
        lock = _locks.setdefault(host, threading.Semaphore(AT_ONCE.get(host, 1)))
    with lock:
        for attempt in range(2):
            try:
                r = _session.get(small(url), timeout=40)
                if AT_ONCE.get(host, 1) < 3:
                    time.sleep(0.3)
                if r.ok:
                    _refused[host] = 0
                    return r.content
                if r.status_code in (429, 503):
                    time.sleep(8)
                    continue
                break
            except requests.RequestException:
                time.sleep(1.5)
    _refused[host] = _refused.get(host, 0) + 1
    return None


def fingerprint(image):
    """256 bits for the shapes and six digits for the colour of the middle. Nearly the same when a picture is resized or saved again."""
    grey = image.convert("L").resize((17, 16), Image.LANCZOS).tobytes()
    bits = sum((grey[y * 17 + x] > grey[y * 17 + x + 1]) << (y * 16 + x) for y in range(16) for x in range(16))
    w, h = image.size
    middle = image.convert("RGB").crop((w // 4, h // 4, w - w // 4, h - h // 4)).resize((1, 1), Image.BOX).getpixel((0, 0))
    return "%064x-%02x%02x%02x" % (bits, *middle)


def alike(a, b):
    """The same picture? Studio photos of different cars share their background, so shapes and colour must both fit."""
    if bin(int(a[:64], 16) ^ int(b[:64], 16)).count("1") > 12:
        return False
    return max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (65, 67, 69)) <= 10


def repeated(prints):
    """Groups of (release, photo) that show the same picture. Alike pictures share at least one of 16 slices of the fingerprint."""
    slices, groups = {}, []
    for key, mark in prints.items():
        for i in range(16):
            slices.setdefault((i, mark[i * 4:i * 4 + 4]), []).append(key)
    seen = set()
    for key, mark in prints.items():
        if key in seen:
            continue
        near = {k for i in range(16) for k in slices[(i, mark[i * 4:i * 4 + 4])] if alike(mark, prints[k])}
        seen |= near
        if len(near) > 1:
            groups.append(sorted(near))
    return groups


def check(url):
    data = fetch(url)
    if not data:
        return None, "no answer"
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        image.load()
    except Exception:
        return None, "not a picture"
    if min(image.size) < (90 if "www.modelcar.com" in url else 150) or image.width < (120 if "www.modelcar.com" in url else 240):
        return None, "too small"
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image)
    return image.convert("RGB"), ""


def store(image, path, wide, quality):
    """A plain WebP: no camera data, location or colour profile comes along."""
    copy = Image.new("RGB", image.size)
    copy.paste(image)
    copy.thumbnail((wide, wide), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    copy.save(path, "WEBP", quality=quality, method=5)


SMALL = ("modelcar",)  # 240 pixels wide, and a logo where it has none
LAST = ("hlj", "dcs", "bachmann", "karz", "momaco", "tooney", "weye")  # slow servers, or small and old pictures

MARKED = ("myminigt", "downskale")  # put their name across the picture


def candidates(r):
    """The best source's set first, then one photo of each other source, then the rest."""
    photos = [p for p in r["pictures"] if p["url"].startswith("https://")]
    order = sorted(dict.fromkeys(p["source"] for p in photos), key=lambda s: 3 if s in SMALL else 2 if s in LAST else s in MARKED)
    if len(order) > 1:
        order = [s for s in order if s not in SMALL]
    sets = [[p for p in photos if p["source"] == s] for s in order]
    return ([*sets[0][:MOST + 1], *[p for s in sets[1:] for p in s[:1]], *sets[0][MOST + 1:], *[p for s in sets[1:] for p in s[1:3]]] if sets else [])[:9]


def same_show(a, b):
    """'Tokyo Auto Salon' and 'Tokyo Auto Salon Hong Kong 2025'"""
    return bool(a and b) and (a.startswith(b) or b.startswith(a))


def twins(index, by_id):
    """Releases without a code that show the very same photo as another release of that brand and model: one car listed twice.
    Kept in data/same.json, which merge.py reads."""
    path = os.path.join(ROOT, "data", "same.json")
    known = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    found = {}
    for group in repeated({(rid, n): p["print"] for rid, v in index.items() if rid in by_id for n, p in enumerate(v["photos"])}):
        ids = [i for i in dict.fromkeys(rid for rid, _ in group)]
        for rid in ids:
            r = by_id[rid]
            if r["code"] or " set" in r["name"].lower() or rid in found or r.get("corrected") is not None:  # a car described by hand is a car of its own
                continue
            other = [by_id[i] for i in ids if i != rid and by_id[i]["brand"] == r["brand"] and (by_id[i]["code"] or i < rid) and i not in found
                     and (not r["model"] or not by_id[i]["model"] or by_id[i]["model"] == r["model"] or by_id[i]["make"] == r["make"] and same_show(by_id[i]["exclusive"], r["exclusive"]))]
            if len({o["id"] for o in other if o["code"]} or {o["id"] for o in other}) == 1:
                found[rid] = next((o["id"] for o in other if o["code"]), other[0]["id"])
    if found:
        print("listed twice:", len(found), dict(list(found.items())[:4]), flush=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(sorted({**known, **found}.items())), f, ensure_ascii=False, indent=0)
    return len(found)


def main(only=()):
    releases = json.load(open(os.path.join(ROOT, "cache", "catalogue.json"), encoding="utf-8"))
    index = json.load(open(INDEX, encoding="utf-8")) if os.path.exists(INDEX) else {}
    by_id = {r["id"]: r for r in releases}
    lock, done = threading.Lock(), [0, 0]
    # Photos picked by hand in data/corrections.json come first and are never taken for a placeholder
    path = os.path.join(ROOT, "data", "corrections.json")
    picked = {i: [{"url": u, "source": next((p["source"] for p in by_id[i]["pictures"] if p["url"] == u), "")} for u in fix["photos"]] for i, fix in (json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}).items() if fix.get("photos") and i in by_id}
    for i, photos in picked.items():
        if [p["url"] for p in index.get(i, {}).get("photos", [])[:len(photos)]] != [p["url"] for p in photos]:
            index[i] = {"photos": [], "bad": [u for u in index.get(i, {}).get("bad", []) if u not in {p["url"] for p in photos}]}
            shutil.rmtree(os.path.join(FULL, i), ignore_errors=True)

    def one(r):
        rid, home = r["id"], os.path.join(FULL, r["id"])
        have = index.get(rid) or {"photos": [], "chase": [], "bad": []}
        kept, bad = [dict(p) for p in have.get("photos", [])], set(have.get("bad", []))
        known, before = {p["url"] for p in kept}, len(kept)
        for p in [*picked.get(rid, []), *candidates(r)]:
            if len(kept) >= MOST:
                break
            if p["url"] in known or p["url"] in bad:
                continue
            image, why = check(p["url"])
            mark = image and fingerprint(image)
            if image is None or p not in picked.get(rid, []) and any(alike(mark, k["print"]) for k in kept):
                bad.add(p["url"])
                continue
            known.add(p["url"])
            store(image, os.path.join(home, f"{len(kept) + 1}.webp"), WIDE, QUALITY)
            if not kept:
                store(image, os.path.join(THUMBS, rid + ".webp"), 480, 74)
            kept.append({"url": p["url"], "source": p["source"], "print": mark})
        chase = have.get("chase", [])
        if not chase:
            for p in [p for p in r["chase"] if p["url"].startswith("https://") and p["url"] not in bad][:3]:
                image, why = check(p["url"])
                if image is None or any(alike(fingerprint(image), k["print"]) for k in kept):
                    bad.add(p["url"])
                    continue
                store(image, os.path.join(home, "c1.webp"), WIDE, QUALITY)
                if not kept:  # the only photo there is
                    store(image, os.path.join(THUMBS, rid + ".webp"), 480, 74)
                chase = [{"url": p["url"], "source": p["source"], "print": fingerprint(image)}]
                break
        with lock:
            index[rid] = {"photos": kept, **({"chase": chase} if chase else {}), **({"bad": sorted(bad)} if bad else {})}
            done[0] += 1
            done[1] += len(kept) - before
            if done[0] % 100 == 0:
                print(done, flush=True)
                save()

    def save():
        with open(INDEX, "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False, separators=(',', ':'))}" for k, v in sorted(index.items())) + "\n}\n")

    # A source that turns out to show another car (a corrected code, a listing matched better) takes its photos along
    urls = lambda r: {p["url"] for p in r["pictures"] + r["chase"]}
    shown_by = collections.defaultdict(set)
    for r in releases:
        for url in urls(r):
            shown_by[url].add(r["id"])
    moved = [i for i, r in by_id.items() if i in index and any(p["url"] in {c["url"] for c in r["chase"]} for p in index[i].get("photos", [])) or i in index and any(p["url"] not in urls(r) and shown_by[p["url"]] for p in index[i].get("photos", []) + index[i].get("chase", []))]
    print("photos that belong elsewhere:", len(moved), moved[:12], flush=True)
    for rid in moved:
        del index[rid]
        shutil.rmtree(os.path.join(FULL, rid), ignore_errors=True)
        if os.path.exists(os.path.join(THUMBS, rid + ".webp")):
            os.remove(os.path.join(THUMBS, rid + ".webp"))

    # Anything with fewer photos than it could have. Addresses that failed before are remembered under "bad" and skipped
    todo = [r for r in releases if (not only or r["id"] in only) and (len(index.get(r["id"], {}).get("photos", [])) < MOST or r["chase"] and not index[r["id"]].get("chase"))]
    random.Random(1).shuffle(todo)  # mixes the servers, so they are not asked one after the other
    print("releases to look at:", len(todo), flush=True)
    with concurrent.futures.ThreadPoolExecutor(40) as pool:
        list(pool.map(one, todo))
    # One picture on three or more different cars says nothing about any of them: a placeholder, or a poster of a whole series
    wrong = {}
    for group in repeated({(rid, n): p["print"] for rid, v in index.items() if rid in by_id for n, p in enumerate(v["photos"])}):
        ids = sorted({rid for rid, _ in group if index[rid]["photos"][_]["url"] not in {p["url"] for p in picked.get(rid, [])}})
        if sum(bool(by_id[i]["code"]) for i in ids) <= 1 and len({by_id[i]["make"] for i in ids}) == 1:
            continue  # one car that shops list without its code: twins() puts them together
        if len(ids) >= 3 and len({(by_id[i]["make"], by_id[i]["model"]) for i in ids}) >= 2:
            print("the same picture on", len(ids), "releases:", ids[:6], flush=True)
            for rid, n in group:
                if rid not in ids:
                    continue
                wrong.setdefault(rid, []).append(index[rid]["photos"][n])
    for rid, photos in wrong.items():
        urls = {p["url"] for p in photos}
        keep = [p for p in index[rid]["photos"] if p["url"] not in urls]
        shutil.rmtree(os.path.join(FULL, rid), ignore_errors=True)
        index[rid] = {"photos": [], "bad": sorted(set(index[rid].get("bad", [])) | urls)}
        one({**by_id[rid], "pictures": keep + by_id[rid]["pictures"]})
    if not only:
        for rid in set(index) - set(by_id):
            del index[rid]
            shutil.rmtree(os.path.join(FULL, rid), ignore_errors=True)
        for name in os.listdir(THUMBS):
            if name[:-5] not in by_id:
                os.remove(os.path.join(THUMBS, name))
    save()
    twins(index, by_id)
    none = [r["id"] for r in releases if not index.get(r["id"], {}).get("photos") and not index.get(r["id"], {}).get("chase")]
    print("photos added:", done[1], "| in all:", sum(len(v["photos"]) + len(v.get("chase", [])) for v in index.values()), "| releases without a photo:", len(none), none[:10], flush=True)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
