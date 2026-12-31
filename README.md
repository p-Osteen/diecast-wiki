# Diecast Wiki

An unofficial database of **MINI GT**, **Tarmac Works**, **Pop Race** and **Almost Real / AR Box** releases:
https://p-osteen.github.io/diecast-wiki/

Every release is compared across independent sources (makers, collectors' catalogues, fan wikis, distributors, news and shops).
Its page notes what is not confirmed yet and where release dates differ. The sources per brand are listed in [tools/SOURCES.md](tools/SOURCES.md).

## What is in it

| Brand | Sorted by | Kinds of release |
| --- | --- | --- |
| MINI GT | Regular releases, limited and special editions, exclusives, event, dinner, gift and charity cars, OEM models, Kaido House, James Bond 007, BBR × MINI GT, Qube Carz, sets, custom builds | Regular, limited, special, exclusive, event, dinner, gift (not for sale), charity, OEM and dealer, custom |
| Tarmac Works | HOBBY64, HOBBY64+, GLOBAL64, ROAD64, COLLAB64, TRUCKS64, HOBBY43, HOBBY18 | Regular, special, exclusive, event model, dinner car, members only |
| Pop Race | Regular releases, limited and special editions, exclusives, event and dinner cars, Enigma, Dark Chrome, TS Exclusives, convention series, WORKS | Regular, limited, special, exclusive, event, dinner |
| Almost Real | AR Box 1:64, Kaizo 1:64, Almost Real 1:43, Almost Real 1:18 | Regular, limited, exclusive, event |

Joint releases (Tarmac Works × MINI GT, BBR × Almost Real, Schuco, Minichamps …) appear under both brands and in the Collaboration filter.

## When is a car released?

- **On sale in a shop means released.** Fifteen Indian shops (marked `stock` in `tools/collect/sources.py`) are read afresh on every run. A car they sell that is not a pre-order is released.
- **The mainland China release is the release date for the whole world.** MINI GT comes out there first, a batch at a time, and reaches other countries 8 to 14 days later. My MiniGT's batch lists are read on every run. The exact moments since May 2026 come from the MINI GT Fan Club on Facebook, read by hand into `tools/collect/snapshots/china_batches.json`.
- **For everything else the release date is the first moment a shop anywhere had it in stock**, taken from the shop's own time stamp and shown in Indian time. It is confirmed by one of those shops, the maker's own shop, a catalogue or two other shops. With only one other shop the site says "In shops by".
- Announcements are not releases: My MiniGT and the news give the month a car was announced. Japan's exact days are right, but the last day of a month is only a plan.
- Miniature Toy Shop asks robots to stay away. Its shelves were read by hand and are stored in `tools/collect/snapshots/miniaturetoyshop.json`; the weekly update does not visit it.

## Updating

    pip install -r requirements.txt
    python tools/update.py

Needs Python 3.11+ and Node 20+. It reads the sources, compares them, checks and stores new photos as WebP, and builds the pages.
It stops by itself when a brand would suddenly lose releases. `.github/workflows/update-catalogue.yml` does the same every Monday.
**To look for new cars yourself**, double-click `check-for-new.bat`. It reads every source, lists what is new (also kept in `cache/whats-new.txt`) and asks before it publishes. Type anything but `y` to keep the result on your computer.

**To test on your computer**, double-click `test-local.bat`: it runs the checks and opens the site as it will look on GitHub Pages.

**To correct something by hand**, add it to `data/corrections.json` and run `python tools/update.py --offline`:

    { "MGT00719": { "name": "Better name", "why": "printed on the box" }, "PR640999": { "hide": true } }

The key is the last part of the page's address. Any field can be set: `name`, `make`, `model`, `range`, `type`, `status`, `date` (`2026-06`), `exclusive`, `limited`, `with`.
`photos` lists the picture addresses to show first, and `same_as` puts a car that is listed twice together with the other entry.
`why` is for you: it isn't shown on the site. Pages, `data/<brand>.json` and photos are made by the tools, so changes made directly in them are lost.

## How it is built

| Folder | What it does |
| --- | --- |
| `tools/collect/` | One reader per kind of source. `sources.py` lists them, `codes.py` turns every spelling of a product code into one, `text.py` reads dates, run sizes and exclusives. Sites that refuse automated visits or forbid them in `robots.txt` are not read |
| `tools/catalogue/` | `merge.py` compares the sources, `categories.py` holds each brand's own categories, `cars.py` finds make and model, `photos.py` checks the photos and stores WebP copies |
| `tools/build.mjs` | Makes `data/`, `r/` (releases), `models/`, `tools/SOURCES.md`, the sitemap and the 404 page |
| `index.html`, `js/`, `css/`, `sw.js` | The website. No build step, no tracking, no login. A visitor's collection stays in their browser |
| `tests/` | `python -m pytest` |

Photos belong to the makers, shops and collectors who took them. `data/photos.json` keeps where each one came from.
