"""Structural formulas (SMILES) for the metabolites.

    python3 tools/structures.py fetch [uid ...]   fill in `smiles`/`chebi` from BiGG and ChEBI
    python3 tools/structures.py check             compare every SMILES with its `formula`

Selection rule used by `fetch`: among the ChEBI entries that BiGG links to a
metabolite, take the one whose formula equals the model's charged formula
exactly (same H count, so the drawn ionisation state matches the formula shown
next to it). ChEBI's conjugate acids/bases and tautomers of the linked entries
are searched too (up to 3 hops), because BiGG often links only the neutral acid.
Ties go to the zwitterion (amino acids at pH 7), then an entry with
stereochemistry, then a name match with BiGG, ChEBI stars and the lower ChEBI
number; every tie is printed so it can be reviewed. Where ChEBI's SMILES drops
the lactam N-H of a pyrimidine/purine/pterin ring, repair_lactam_nh() adds it
back and records `smiles_note`.
A metabolite that already has a `chebi` field keeps that choice (pinned);
`"smiles_source": "manual"` marks a hand-written SMILES that fetch leaves alone.
Metabolites without a usable structure (proteins, polymers, R groups) get
`structure_note` instead; `check` accepts those.

Downloads are cached under .cache/structures/ (not in Git).
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'metabolites.json'
CACHE = ROOT / '.cache' / 'structures'

BIGG = 'https://bigg.ucsd.edu/api/v2/universal/metabolites/{}'
CHEBI = 'https://www.ebi.ac.uk/chebi/backend/api/public/compound/{}/'

# ---------------------------------------------------------------- SMILES -> formula

# Lowest default valences of the organic subset; the smallest one that fits is used.
VALENCE = {'B': (3,), 'C': (4,), 'N': (3, 5), 'O': (2,), 'P': (3, 5), 'S': (2, 4, 6),
           'F': (1,), 'Cl': (1,), 'Br': (1,), 'I': (1,)}
ORGANIC = re.compile(r'Cl|Br|[BCNOPSFI]|[bcnops]|\*')
BRACKET = re.compile(r'\[(\d*)([A-Z][a-z]?|[a-z][a-z]?|\*)(@*)(H\d*)?([+-]\d*|[+-]+)?(:\d+)?\]')
BOND = {'-': 1.0, '=': 2.0, '#': 3.0, '$': 4.0, ':': 1.5, '/': 1.0, '\\': 1.0}


class SmilesError(ValueError):
    pass


def parse_smiles(smiles):
    """Atoms of a SMILES string: element, aromatic, hcount (None = implicit), charge,
    bonds (valence used), nbrs [(index, order)], span (position in the string),
    chiral ('@', '@@' or ''), prev (the atom it was written after, or None) and
    order (neighbour indices in SMILES order, ring closures at the digit's place),
    which is what '@'/'@@' refer to, and dirs {neighbour: +1 above / -1 below},
    from '/' and '\\' bonds (not on ring closures), for double-bond geometry.

    Covers what ChEBI writes for metabolites: organic-subset and bracket atoms,
    branches, ring closures (also %nn), dot-separated parts and aromatic atoms.
    """
    atoms = []
    stack = []
    rings = {}
    prev = None
    bond = None
    i = 0
    s = smiles.strip()
    while i < len(s):
        ch = s[i]
        if ch == '(':
            stack.append(prev)
            i += 1
            continue
        if ch == ')':
            if not stack:
                raise SmilesError(f'unbalanced ")" at {i}')
            prev = stack.pop()
            i += 1
            continue
        if ch == '.':
            prev = None
            i += 1
            continue
        if ch in BOND:
            bond = ch
            i += 1
            continue
        if ch.isdigit() or ch == '%':
            if ch == '%':
                label, i = s[i + 1:i + 3], i + 3
            else:
                label, i = ch, i + 1
            if prev is None:
                raise SmilesError(f'ring bond without an atom near {i}')
            if label in rings:
                other, other_bond, slot = rings.pop(label)
                order = _order(bond or other_bond, atoms[prev], atoms[other])
                _link(atoms, prev, other, order)
                atoms[other]['order'][slot] = prev
                atoms[prev]['order'].append(other)
            else:
                atoms[prev]['order'].append(None)          # filled in when the ring closes
                rings[label] = (prev, bond, len(atoms[prev]['order']) - 1)
            bond = None
            continue
        m = BRACKET.match(s, i)
        if ch == '[':
            if not m:
                raise SmilesError(f'cannot read bracket atom at {i}: {s[i:i + 12]}')
            _, element, chiral, hpart, charge, _ = m.groups()
            aromatic = element.islower()
            atom = {'element': element.capitalize() if element != '*' else '*', 'aromatic': aromatic,
                    'hcount': int(hpart[1:] or 1) if hpart else 0, 'charge': _charge(charge), 'bonds': 0.0,
                    'nbrs': [], 'span': (i, m.end()), 'chiral': chiral or '', 'prev': prev, 'order': [], 'dirs': {}}
            i = m.end()
        else:
            m = ORGANIC.match(s, i)
            if not m:
                raise SmilesError(f'unexpected character {ch!r} at {i}')
            element = m.group(0)
            aromatic = element.islower()
            atom = {'element': element.capitalize(), 'aromatic': aromatic,
                    'hcount': None, 'charge': 0, 'bonds': 0.0, 'nbrs': [], 'span': (i, m.end()),
                    'chiral': '', 'prev': prev, 'order': [], 'dirs': {}}
            i = m.end()
        atoms.append(atom)
        index = len(atoms) - 1
        if prev is not None:
            _link(atoms, prev, index, _order(bond, atoms[prev], atom))
            atoms[prev]['order'].append(index)
            atom['order'].append(prev)
            if bond in ('/', '\\'):                       # "a/b": b is above a, a below b
                up = 1 if bond == '/' else -1
                atoms[prev]['dirs'][index], atom['dirs'][prev] = up, -up
        prev = index
        bond = None
    if rings:
        raise SmilesError(f'unclosed ring bond(s) {sorted(rings)}')
    if stack:
        raise SmilesError('unbalanced "("')
    return atoms


def smiles_formula(smiles):
    """Element counts (including implicit H) and net charge of a SMILES string.
    Aromatic bonds count 1.5 towards the valence when implicit H is worked out."""
    atoms = parse_smiles(smiles)
    counts = {}
    charge = 0
    for atom in atoms:
        element = atom['element']
        counts[element] = counts.get(element, 0) + 1
        charge += atom['charge']
        h = own_h(atom)
        if h:
            counts['H'] = counts.get('H', 0) + h
    return counts, charge


def own_h(atom):
    """H written on the atom itself: the bracket count, or the implicit H of the organic subset
    (explicit [H] atoms are separate atoms and not included)."""
    if atom['hcount'] is not None:
        return atom['hcount']
    used = atom['bonds']
    if atom['aromatic']:
        used = int(used + 0.5)          # two aromatic bonds -> 3, three -> 4 (rounded)
    else:
        used = int(round(used))
    valences = VALENCE.get(atom['element'], (0,))
    if atom['aromatic']:
        valences = valences[:1]         # aromatic n/p/s: no hypervalent form (adenine N9 has no H)
    fits = [v for v in valences if v >= used]
    return (fits[0] - used) if fits else 0


def _link(atoms, a, b, order):
    atoms[a]['bonds'] += order
    atoms[b]['bonds'] += order
    atoms[a]['nbrs'].append((b, order))
    atoms[b]['nbrs'].append((a, order))


def repair_lactam_nh(smiles, formula):
    """ChEBI's SMILES for uracil, guanine, hypoxanthine, xanthine, orotate and pterin
    rings drop the ring N-H next to C=O (e.g. UMP "c(=O)n1" for "c(=O)[nH]1"), so they
    are one H short per such N. Write [nH] on every aromatic ring N that has no
    substituent and sits next to a ring carbon bearing =O. Returns the repaired SMILES
    only when it then matches the formula exactly, else None."""
    atoms = parse_smiles(smiles)

    def carbonyl_c(i):
        a = atoms[i]
        return a['element'] == 'C' and a['aromatic'] and any(
            atoms[j]['element'] == 'O' and order == 2.0 for j, order in a['nbrs'])

    spots = [a['span'] for a in atoms
             if a['element'] == 'N' and a['aromatic'] and a['hcount'] is None
             and len(a['nbrs']) == 2 and all(atoms[j]['aromatic'] for j, _ in a['nbrs'])
             and any(carbonyl_c(j) for j, _ in a['nbrs'])]
    if not spots:
        return None
    out = smiles
    for start, end in sorted(spots, reverse=True):
        out = out[:start] + '[nH]' + out[end:]
    return out if compare(out, formula) is None else None


def _order(symbol, a, b):
    if symbol:
        return BOND[symbol]
    return 1.5 if a['aromatic'] and b['aromatic'] else 1.0


def _charge(text):
    if not text:
        return 0
    sign = 1 if text[0] == '+' else -1
    rest = text[1:]
    if rest.isdigit():
        return sign * int(rest)
    return sign * len(text)


# CoA as ChEBI writes it at the end (acyl first) or at the start (acyl last) of a thioester.
COA_TAIL = ('SCCNC(=O)CCNC(=O)[C@H](O)C(C)(C)COP(=O)([O-])OP(=O)([O-])OC[C@H]1O[C@@H](n2cnc3c(N)ncnc32)'
            '[C@H](O)[C@@H]1OP(=O)([O-])[O-]')
COA_HEAD = ('CC(C)(COP(=O)([O-])OP(=O)([O-])OC[C@H]1O[C@@H](n2cnc3c(N)ncnc32)[C@H](O)[C@@H]1OP(=O)([O-])[O-])'
            '[C@@H](O)C(=O)NCCC(=O)NCCS')


def coa_short(smiles):
    """Acyl-CoA drawn the textbook way, R-CO-S-CoA: the CoA part after the thioester S
    becomes '*', which the page labels "CoA". None for anything that is not an acyl-CoA.
    Only atoms after (or before) the acyl part are cut, so its stereo marks are unchanged."""
    if smiles.endswith(COA_TAIL) and len(smiles) > len(COA_TAIL):
        return smiles[:-len(COA_TAIL)] + 'S*'
    if smiles.startswith(COA_HEAD) and len(smiles) > len(COA_HEAD):
        return '*S' + smiles[len(COA_HEAD):]
    return None


def check_coa_short(short, formula, coa_formula):
    """None when short (acyl-S-*) + CoA-SH - S - H gives the full formula, else a reason."""
    counts, _ = smiles_formula(short)
    counts.pop('*', None)
    for element, n in parse_formula(coa_formula).items():
        counts[element] = counts.get(element, 0) + n
    counts['S'] -= 1
    counts['H'] -= 1
    counts = {e: n for e, n in counts.items() if n}
    return None if counts == parse_formula(formula) else f'short form gives {hill(counts)}, formula is {formula}'


def parse_formula(formula):
    counts = {}
    for element, number in re.findall(r'([A-Z][a-z]?)(\d*)', formula or ''):
        counts[element] = counts.get(element, 0) + (int(number) if number else 1)
    return counts


def hill(counts):
    keys = sorted(counts, key=lambda e: (e != 'C', e != 'H' if 'C' in counts else False, e))
    return ''.join(f'{e}{counts[e] if counts[e] != 1 else ""}' for e in keys if counts[e])


def compare(smiles, formula):
    """None when the SMILES matches the formula exactly, otherwise a short reason."""
    try:
        counts, _ = smiles_formula(smiles)
    except SmilesError as exc:
        return f'unreadable SMILES ({exc})'
    if counts.get('*'):
        return 'SMILES contains an R group (*)'
    want = parse_formula(formula)
    if counts == want:
        return None
    return f'SMILES gives {hill(counts)}, formula is {formula}'


# ---------------------------------------------------------------- fetching

def _get(url, cache_name):
    """JSON from url, cached; None when the server has no such entry (also cached)."""
    path = CACHE / cache_name
    if path.exists():
        body = json.loads(path.read_text())
        return None if isinstance(body, dict) and body.get('_http_error') else body
    req = urllib.request.Request(url, headers={'User-Agent': 'metabolic-network-course-project/1.0',
                                               'Accept': 'application/json'})
    body = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode('utf-8'))
            break
        except urllib.error.HTTPError as exc:
            if exc.code < 500:                        # no such entry: remember that
                body = {'_http_error': exc.code}
                break
            error = exc                               # ChEBI answers 500 now and then: retry, never cache
        except Exception as exc:                      # network hiccups: retry, then give up uncached
            error = exc
        if attempt == 4:
            print(f'  ! {url}: {error}')
            return None
        time.sleep(1.5 * (attempt + 1))
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body))
    return None if body.get('_http_error') else body


def prefetch(uids, workers=8):
    """Download the BiGG entries, then all linked ChEBI entries, in parallel (fills the cache)."""
    with ThreadPoolExecutor(workers) as pool:
        biggs = list(pool.map(lambda u: _get(BIGG.format(u), f'bigg_{u}.json'), uids))
        numbers = sorted({link['id'].split(':')[1] for b in biggs if b
                          for link in b.get('database_links', {}).get('CHEBI', [])})
        list(pool.map(lambda n: _get(CHEBI.format(n), f'chebi_{n}.json'), numbers))


LACTAM_NOTE = {
    'zh': 'ChEBI 的 SMILES 漏写了环上紧挨 C=O 的 N–H（如尿嘧啶 N3、鸟嘌呤 N1），已按内酰胺式补上，补后与分子式一致。',
    'en': "ChEBI's SMILES omits the ring N–H next to C=O (e.g. uracil N3, guanine N1); added back in the lactam form, "
          'which then matches the formula.',
}

FOLLOW = {'is conjugate acid of', 'is conjugate base of', 'is tautomer of'}


def _entry(number):
    entry = _get(CHEBI.format(number), f'chebi_{number}.json')
    return entry if entry and entry.get('chebi_accession') else None


def candidates(uid, pool):
    """BiGG's ChEBI links plus their conjugate acids/bases and tautomers (up to 3 hops)."""
    bigg = _get(BIGG.format(uid), f'bigg_{uid}.json')
    if not bigg:
        return None, []
    frontier = {link['id'].split(':')[1] for link in bigg.get('database_links', {}).get('CHEBI', [])}
    seen, entries = set(), {}
    for depth in range(4):
        frontier -= seen
        if not frontier:
            break
        seen |= frontier
        found = [e for e in pool.map(_entry, sorted(frontier)) if e]
        frontier = set()
        for entry in found:
            entries[entry['chebi_accession']] = entry
            if depth == 3:
                continue
            rel = entry.get('ontology_relations') or {}
            for r in rel.get('outgoing_relations', []):
                if r.get('relation_type') in FOLLOW:
                    frontier.add(str(r['final_id']))
            for r in rel.get('incoming_relations', []):
                if r.get('relation_type') in FOLLOW:
                    frontier.add(str(r['init_id']))
    out = []
    for acc, entry in entries.items():
        struct = entry.get('default_structure') or {}
        chem = entry.get('chemical_data') or {}
        if not struct.get('smiles') or struct.get('is_r_group') or re.search(r'\[\d', struct['smiles']):
            continue                                      # no structure, R group, or isotope-labelled
        out.append({'chebi': acc, 'name': entry.get('ascii_name') or entry.get('name', ''),
                    'stars': entry.get('stars', 0), 'formula': chem.get('formula', ''),
                    'charge': chem.get('charge'), 'smiles': struct['smiles']})
    return bigg.get('name', ''), out


def _plain(name):
    """Name without HTML, charge suffix or 'zwitterion', for comparing ChEBI and BiGG names."""
    name = re.sub(r'<[^>]+>', '', name or '').lower()
    name = re.sub(r'\((\d*[+\-\u2212])\)|\bzwitterion\b|\bion\b', '', name)
    return re.sub(r'[^a-z0-9]', '', name)


def rank(cands, bigg_name):
    """Order exact-formula candidates: zwitterion (pH 7 form of amino acids), stereo, name, stars, id."""
    stereo = any('@' in c['smiles'] for c in cands)
    return sorted(cands, key=lambda c: ('zwitterion' not in c['name'].lower(),
                                        stereo and '@' not in c['smiles'],
                                        _plain(c['name']) != _plain(bigg_name),
                                        -int(c['stars'] or 0),
                                        int(c['chebi'].split(':')[1])))


def fetch(uids):
    metabolites = json.loads(DATA.read_text())
    targets = uids or sorted(metabolites)
    targets = [u for u in targets if u in metabolites and not metabolites[u].get('structure_note')]
    prefetch(targets)
    changed = 0
    with ThreadPoolExecutor(8) as pool:
        for uid in targets:
            info = metabolites[uid]
            pinned = info.get('chebi')
            if pinned and info.get('smiles_source') == 'manual':
                continue                                  # hand-written SMILES, see smiles_note
            bigg_name, cands = candidates(uid, pool)
            if pinned:
                pick = [c for c in cands if c['chebi'] == pinned]
                if not pick:
                    entry = _entry(pinned.split(':')[1])
                    struct = (entry or {}).get('default_structure') or {}
                    if struct.get('smiles'):
                        pick = [{'chebi': pinned, 'smiles': struct['smiles'], 'name': entry.get('name', '')}]
                if not pick:
                    print(f'{uid}: pinned {pinned} has no structure')
                    continue
                chosen = pick[0]
            else:
                want = parse_formula(info.get('formula', ''))
                exact = rank([c for c in cands if parse_formula(c['formula']) == want], bigg_name)
                if not exact:
                    seen = ', '.join(sorted({f"{c['chebi']} {c['formula']}" for c in cands})) or 'no ChEBI links'
                    print(f"{uid}: no ChEBI entry with formula {info.get('formula')} ({seen})")
                    continue
                chosen = exact[0]
                if len(exact) > 1:
                    others = '; '.join(f"{c['chebi']} {c['name']}" for c in exact[1:])
                    print(f"{uid}: chose {chosen['chebi']} {chosen['name']} over {others}")
            smiles = chosen['smiles']
            note = None
            if compare(smiles, info.get('formula', '')):
                fixed = repair_lactam_nh(smiles, info.get('formula', ''))
                if fixed:
                    smiles, note = fixed, LACTAM_NOTE
                else:
                    print(f"{uid}: {chosen['chebi']} does not match the formula ({compare(smiles, info['formula'])})")
            if info.get('smiles') != smiles or info.get('chebi') != chosen['chebi'] or info.get('smiles_note') != note:
                info['chebi'] = chosen['chebi']
                info['smiles'] = smiles
                if note:
                    info['smiles_note'] = note
                else:
                    info.pop('smiles_note', None)
                changed += 1
    DATA.write_text(json.dumps(metabolites, ensure_ascii=False, indent=1) + '\n')
    print(f'{changed} metabolite(s) updated')


def check():
    metabolites = json.loads(DATA.read_text())
    bad = 0
    for uid, info in sorted(metabolites.items()):
        if 'smiles' in info:
            reason = compare(info['smiles'], info.get('formula', ''))
            if reason:
                bad += 1
                print(f'{uid}: {reason}')
        elif not info.get('structure_note'):
            bad += 1
            print(f'{uid}: no smiles and no structure_note')
    have = sum('smiles' in i for i in metabolites.values())
    print(f'{have}/{len(metabolites)} with structures, {bad} problem(s)')
    return bad


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'fetch':
        fetch(sys.argv[2:])
    elif len(sys.argv) == 2 and sys.argv[1] == 'check':
        sys.exit(1 if check() else 0)
    else:
        print(__doc__)
        sys.exit(2)
