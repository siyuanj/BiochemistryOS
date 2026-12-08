#!/usr/bin/env python3
"""Add a content-hash query (?v=...) to every local script and stylesheet an assembled site's pages load.

GitHub Pages serves each file with Cache-Control: max-age=600, and the browser and the CDN cache every
file on its own. Right after a deploy a visitor can get the new index.html together with the old app.js
or style.css, and the page breaks. With ?v=<hash of the file> on each reference, a page only ever asks
for the files it was published with: a stale index.html is stale as a whole, never mixed.

Run it on the assembled site directory (the Pages workflow's _site), never on web/: build.py --single
looks for the plain references in web/index.html.

    python3 tools/stamp_assets.py _site
"""
import hashlib
import re
import sys
from pathlib import Path

# href="..." or src="..." pointing at a relative .css or .js file without a query or fragment.
REF = re.compile(r'\b(href|src)="([^":?#]+\.(?:css|js))"')


def stamp(page, site):
    html = page.read_text(encoding='utf-8')
    missing = []
    stamped = []

    def repl(m):
        attr, rel = m.group(1), m.group(2)
        target = (page.parent / rel).resolve()
        if site not in target.parents or not target.is_file():
            missing.append(rel)
            return m.group(0)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()[:10]
        stamped.append(f'{rel}?v={digest}')
        return f'{attr}="{rel}?v={digest}"'

    out = REF.sub(repl, html)
    if missing:
        sys.exit(f'{page}: references files that are not in the site: {", ".join(missing)}')
    if out != html:
        page.write_text(out, encoding='utf-8')
    return stamped


def main():
    if len(sys.argv) != 2:
        sys.exit('usage: stamp_assets.py SITE_DIR')
    site = Path(sys.argv[1]).resolve()
    if not (site / 'index.html').is_file():
        sys.exit(f'{site} has no index.html; pass the assembled site directory')
    for page in sorted(site.rglob('*.html')):
        for ref in stamp(page, site):
            print(f'{page.relative_to(site)}: {ref}')
    # The main page must be stamped, or the fix silently did nothing.
    main_page = (site / 'index.html').read_text(encoding='utf-8')
    for name in ('style.css', 'app.js', 'data.js'):
        if not re.search(rf'"{re.escape(name)}\?v=[0-9a-f]{{10}}"', main_page):
            sys.exit(f'index.html: {name} was not stamped')


if __name__ == '__main__':
    main()
