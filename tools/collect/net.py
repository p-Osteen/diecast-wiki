"""Polite downloads: robots.txt is respected, one request at a time per site, and every page is kept on disk."""
import hashlib
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.robotparser

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, "cache", "web")
AGENT = "Mozilla/5.0 (compatible; diecast-catalogue/1.0)"
DELAY = 0.6  # seconds between two requests to one site
SLOW = {"www.hlj.com": 4.0, "web.archive.org": 1.5}  # sites that ask for a slower pace

_session = requests.Session()
_session.headers.update({"User-Agent": AGENT, "Accept": "*/*", "Accept-Language": "en;q=0.9, *;q=0.5"})
_session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=40))
_locks, _last, _robots, _failed = {}, {}, {}, {}
_guard = threading.Lock()


def _lock(host):
    with _guard:
        return _locks.setdefault(host, threading.RLock())


def allowed(url):
    host = urllib.parse.urlsplit(url).netloc
    with _lock(host):
        if host not in _robots:
            rules = urllib.robotparser.RobotFileParser()
            try:
                r = _session.get(f"https://{host}/robots.txt", timeout=20)
                rules.parse(r.text.splitlines() if r.ok and "<html" not in r.text[:300].lower() else [])
            except requests.RequestException:
                rules.parse([])
            _robots[host] = rules
        return _robots[host].can_fetch(AGENT, url)


def path_for(url):
    host = re.sub(r"[^\w.-]", "_", urllib.parse.urlsplit(url).netloc)
    return os.path.join(CACHE, host, hashlib.md5(url.encode()).hexdigest() + ".txt")


def get(url, max_age_days=3.0, tries=3, encoding=None):
    """The page's text, or None when the site refuses, fails or forbids it."""
    path = path_for(url)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_days * 86400:
        with open(path, encoding="utf-8") as f:
            return f.read()
    host = urllib.parse.urlsplit(url).netloc
    if _failed.get(host, 0) >= 5 or not allowed(url):
        return None
    with _lock(host):
        for attempt in range(tries):
            time.sleep(max(0, _last.get(host, 0) + SLOW.get(host, DELAY) - time.time()))
            try:
                r = _session.get(url, timeout=40)
                _last[host] = time.time()
            except requests.RequestException:
                _last[host] = time.time()
                time.sleep(2 * (attempt + 1))
                continue
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(int(r.headers.get("retry-after") or 0) or 20 * (attempt + 1), 120))
                continue
            if r.status_code in (401, 403):  # the site does not want automated visits: stop asking
                _failed[host] = 99
                return None
            if not r.ok:
                return None
            if encoding:
                r.encoding = encoding
            _failed[host] = 0
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(r.text)
            return r.text
        _failed[host] = _failed.get(host, 0) + 1
    return None


def get_json(url, **kw):
    text = get(url, **kw)
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def on_disk(url, max_age_days=3.0):
    path = path_for(url)
    return os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_days * 86400
