#!/usr/bin/env python3
"""Search the course textbook text and print matches with their printed page numbers.

Needs the text cache made by tools/textbook_index.py (.cache/lehninger6.txt, built
from your own copy of the PDF; the textbook itself is not in the repository).

The PDF is laid out in two columns, so a sentence is often interleaved with the
other column in the raw text. This script splits every line into column pieces,
reads the left column of a page before the right one, joins hyphenated line breaks
and collapses white space before searching. Matches are therefore found across
line breaks, but text around figures can still come out in odd order: always open
the printed page to confirm before writing a "ref".

Usage:
    python3 tools/textbook_grep.py "malonyl-CoA.{0,80}inhibit" [--pages 640-660] [--context 160]

The pattern is a case-insensitive Python regular expression; a space in the
pattern matches any run of white space.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache' / 'lehninger6.txt'
PAGE_OFFSET = -30          # printed page = page index in the text + PAGE_OFFSET
GAP = re.compile(r'\s{4,}')


def column_text(page):
    """Return the page text with the left column first, then the right column."""
    lines = page.split('\n')
    width = max((len(line) for line in lines), default=0)
    middle = width / 2
    left, right = [], []
    for line in lines:
        pos = 0
        for piece in GAP.split(line):
            start = line.find(piece, pos)
            pos = start + len(piece)
            piece = piece.strip()
            if not piece:
                continue
            (left if start < middle else right).append(piece)
    text = '\n'.join(left + right)
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)      # hyphenated line breaks
    text = text.replace('–', '-').replace('−', '-')
    return re.sub(r'\s+', ' ', text)


def load_pages():
    if not CACHE.exists():
        sys.exit(f'textbook_grep: {CACHE.relative_to(ROOT)} not found; run tools/textbook_index.py on your PDF first')
    raw = CACHE.read_text(encoding='utf-8', errors='replace').split('\f')
    return [(index + PAGE_OFFSET, page) for index, page in enumerate(raw) if index + PAGE_OFFSET >= 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('pattern')
    parser.add_argument('--pages', help='printed page range, e.g. 640-660')
    parser.add_argument('--context', type=int, default=160, help='characters shown on each side')
    parser.add_argument('--max', type=int, default=20, help='maximum number of matches')
    args = parser.parse_args()

    lo, hi = 1, 10 ** 6
    if args.pages:
        bounds = [int(x) for x in args.pages.split('-')]
        lo, hi = bounds[0], bounds[-1]
    pattern = re.compile(args.pattern.replace(' ', r'\s+'), re.IGNORECASE)

    shown = 0
    for printed, page in load_pages():
        if not lo <= printed <= hi:
            continue
        text = column_text(page)
        for match in pattern.finditer(text):
            a = max(0, match.start() - args.context)
            b = min(len(text), match.end() + args.context)
            print(f'p. {printed}: ...{text[a:b]}...\n')
            shown += 1
            if shown >= args.max:
                print(f'(stopped after {args.max} matches; use --max or --pages)')
                return 0
    if not shown:
        print('no match')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
