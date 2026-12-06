#!/usr/bin/env python3
"""Build data/textbook_figures.json: figure/table/box number -> printed page and short title.

The index lets tools/build.py reject references to figures that do not exist in the
course textbook (Lehninger Principles of Biochemistry, 6th ed.). Only numbers, pages
and a truncated title are stored.

Usage:
    python3 tools/textbook_index.py "/path/to/6th Edition textbook.pdf"

Requires `pdftotext` (poppler). The printed page number is the PDF page index plus
PAGE_OFFSET, calibrated on Fig. 15-1 (printed p. 588).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache' / 'lehninger6.txt'
OUT = ROOT / 'data' / 'textbook_figures.json'
PAGE_OFFSET = -30
FIRST_CHAPTER, LAST_CHAPTER = 1, 28
PATTERN = re.compile(r'\b(FIGURE|TABLE|BOX)\s+(\d{1,2})[–-](\d{1,2})\s+(.*)')
KIND = {'FIGURE': 'Fig.', 'TABLE': 'Table', 'BOX': 'Box'}


def extract_text(pdf: Path) -> str:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['pdftotext', '-layout', str(pdf), str(CACHE)], check=True)
    return CACHE.read_text(encoding='utf-8', errors='replace')


def main() -> int:
    if len(sys.argv) > 1:
        text = extract_text(Path(sys.argv[1]))
    elif CACHE.exists():
        text = CACHE.read_text(encoding='utf-8', errors='replace')
    else:
        print(__doc__)
        return 2

    index = {}
    for page_idx, page in enumerate(text.split('\f')):
        printed = page_idx + PAGE_OFFSET
        if printed < 1:
            continue  # front matter and the detailed table of contents
        for line in page.split('\n'):
            for match in PATTERN.finditer(line):
                kind, chapter, number, rest = match.groups()
                if not FIRST_CHAPTER <= int(chapter) <= LAST_CHAPTER:
                    continue
                key = f'{KIND[kind]} {chapter}-{number}'
                if key in index:
                    continue  # the caption itself comes first on its page
                # In two-column layout the other column follows after a wide gap.
                title = re.split(r'\s{3,}', rest.strip())[0]
                title = re.sub(r'^MEDICINE:?\s*', '', title)
                index[key] = {'page': printed, 'title': title[:60]}

    def sort_key(item):
        kind, num = item[0].rsplit(' ', 1)
        chapter, n = num.split('-')
        return (int(chapter), kind, int(n))

    ordered = dict(sorted(index.items(), key=sort_key))
    payload = {
        'source': 'Lehninger Principles of Biochemistry, 6th edition (course textbook)',
        'chapters': [FIRST_CHAPTER, LAST_CHAPTER],
        'entries': ordered,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)}: {len(ordered)} entries')
    return 0


if __name__ == '__main__':
    sys.exit(main())
