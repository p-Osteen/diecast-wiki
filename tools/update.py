"""Updates the whole wiki: reads the sources, compares them, checks new photos, builds the pages and says what is new.

    python tools/update.py              everything (the first time takes a while, later runs reuse the downloaded pages)
    python tools/update.py --ask        everything, then asks whether to put it on the website (check-for-new.bat does this)
    python tools/update.py --offline    only compare and build again, for example after a change in data/corrections.json
    python tools/update.py --fewer      accept that a brand loses more than 3%, after checking that the missing ones were duplicates
    python tools/update.py --pack       everything, and renew the stored copy of the sources (tools/collect/seed.zip)

Stops without touching the pages when a brand would lose more than 3% of its releases: that means a source broke, not that cars disappeared.
What changed is also written to cache/whats-new.txt.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path[:0] = [os.path.join(ROOT, "tools", d) for d in ("collect", "catalogue")]

MADE = ["data", "img", "r", "models", "js/counts.js", "tools/SOURCES.md", "sitemap.xml", "robots.txt", "404.html"]  # everything the tools make
STATUS = {"preorder": "pre-order", "released": "released", "announced": "announced", "cancelled": "cancelled"}


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def site():
    """{brand: {release id: release}} as the website has it now."""
    import categories
    return {brand: {r["id"]: r for r in load(f"data/{about['id']}.json").get("releases", [])} for brand, about in categories.BRANDS.items()}


def report(before, after, limit=60):
    """What a visitor would notice, as lines of text."""
    status = lambda r: STATUS.get(r.get("s") or "released", r.get("s"))
    lines = []
    for brand, now in after.items():
        old = before.get(brand, {})
        parts = [
            ("new", [f"{r['n']}  [{r.get('c') or 'no number'}]  {status(r)}{', ' + r['d'] if r.get('d') else ''}" for i, r in now.items() if i not in old]),
            ("changed status", [f"{r['n']}  [{r.get('c') or 'no number'}]  {status(old[i])} -> {status(r)}" for i, r in now.items() if i in old and status(old[i]) != status(r)]),
            ("got their first photo", [f"{r['n']}  [{r.get('c') or 'no number'}]" for i, r in now.items() if i in old and r.get("p") and not old[i].get("p")]),
            ("no longer listed on their own (merged or hidden)", [f"{r['n']}  [{r.get('c') or 'no number'}]" for i, r in old.items() if i not in now]),
        ]
        lines.append(f"{brand}: {len(now):,} releases" + ("" if any(p for _, p in parts) else ", nothing new"))
        for title, found in parts:
            if found:
                lines.append(f"  {len(found)} {title}")
                lines += [f"    {x}" for x in found[:limit]] + ([f"    ... and {len(found) - limit} more"] if len(found) > limit else [])
    return lines


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def catch_up():
    """The weekly job on GitHub changes the same files, so start from its result."""
    git("fetch", "-q")
    behind = int(git("rev-list", "--count", "HEAD..@{u}") or 0)
    if not behind:
        return
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit(f"The website is {behind} update(s) ahead of this folder, and this folder has changes that are not published. Sort that out first; nothing was changed.")
    git("pull", "-q", "--ff-only")
    print(f"Got {behind} update(s) made on GitHub since last time.")


def publish():
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"]).returncode:
        sys.exit("A check failed, so nothing was published. The new pages are only on this computer.")
    git("add", "-A", *MADE)
    if not git("diff", "--cached", "--name-only"):
        return print("Nothing to publish.")
    git("commit", "-q", "-m", "Update the catalogue")
    git("push", "-q")
    print("Published. The website shows it in a few minutes: https://p-osteen.github.io/diecast-wiki/")


def main(args):
    import run
    if "--ask" in args:
        catch_up()
    before, broken = site(), []
    if "--offline" in args:
        run.unpack()
    else:
        print("Reading the sources...", flush=True)
        broken = run.main([])
    for turn in range(4):  # new photos can show that a car is listed twice, and then the list has to be made again
        subprocess.run([sys.executable, "tools/catalogue/merge.py"], check=True)
        now = {}
        for r in load("cache/catalogue.json"):
            now[r["brand"]] = now.get(r["brand"], 0) + 1
        for brand, old in before.items():
            if now.get(brand, 0) < len(old) * 0.97 and "--fewer" not in args:
                sys.exit(f"Stopped: {brand} would go from {len(old)} to {now.get(brand, 0)} releases. Nothing was changed on the site.")
        pairs = load("data/same.json")
        subprocess.run([sys.executable, "tools/catalogue/photos.py"], check=True)
        if load("data/same.json") == pairs:
            break
    subprocess.run(["node", "tools/build.mjs"], check=True)
    if "--pack" in args:
        run.pack()
    lines = report(before, site())
    if broken:
        lines.append(f"Did not answer this time, so their last copy was used: {', '.join(broken)}")
    os.makedirs("cache", exist_ok=True)
    with open("cache/whats-new.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + "=" * 70 + "\nWHAT IS NEW\n" + "\n".join(lines) + "\n" + "=" * 70)
    if "--ask" in args:
        if input("\nPut this on the website now? Type y and press Enter (anything else keeps it on this computer): ").strip().lower() in ("y", "yes"):
            publish()
        else:
            print("Not published. Run this again when you want to publish, or open test-local.bat to look at it first.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
