#!/usr/bin/env python3
"""Look up the EC numbers of reaction annotations in the ExPASy ENZYME database.

For every annotated reaction with an "ec" field, print the enzyme name we wrote next
to the official ExPASy name, so a person can compare them line by line. Numbers that
ExPASy does not know, or that were deleted or transferred to a new number, are
flagged and make the script exit with status 1.

Usage:
    python3 tools/check_ec.py                 all modules
    python3 tools/check_ec.py oxphos glycogen only these modules

Needs internet access to https://enzyme.expasy.org. Answers are cached in
.cache/ec/ so a second run is fast and works offline.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache' / 'ec'
URL = 'https://enzyme.expasy.org/EC/{}.txt'


def expasy_entry(ec):
    """Return the ENZYME flat-file text for an EC number ('' if not found)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f'{ec}.txt'
    if cached.exists():
        return cached.read_text(encoding='utf-8')
    request = urllib.request.Request(URL.format(ec), headers={'User-Agent': 'biochem-network-ec-check'})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            text = response.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as err:
        if err.code != 404:
            raise
        text = ''
    if 'ID   ' not in text:
        text = ''
    cached.write_text(text, encoding='utf-8')
    return text


def official_name(text):
    lines = [line[5:].strip() for line in text.splitlines() if line.startswith('DE   ')]
    return ' '.join(lines).rstrip('.')


def main():
    wanted = set(sys.argv[1:])
    files = sorted((ROOT / 'data' / 'reactions').glob('*.json'))
    problems = 0
    for path in files:
        module = path.stem
        if wanted and module not in wanted:
            continue
        annotations = json.loads(path.read_text(encoding='utf-8'))
        rows = [(rid, a) for rid, a in annotations.items() if a.get('ec')]
        if not rows:
            continue
        print(f'== {module}')
        for rid, entry in rows:
            ec = entry['ec']
            if ec.endswith('-'):
                print(f'  {ec:<11} {rid:<14} {entry["enzyme"]["en"][:44]:<44} | (incomplete EC number, not looked up)')
                continue
            text = expasy_entry(ec)
            name = official_name(text)
            flag = ''
            if not text:
                flag, name = 'NOT FOUND', ''
            elif 'Transferred entry' in name or 'Deleted entry' in name:
                flag = 'OBSOLETE'
            if flag:
                problems += 1
            print(f'  {ec:<11} {rid:<14} {entry["enzyme"]["en"][:44]:<44} | {name}{"  <-- " + flag if flag else ""}')
    if problems:
        print(f'\n{problems} EC number(s) need attention')
        return 1
    print('\nAll EC numbers exist in ExPASy. Compare the two names on each line by eye.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
