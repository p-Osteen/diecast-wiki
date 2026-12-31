"""Reads every source and stores what each one says in cache/sightings/<source>.json.

    python tools/collect/run.py            all sources
    python tools/collect/run.py hlj dcs    only these

On a computer without a cache folder it starts from seed.zip, so a source that does not answer never empties the catalogue.
"""
import collections
import concurrent.futures
import json
import os
import sys
import time
import zipfile

import adapters
import net
from sources import BY_ID, SOURCES

OUT = os.path.join(net.ROOT, "cache", "sightings")


def collect(source):
    started, rows, problem = time.time(), [], ""
    try:
        for row in adapters.READERS[source["reader"]](source):
            row["source"] = source["id"]
            rows.append(row)
    except Exception as error:  # one broken source must not stop the others
        problem = f"{type(error).__name__}: {error}"
    path = os.path.join(OUT, source["id"] + ".json")
    before = len(json.load(open(path, encoding="utf-8"))) if os.path.exists(path) else 0
    kept = bool(before) and len(rows) < before * 0.6
    if rows and not kept:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=0)
    return source, rows, problem or ("kept the previous copy, this one is much smaller" if kept else ""), time.time() - started


def unpack():
    """Puts the stored copy in place for every source that has none here."""
    seed = os.path.join(net.ROOT, "tools", "collect", "seed.zip")
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(seed):
        with zipfile.ZipFile(seed) as z:
            for name in z.namelist():
                source = os.path.basename(name)
                if source.endswith(".json") and source[:-5] in BY_ID and not os.path.exists(os.path.join(OUT, source)):
                    with open(os.path.join(OUT, source), "wb") as f:
                        f.write(z.read(name))


def main(names):
    unpack()
    os.chdir(net.ROOT)
    todo = [BY_ID[n] for n in names] or [s for s in SOURCES if not s.get("frozen")]  # old pages do not change: read them only when asked by name
    failed = []
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        for job in concurrent.futures.as_completed([pool.submit(collect, s) for s in todo]):
            source, rows, problem, took = job.result()
            count = collections.Counter(r["brand"] for r in rows)
            coded = sum(bool(r["code"]) for r in rows)
            print(f"{source['id']:16} {len(rows):5} sightings, {coded:5} with a code | " + ", ".join(f"{b} {n}" for b, n in sorted(count.items())) + f" | {took:.0f}s {problem}", flush=True)
            if problem or not rows:
                failed.append(source["name"])
    return failed


def pack():
    """Renews seed.zip from the sightings on this computer."""
    with zipfile.ZipFile(os.path.join(net.ROOT, "tools", "collect", "seed.zip"), "w", zipfile.ZIP_LZMA) as z:
        for source in SOURCES:
            path = os.path.join(OUT, source["id"] + ".json")
            if os.path.exists(path):
                z.write(path, source["id"] + ".json")


if __name__ == "__main__":
    print("problems:", ", ".join(main(sys.argv[1:])) or "none")
