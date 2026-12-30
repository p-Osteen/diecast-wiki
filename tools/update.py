"""Updates the whole wiki: reads the sources, compares them, checks new photos and builds the pages.

    python tools/update.py              everything (the first time takes a while, later runs reuse the downloaded pages)
    python tools/update.py --offline    only compare and build again, for example after a change in data/corrections.json
    python tools/update.py --pack       everything, and renew the stored copy of the sources (tools/collect/seed.zip)

Stops without touching the pages when a brand would lose more than 3% of its releases: that means a source broke, not that cars disappeared.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path[:0] = [os.path.join(ROOT, "tools", d) for d in ("collect", "catalogue")]


def count(path):
    return len(json.load(open(path, encoding="utf-8"))["releases"]) if os.path.exists(path) else 0


def main(args):
    import categories
    import run
    if "--offline" in args:
        run.unpack()
    else:
        print("Sources with a problem:", run.main([]))
    subprocess.run([sys.executable, "tools/catalogue/merge.py"], check=True)
    now = {}
    for r in json.load(open("cache/catalogue.json", encoding="utf-8")):
        now[r["brand"]] = now.get(r["brand"], 0) + 1
    for brand, about in categories.BRANDS.items():
        before = count(f"data/{about['id']}.json")
        if now.get(brand, 0) < before * 0.97:
            sys.exit(f"Stopped: {brand} would go from {before} to {now.get(brand, 0)} releases. Nothing was changed on the site.")
    pairs = os.path.getmtime("data/same.json") if os.path.exists("data/same.json") else 0
    subprocess.run([sys.executable, "tools/catalogue/photos.py"], check=True)
    if os.path.exists("data/same.json") and os.path.getmtime("data/same.json") != pairs:  # new photos showed cars that are listed twice
        subprocess.run([sys.executable, "tools/catalogue/merge.py"], check=True)
        subprocess.run([sys.executable, "tools/catalogue/photos.py"], check=True)
    subprocess.run(["node", "tools/build.mjs"], check=True)
    if "--pack" in args:
        run.pack()


if __name__ == "__main__":
    main(sys.argv[1:])
