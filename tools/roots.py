"""Word roots and affixes for metabolite and enzyme names (data/roots.json).

Each English name is split into morphemes by dynamic programming over the
dictionary forms: every matched piece costs 1, a linking vowel costs 1.6 and an
unmatched letter costs 5, so the cheapest split uses the fewest, longest pieces.
A word is shown split only when it is covered completely; ordinary English
words listed under "plain" and abbreviations (CoA, NADH, single letters) are
left alone and do not count towards coverage.

    python3 tools/roots.py                 # coverage and the words still missing
    python3 tools/roots.py "Phosphofructokinase-1"   # split one name
"""

import collections
import json
import re
import sys
from pathlib import Path

TYPES = ('prefix', 'root', 'suffix', 'link')
COST_PIECE = 1.0
COST_LINK = 1.6
COST_MISS = 5.0
WORD = re.compile(r'[A-Za-z]+')


class Dictionary:
    def __init__(self, roots):
        self.morphemes = {m['id']: m for m in roots.get('morphemes', []) if isinstance(m, dict) and 'id' in m}
        self.forms = {}
        for m in self.morphemes.values():
            for form in m.get('forms', []):
                self.forms.setdefault(form, m['id'])
        self.longest = max((len(f) for f in self.forms), default=0)
        self.plain = set(roots.get('plain', []))
        self.terms = {t['word']: t for t in roots.get('terms', []) if isinstance(t, dict) and 'word' in t}

    def eligible(self, word):
        """Words that should be split: not plain English, not an abbreviation."""
        if len(word) < 2 or word.lower() in self.plain:
            return False
        if re.search(r'[A-Z]', word[1:]):  # CoA, NADH, ATP
            return False
        return True

    def split_word(self, word):
        """Cheapest split of one word: list of (text, morpheme id or None), or None if not fully covered."""
        low = word.lower()
        n = len(low)
        best = [(float('inf'), None)] * (n + 1)
        best[0] = (0.0, None)
        for i in range(n):
            cost_i = best[i][0]
            if cost_i == float('inf'):
                continue
            if cost_i + COST_MISS < best[i + 1][0]:
                best[i + 1] = (cost_i + COST_MISS, (i, None))
            for length in range(1, min(self.longest, n - i) + 1):
                mid = self.forms.get(low[i:i + length])
                if mid is None:
                    continue
                cost = cost_i + (COST_LINK if self.morphemes[mid]['type'] == 'link' else COST_PIECE)
                if cost < best[i + length][0]:
                    best[i + length] = (cost, (i, mid))
        pieces = []
        j = n
        while j > 0:
            i, mid = best[j][1]
            pieces.append((word[i:j], mid))
            j = i
        pieces.reverse()
        if any(mid is None for _, mid in pieces):
            return None
        return pieces

    def split_name(self, name):
        """Split a full name; separators, plain words and uncovered words come back with id None.

        Returns (pieces, eligible_words, covered_words, missing_words).
        """
        pieces = []
        eligible = covered = 0
        missing = []
        pos = 0
        for match in WORD.finditer(name):
            if match.start() > pos:
                pieces.append([name[pos:match.start()], None])
            word = match.group()
            split = self.split_word(word) if self.eligible(word) else None
            if self.eligible(word):
                eligible += 1
                if split:
                    covered += 1
                else:
                    missing.append(word.lower())
            if split:
                pieces.extend([text, mid] for text, mid in split)
            else:
                pieces.append([word, None])
            pos = match.end()
        if pos < len(name):
            pieces.append([name[pos:], None])
        # Merge neighbouring plain runs so the web side renders fewer spans.
        merged = []
        for text, mid in pieces:
            if mid is None and merged and merged[-1][1] is None:
                merged[-1][0] += text
            else:
                merged.append([text, mid])
        return merged, eligible, covered, missing


def validate(roots, report, check_text, check_refs, figures):
    """Check the dictionary; return a Dictionary or None."""
    where = 'data/roots.json'
    if not isinstance(roots, dict) or not isinstance(roots.get('morphemes'), list):
        report.error(where, 'expected {"about", "plain", "morphemes", "terms"}')
        return None
    check_text(roots.get('about'), f'{where} about', report)
    plain = roots.get('plain', [])
    if not isinstance(plain, list) or not all(isinstance(w, str) and w == w.lower() for w in plain):
        report.error(f'{where} plain', 'must be a list of lowercase words')
    seen_ids = set()
    seen_forms = {}
    for index, m in enumerate(roots['morphemes']):
        at = f'{where} morphemes[{index}]'
        if not isinstance(m, dict) or not isinstance(m.get('id'), str):
            report.error(at, 'each morpheme needs an "id"')
            continue
        at = f'{where} morpheme "{m["id"]}"'
        if m['id'] in seen_ids:
            report.error(at, 'duplicate id')
        seen_ids.add(m['id'])
        if m.get('type') not in TYPES:
            report.error(at, f'"type" must be one of {", ".join(TYPES)}')
        forms = m.get('forms')
        if not isinstance(forms, list) or not forms:
            report.error(at, '"forms" must be a non-empty list')
            forms = []
        for form in forms:
            if not isinstance(form, str) or not re.fullmatch(r'[a-z]+', form):
                report.error(at, f'form {form!r} must be lowercase letters a-z')
            elif form in seen_forms:
                report.error(at, f'form "{form}" is already used by "{seen_forms[form]}"')
            else:
                seen_forms[form] = m['id']
        if m.get('type') != 'link':
            check_text(m.get('short'), f'{at} short', report)
        if 'note' in m:
            check_text(m['note'], f'{at} note', report)
        if 'ref' in m:
            check_refs(m['ref'], figures, at, report)
    for index, term in enumerate(roots.get('terms', [])):
        at = f'{where} terms[{index}]'
        if not isinstance(term, dict) or not isinstance(term.get('word'), str) or term['word'] != term['word'].lower():
            report.error(at, 'each term needs a lowercase "word"')
            continue
        check_text(term.get('note'), f'{at} note', report)
        if not term.get('ref'):
            report.error(at, 'terms explain enzyme names from the textbook; "ref" is required')
        else:
            check_refs(term['ref'], figures, at, report)
    return Dictionary(roots)


def collect_names(annotations, metabolites, used_reactions, used_metabolites):
    """English names shown in the app: (kind, id, name)."""
    names = []
    for rid in sorted(used_reactions):
        enzyme = (annotations.get(rid) or {}).get('enzyme') or {}
        if enzyme.get('en'):
            names.append(('rxn', rid, enzyme['en']))
    for uid in sorted(used_metabolites):
        info = metabolites.get(uid) or {}
        if info.get('en'):
            names.append(('met', uid, info['en']))
    return names


def compile_for_web(dic, roots, names):
    """Bundle for the web app plus coverage numbers and the words still missing."""
    seg = {}
    index = collections.defaultdict(lambda: {'rxn': [], 'met': []})
    used = collections.Counter()
    eligible = covered = 0
    missing = collections.Counter()
    for kind, item_id, name in names:
        pieces, e, c, miss = dic.split_name(name)
        eligible += e
        covered += c
        missing.update(miss)
        if any(mid for _, mid in pieces):
            seg[name] = pieces
        for mid in {mid for _, mid in pieces if mid and dic.morphemes[mid]['type'] != 'link'}:
            index[mid][kind].append(item_id)
            used[mid] += 1
    morphemes = {}
    for mid, m in dic.morphemes.items():
        if m['type'] == 'link':
            continue
        entry = {'t': m['type'], 'f': m['forms'][0], 's': m['short']}
        if m.get('note'):
            entry['n'] = m['note']
        if m.get('ref'):
            entry['r'] = m['ref']
        morphemes[mid] = entry
    bundle = {
        'about': roots.get('about'),
        'morphemes': morphemes,
        'terms': {w: {'n': t['note'], 'r': t.get('ref', [])} for w, t in dic.terms.items()},
        'seg': seg,
        'index': {mid: {k: v for k, v in hit.items() if v} for mid, hit in index.items()},
    }
    stats = {
        'roots_morphemes': len(morphemes),
        'roots_used': len(used),
        'roots_terms': len(dic.terms),
        'roots_words': eligible,
        'roots_covered': covered,
        'roots_with_ref': sum(1 for m in dic.morphemes.values() if m.get('ref')),
        'roots_notes': sum(1 for m in dic.morphemes.values() if m.get('note')),
    }
    unused = sorted(mid for mid, m in dic.morphemes.items() if m['type'] != 'link' and mid not in used)
    return bundle, stats, missing, unused


def main(argv):
    root = Path(__file__).resolve().parent.parent
    roots = json.loads((root / 'data' / 'roots.json').read_text(encoding='utf-8'))
    dic = Dictionary(roots)
    if argv:
        for name in argv:
            pieces, *_ = dic.split_name(name)
            print(name, '=>', ' · '.join(f'{t}[{m}]' if m else repr(t) for t, m in pieces))
        return 0
    metabolites = json.loads((root / 'data' / 'metabolites.json').read_text(encoding='utf-8'))
    annotations = {}
    for path in sorted((root / 'data' / 'reactions').glob('*.json')):
        annotations.update(json.loads(path.read_text(encoding='utf-8')))
    names = collect_names(annotations, metabolites, annotations.keys(), metabolites.keys())
    _, stats, missing, unused = compile_for_web(dic, roots, names)
    print(f'{stats["roots_covered"]}/{stats["roots_words"]} words split completely; '
          f'{stats["roots_used"]}/{stats["roots_morphemes"]} morphemes used')
    if missing:
        print('not covered:', ', '.join(f'{w}×{n}' if n > 1 else w for w, n in missing.most_common()))
    if unused:
        print('unused morphemes:', ', '.join(unused))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
