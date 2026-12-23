#!/usr/bin/env python3
"""Area Code Finder: 3D globe of North American area codes.

Andrew's idea (Dec 22, 2026): spin/zoom a globe, see states and provinces
with their area codes, and paste a phone number to fly to where its area
code lives ("this scam dashboard number — where is it?").

Data is bundled (data/*.json, built by tools/build_data.py) so the service
has no runtime network dependency. NUC serves page + data; rendering is
phone-side WebGL via globe.gl, same stack as Weather Globe.
"""
import gzip
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", 8135
BASE = os.path.dirname(os.path.abspath(__file__))

ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
        '<rect width="128" height="128" rx="28" fill="#050b16"/>'
        '<circle cx="64" cy="64" r="42" fill="#0e7490"/>'
        '<path d="M22 64h84M64 22c14 14 14 70 0 84M64 22c-14 14-14 70 0 84" '
        'stroke="#a5f3fc" stroke-width="5" fill="none"/>'
        '<text x="64" y="74" font-family="Arial,sans-serif" font-size="30" '
        'font-weight="bold" fill="#ffffff" text-anchor="middle">516</text></svg>')

MANIFEST = {"name": "Area Code Finder", "short_name": "Area Codes",
            "start_url": "/", "display": "standalone",
            "background_color": "#050b16", "theme_color": "#050b16",
            "icons": [{"src": "/icon.svg", "sizes": "any",
                       "type": "image/svg+xml"}]}

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/data/area-codes.json": ("data/area-codes.json", "application/json"),
    "/data/boundaries.json": ("data/boundaries.json", "application/json"),
    "/data/countries.json": ("data/countries.json", "application/json"),
    "/data/code-boundaries.json": ("data/code-boundaries.json",
                                   "application/json"),
    "/data/world-land.json": ("data/world-land.json",
                              "application/json"),
}


def version():
    with open(os.path.join(BASE, "VERSION")) as f:
        return f.read().strip()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    _gz_cache = {}

    def send_data(self, code, ctype, data):
        if isinstance(data, str):
            data = data.encode()
        # v1.1.0: code-boundaries.json is ~0.8 MB of polygon coordinates;
        # gzip cuts the phone's download to roughly a third.
        gz = ("gzip" in self.headers.get("Accept-Encoding", "")
              and len(data) > 4096)
        if gz:
            key = hash(data)
            if key not in self._gz_cache:
                self._gz_cache.clear()
                self._gz_cache[key] = gzip.compress(data, 6)
            data = self._gz_cache[key]
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", len(data))
        self.send_header("Cache-Control", "no-cache")
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = self.path.split("?")[0]
        try:
            if p in STATIC:
                name, ctype = STATIC[p]
                with open(os.path.join(BASE, name), "rb") as f:
                    self.send_data(200, ctype, f.read())
            elif p == "/healthz":
                self.send_data(200, "application/json", json.dumps(
                    {"ok": True, "service": "area-code-finder",
                     "version": version()}))
            elif p == "/icon.svg":
                self.send_data(200, "image/svg+xml", ICON)
            elif p == "/manifest.webmanifest":
                self.send_data(200, "application/manifest+json",
                               json.dumps(MANIFEST))
            else:
                self.send_data(404, "application/json",
                               json.dumps({"error": "not found"}))
        except Exception as e:  # never hang silently
            self.send_data(500, "application/json",
                           json.dumps({"error": str(e)}))


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
