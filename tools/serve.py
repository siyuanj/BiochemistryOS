#!/usr/bin/env python3
"""Serve web/ (and extras/ at /extras/) on http://127.0.0.1:8765 for local preview.

Usage:
    python3 tools/serve.py [PORT]

The directory is passed explicitly, so the script does not depend on the
current working directory.
"""
import functools
import http.server
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'
EXTRAS = ROOT / 'extras'


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Standalone pages live in extras/ at the repository root; the published site has
        # them at extras/ next to index.html, so serve them at the same address here.
        # (The base class already drops ".." and empty parts from the URL path.)
        local = Path(super().translate_path(path))
        try:
            rel = local.relative_to(WEB)
        except ValueError:
            return str(local)
        if rel.parts[:1] == ('extras',):
            return str(EXTRAS.joinpath(*rel.parts[1:]))
        return str(local)

    def end_headers(self):
        # Always serve the freshly built data.js and app.js.
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=str(WEB))
    with http.server.ThreadingHTTPServer(('127.0.0.1', port), handler) as server:
        print(f'serving {WEB} at http://127.0.0.1:{port}')
        server.serve_forever()


if __name__ == '__main__':
    main()
