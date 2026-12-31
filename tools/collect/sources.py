"""Every place the catalogue is built from. `rank` decides whose wording and photos win: lower is better."""

KINDS = {"official": 1, "catalogue": 2, "wiki": 3, "distributor": 4, "news": 5, "shop": 6}


def _shop(id, name, host, country, **more):
    return {"id": id, "name": name, "host": host, "home": f"https://{host}/", "kind": "shop", "country": country, "reader": "shopify", **more}


SOURCES = [
    # Makers
    {"id": "tsm", "name": "MINI GT (TSM-Model)", "home": "https://minigt.tsm-models.com/", "kind": "official", "country": "Hong Kong", "reader": "official_minigt"},
    {"id": "tarmac", "name": "Tarmac Works shop", "host": "www.tarmacworks.com", "home": "https://www.tarmacworks.com/", "kind": "official", "country": "Hong Kong", "reader": "shopify"},
    {"id": "tarmac-archive", "name": "Tarmac Works shop, earlier pages (Internet Archive)", "host": "tarmacworks.com", "home": "https://web.archive.org/web/2018/https://www.tarmacworks.com/", "kind": "official", "country": "Hong Kong", "reader": "archived_shop", "frozen": True, "owner": "tarmac"},
    {"id": "kaido", "name": "Kaido House shop", "host": "kaidohouse.com", "home": "https://kaidohouse.com/", "kind": "official", "country": "United States", "reader": "shopify"},
    # Catalogues
    {"id": "myminigt", "name": "My MiniGT", "home": "https://myminigt.com/", "kind": "catalogue", "country": "Community", "reader": "myminigt"},
    {"id": "hlj", "name": "HobbyLink Japan", "host": "www.hlj.com", "home": "https://www.hlj.com/", "kind": "catalogue", "country": "Japan", "reader": "hlj"},
    {"id": "hobbysearch", "name": "Hobby Search (1999.co.jp)", "home": "https://www.1999.co.jp/eng/", "kind": "catalogue", "country": "Japan", "reader": "snapshot", "file": "tools/collect/snapshots/hobbysearch.json"},
    {"id": "modelcar", "name": "modelcar.com price guide", "host": "www.modelcar.com", "home": "https://www.modelcar.com/", "kind": "catalogue", "country": "Netherlands", "reader": "modelcar",
     "paths": {"mini-gt": "MINI GT", "pop-race": "Pop Race", "tarmac-works": "Tarmac Works", "almost-real": "Almost Real"}},
    # Fan wikis
    {"id": "wiki-minigt", "name": "MINI GT Wiki (Fandom)", "host": "minigt.fandom.com", "home": "https://minigt.fandom.com/", "kind": "wiki", "country": "Community", "reader": "fandom", "brand": "MINI GT",
     "skip": r"^(accessories|toolings|circuit racing|.*(update|preview)$)", "odd_codes": r"\d\dOEM\d|OEM",
     "shelves": {"Bentley Shop Exclusives": "Bentley Shop", "LB Works Exclusives": "LB Works store", 'Toys"R"Us Japan Exclusives': 'Toys"R"Us Japan',
                 "2021 Sinopec Hong Kong Exclusives": "Sinopec Hong Kong"}},
    {"id": "wiki-tarmac", "name": "Tarmac Works Wiki (Fandom)", "host": "tarmacworks.fandom.com", "home": "https://tarmacworks.fandom.com/", "kind": "wiki", "country": "Community", "reader": "fandom", "brand": "Tarmac Works",
     "skip": r"^(hobby18|hobby43|al13 wheels|bbs|.*wheels|set of 2 containers|hobby64\+?|global64|road64|collab64|parts64|trucks?64)$"},
    {"id": "wiki-poprace", "name": "POP RACE Wiki (Fandom)", "host": "pop-race.fandom.com", "home": "https://pop-race.fandom.com/", "kind": "wiki", "country": "Community", "reader": "fandom", "brand": "Pop Race",
     "skip": r"^(accessories|inno64|mini gt|para64|tarmac works|unique model)$"},
    # Distributors and news
    {"id": "bachmann", "name": "Bachmann Europe (UK distributor)", "host": "www.bachmann.co.uk", "home": "https://www.bachmann.co.uk/category/die-cast-and-readymade/minigt", "kind": "distributor", "country": "United Kingdom", "reader": "bachmann"},
    {"id": "dcs", "name": "DiecastSociety news", "home": "https://diecastsociety.com/", "kind": "news", "country": "Canada", "reader": "diecastsociety"},
    # When MINI GT's batches come out in mainland China, which comes first
    {"id": "myminigt-batches", "name": "My MiniGT release batches", "home": "https://myminigt.com/news", "kind": "news", "country": "Community", "reader": "batches", "owner": "myminigt"},
    {"id": "fanclub", "name": "MINI GT Fan Club (Facebook group)", "home": "https://www.facebook.com/groups/274574177188174/", "kind": "news", "country": "Community", "reader": "batches", "file": "tools/collect/snapshots/china_batches.json"},
    # Shops
    _shop("mobilegarage", "Mobile Garage HK", "www.mobilegaragehk.com", "Hong Kong"),
    _shop("treasured", "Treasured Models", "treasuredmodels.com", "Canada"),
    _shop("downskale", "Downskale", "downskale.com", "United States"),
    _shop("jcar", "JCar Diecast", "www.jcardiecast.com", "United States"),
    _shop("houseofcars", "House of Cars Virginia", "houseofcarsvirginia.com", "United States"),
    _shop("lot57", "Lot 57 Supplies", "lot57suppliesdiecastshop.com", "United States"),
    _shop("littlelucas", "Little Lucas Toys", "littlelucastoys.com", "United States"),
    _shop("gthobby", "GT Hobby Store", "gthobbystore.us", "United States"),
    _shop("topcollectibles", "Top Collectibles", "topcollectibles.com", "United States"),
    _shop("diecastusa", "Diecast USA", "diecastusa.com", "United States"),
    _shop("hanzdriven", "Hanz Driven", "hanzdriven.com", "Canada"),
    _shop("mch", "Model Cars Houston", "modelcarshouston.com", "United States"),
    _shop("modelcars", "Diecast Model Cars Wholesale (modelcars.com)", "modelcars.com", "United States"),
    _shop("awesomediecast", "Awesome Diecast", "www.awesomediecast.com", "United States"),
    _shop("specialist", "1-64 Specialist", "www.1-64specialist.com", "Italy"),
    _shop("jrcollectibles", "JR Collectibles", "jrcollectibles.eu", "European Union", counts_pictures=True),
    _shop("minigteu", "minigt.eu shop", "www.minigt.eu", "Czech Republic"),
    _shop("stm", "STM Diecast", "stmdiecast.com", "United States"),
    _shop("minimodelshop", "Mini Model Shop", "minimodelshop.co.uk", "United Kingdom"),
    _shop("metro", "Metro Hobbies", "www.metrohobbies.com.au", "Australia"),
    _shop("anthonys", "Anthony's Diecasts", "anthonysdiecasts.com.au", "Australia"),
    _shop("tokyostation", "Tokyo Station", "tokyo-station.ca", "Canada"),
    _shop("carbromc", "Carbro MC", "www.carbromc.com", "Canada"),
    _shop("hiltaway", "Hiltaway Toy", "www.hiltawaytoyhk.com", "Hong Kong", pop_numbers=True),
    _shop("jtoys", "J-Toys Hobby", "www.j-toys-hobby.com", "United States", pop_numbers=True),
    _shop("agrmodels", "AGR Models", "agrmodels.uk", "United Kingdom"),
    _shop("jdmdiecast", "JDM Diecast Models", "www.jdmdiecastmodels.co.uk", "United Kingdom"),
    _shop("hobbytech", "Hobbytech Toys", "www.hobbytechtoys.com.au", "Australia", collections=["mini-gt", "tarmac"]),
    # `stock`: shops whose shelves are read afresh and tell stock from pre-orders. What they sell now is released
    _shop("silkroad", "Diecast Silk Road", "diecastsilkroad.com", "India", stock=True, waiting=["pre-orders", "coming-soon", "minigt-pre-order", "tarmac-works-pre-order"], arrived=["arrived"]),
    _shop("kollectibles", "Kollectibles", "kollectibles.in", "India", stock=True, waiting=["pre-order"]),
    _shop("krazy", "Krazy Caterpillar", "krazycaterpillar.com", "India", stock=True),
    _shop("toymarche", "Toy Marche", "www.toymarche.com", "India", stock=True),
    _shop("notatoy", "Not a Toy", "www.notatoy.in", "India", stock=True, number_last=True, waiting=["pre-orders", "mini-gt-pre-orders", "pop-race-pre-orders"]),
    _shop("303", "303 Diecast Shop", "www.303diecastshop.in", "India", stock=True, waiting=["pre-orders", "minigt-blister-version-pre-orders", "pop-race-pre-orders", "tarmac-pre-orders", "kaido-house-pre-orders", "minigt-pre-orders"]),
    _shop("supertoys", "The Super Toys", "thesupertoys.in", "India", stock=True, waiting=["pre-order-mini-gt", "pre-order-tarmac-works"]),
    _shop("toycra", "Toycra", "toycra.com", "India", stock=True),
    _shop("giftgalaxy", "Gift Galaxy", "www.giftgalaxy.in", "India", stock=True),
    {"id": "1isto64", "name": "1isto64", "host": "1isto64.com", "home": "https://1isto64.com/", "kind": "shop", "country": "India", "reader": "onesixtyfour", "stock": True,
     "paths": {"mini-gt": "MINI GT", "tarmac-works": "Tarmac Works", "pop-race": "Pop Race", "kaido-house": "Kaido House", "bbr-models": "Mini GT BBR"}},
    {"id": "minitoysworld", "name": "Mini Toys World", "host": "minitoysworld.com", "home": "https://minitoysworld.com/", "kind": "shop", "country": "India", "reader": "woocommerce", "stock": True, "queries": ["mini gt", "kaido house", "tarmac", "pop race"]},
    {"id": "automania", "name": "Automania", "host": "automania.co.in", "home": "https://automania.co.in/", "kind": "shop", "country": "India", "reader": "woocommerce", "stock": True, "queries": ["mini gt", "kaido house", "tarmac", "pop race"]},
    {"id": "miniaturetoyshop", "name": "Miniature Toy Shop", "home": "https://miniaturetoyshop.com/", "kind": "shop", "country": "India", "reader": "snapshot", "file": "tools/collect/snapshots/miniaturetoyshop.json", "rough": True},
    {"id": "karz", "name": "Karz and Dolls", "host": "www.karzanddolls.com", "home": "https://www.karzanddolls.com/", "kind": "shop", "country": "India", "reader": "karzanddolls", "stock": True,
     "images": "https://www.karzanddolls.com/karzOffice/public/assets/productimages/",
     "paths": ["mini-gt/mini-gt", "mini-gt/mini-gt-blister-pack", "mini-gt/kaido-house", "pre-orders/pre-order-mini-gt", "pop-race/pop-race", "pre-orders/pre-orders-pop-race", "tarmac-works/tarmac-works"]},
    {"id": "tooney", "name": "Tooney Wheels", "host": "tooneywheels.in", "home": "https://tooneywheels.in/", "kind": "shop", "country": "India", "reader": "woocommerce", "stock": True, "dated_sku": True, "queries": ["mini gt", "kaido house", "tarmac", "pop race", "almost real", "ar box"]},
    _shop("torquetribe", "Torque Tribe", "torquetribe.in", "India"),
    {"id": "weye", "name": "Weye Model Cars", "host": "weyemodelcars.com", "home": "https://weyemodelcars.com/", "kind": "shop", "country": "Hong Kong", "reader": "woocommerce", "queries": ["almost real", "ar box", "mini gt", "tarmac works", "pop race"]},
    {"id": "dmw", "name": "Diecast Models Wholesale", "host": "www.diecastmodelswholesale.com", "home": "https://www.diecastmodelswholesale.com/", "kind": "shop", "country": "United States", "reader": "bigcommerce", "owner": "modelcars", "paths": {"almost-real": "Almost Real", "tarmac-works": "Tarmac Works", "pop-race": "Pop Race"}},
    {"id": "momaco", "name": "Momaco", "host": "www.momaco.fr", "home": "https://www.momaco.fr/en/", "kind": "shop", "country": "France", "reader": "prestashop", "paths": {"en/363-tarmac-works": "Tarmac Works", "en/356-mini-gt": "MINI GT"}},
    {"id": "livecar", "name": "LiveCarModel", "host": "livecarmodel.com", "home": "https://livecarmodel.com/", "kind": "shop", "country": "United States", "reader": "bigcommerce",
     "paths": {"mini-gt": "MINI GT", "tarmac-works": "Tarmac Works", "pop-race": "Pop Race", "brands/Almost-Real.html": "Almost Real"}},
    _shop("grandprix", "Grand Prix Models", "www.grandprixmodels.com", "United Kingdom"),
    _shop("yxcarmodel", "YX Car Model", "www.yxcarmodel.com", "China"),
]
# `owner`: two sites of one company count as one source
BY_ID = {s["id"]: s for s in SOURCES}
for s in SOURCES:
    s["rank"] = KINDS[s["kind"]]
