"""Shows the website on this computer exactly as GitHub Pages does: under /diecast-wiki/, with its own 404 page.

    python tools/serve.py            opens http://localhost:8000/diecast-wiki/
    python tools/serve.py --check    runs the checks first and says what is wrong
    python tools/serve.py --port 8010 --quiet
"""
import argparse
import functools
import http.server
import os
import socket
import subprocess
import sys
import urllib.parse
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = "/diecast-wiki/"
PRIVATE = ("cache", ".git", ".github", "tools", "tests", ".pytest_cache")


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        inside = path[len(FOLDER):] if path.startswith(FOLDER) else "\0"
        if inside.split("/")[0] in PRIVATE:
            inside = "\0"
        return os.path.join(ROOT, "nothing-here") if "\0" in inside else super().translate_path("/" + inside)

    def do_GET(self):
        if urllib.parse.urlsplit(self.path).path in ("/", FOLDER.rstrip("/")):
            self.send_response(302)
            self.send_header("Location", FOLDER)
            self.end_headers()
            return
        super().do_GET()

    def send_error(self, code, message=None, explain=None):
        page = os.path.join(ROOT, "404.html")
        if code != 404 or not os.path.exists(page):
            return super().send_error(code, message, explain)
        body = open(page, "rb").read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")  # changes show after a refresh
        super().end_headers()

    def log_message(self, form, *args):
        if len(args) > 1 and str(args[1])[:1] in "45":  # only what went wrong
            super().log_message(form, *args)


def free(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def main():
    ask = argparse.ArgumentParser(description="Shows the website on this computer.")
    ask.add_argument("--check", action="store_true", help="run the tests first")
    ask.add_argument("--port", type=int, default=8000)
    ask.add_argument("--quiet", action="store_true", help="do not open the browser")
    args = ask.parse_args()
    if args.check:
        print("Checking the site, this takes a few seconds ...\n")
        try:
            import pytest  # noqa: F401
            good = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=ROOT).returncode == 0
            print("\nAll checks passed.\n" if good else "\nSome checks failed, see above. The site opens anyway.\n")
        except ImportError:
            print("The checks were skipped: install them with   pip install -r requirements.txt\n")
    port = next((p for p in range(args.port, args.port + 20) if free(p)), args.port)
    address = f"http://localhost:{port}{FOLDER}"
    print(f"Diecast Wiki is running at {address}\nClose this window, or press Ctrl+C, to stop it.")
    http.server.ThreadingHTTPServer.daemon_threads = True
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=ROOT)) as server:
        if not args.quiet:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
