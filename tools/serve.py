#!/usr/bin/env python3
"""Serve web/ on http://127.0.0.1:8765 for local preview.

Usage:
    python3 tools/serve.py [PORT]

The directory is passed explicitly, so the script does not depend on the
current working directory.
"""
import functools
import http.server
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / 'web'


class Handler(http.server.SimpleHTTPRequestHandler):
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
