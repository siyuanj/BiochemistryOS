"""Side views of membrane proteins, outlined from their PDB structures, for the cell view.

data/proteins.json lists the proteins the cell view draws in its membranes. Each entry names a PDB
entry, the reactions the protein carries out and one "anchor": a chain (picked by a piece of its
entity description) and, optionally, a stretch of it, whose side of the membrane is known:

    {"entity": "subunit alpha", "residues": [first, last], "side": "N", "why": "..."}

Residues are numbered as in the mmCIF file (label_seq_id). N is the matrix side of the inner
mitochondrial membrane and the cytosolic side of the plasma membrane; P is the intermembrane space
or the outside of the cell. "skip_cells" maps cell ids (data/cells.json) whose membranes keep
the plain badges to the reason. An entry may also turn the view about the membrane normal:
{"turn": degrees from the widest outline, "why": "..."}. This script fills in each entry's
"shape" and "source"; tools/build.py checks the file and puts it in the page.

    python3 tools/protein_shapes.py fetch      download the structures and RCSB's annotations into
                                               .cache/pdb/ (ID.cif.gz, ID.rcsb.json)
    python3 tools/protein_shapes.py            compute the outlines into data/proteins.json
    python3 tools/protein_shapes.py svg DIR    the same, and draw each outline to DIR/ID.svg

How an outline is made (all of it from the files above; nothing is drawn by hand):
1. The membrane normal is the common axis of the transmembrane segments that RCSB annotates
   (MEMBRANE_SEGMENT, from OPM, else PDBTM): each segment's direction from its C-alpha atoms,
   combined without regard to sign (largest eigenvector of sum(L d d^T), L its length). Segments
   tilted more than 40 degrees from that axis are dropped and the axis is computed again.
2. The membrane centre is the median height of the segments' midpoints; the hydrophobic band runs
   between the median heights of their ends on either side.
3. The anchor decides which way is N. Two checks are printed beside it: the positive-inside rule
   (more Lys/Arg within 15 A outside the band on the N side) and the side with more atoms.
4. The view looks along the in-plane direction of least spread, so the outline is the widest one
   (unless the entry turns it).
5. Heavy atoms (ATOM records of model 1) are projected, marked on a 1 A grid, grown by 8 A and
   shrunk by 5 A (atoms as 3 A disks, gaps under 10 A closed), and holes under 150 A^2 filled.
   The boundaries of every piece larger than 2% of the whole are traced (outer loop first, then
   its holes; draw them with fill-rule evenodd) and simplified (Douglas-Peucker, 1.5 A).

The outlines are in A, origin at the membrane centre, +y toward the N side, +x along the view.
"""

import gzip
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'proteins.json'
CACHE = ROOT / '.cache' / 'pdb'

GROW, SHRINK = 8, 5        # A: atoms become 3 A disks, gaps narrower than 10 A close
KEEP_HOLE = 150            # A^2: smaller holes are filled, larger ones stay open
MIN_PIECE = 0.02           # pieces smaller than this share of the area are dropped
SIMPLIFY = 1.5             # A, Douglas-Peucker tolerance
MAX_TILT = 40              # degrees: steeper segments do not count toward the normal
CHARGE_WINDOW = 15         # A outside the band, for the positive-inside check

TOKEN = re.compile(r'"[^"]*"(?=\s|$)|\'[^\']*\'(?=\s|$)|\S+')
GRAPHQL = 'https://data.rcsb.org/graphql'
QUERY = '''query($id: String!) { entry(entry_id: $id) {
  rcsb_id struct { title } exptl { method }
  rcsb_entry_info { resolution_combined }
  rcsb_primary_citation { title journal_abbrev year pdbx_database_id_DOI }
  polymer_entities {
    rcsb_polymer_entity { pdbx_description }
    rcsb_entity_source_organism { scientific_name }
    polymer_entity_instances {
      rcsb_polymer_entity_instance_container_identifiers { asym_id }
      rcsb_polymer_instance_feature { type provenance_source feature_positions { beg_seq_id end_seq_id } }
    }
  }
} }'''


# ---------------------------------------------------------------- reading the files

def read_cif(path, wanted):
    """The categories in `wanted` of an mmCIF file, each a list of {tag: value} rows."""
    out = {name: [] for name in wanted}
    with gzip.open(path, 'rt', encoding='utf-8') as fh:
        lines = fh.read().split('\n')
    tokens = []  # (text, quoted)
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(';'):
            # A text field runs to the next line that starts with ';'.
            body = [line[1:]]
            i += 1
            while i < len(lines) and not lines[i].startswith(';'):
                body.append(lines[i])
                i += 1
            tokens.append(('\n'.join(body).strip(), True))
        elif not line.startswith('#'):
            for tok in TOKEN.findall(line):
                if tok[0] in '"\'' and len(tok) > 1:
                    tokens.append((tok[1:-1], True))
                else:
                    tokens.append((tok, False))
        i += 1
    k = 0
    while k < len(tokens):
        text, quoted = tokens[k]
        if not quoted and text == 'loop_':
            k += 1
            tags = []
            while k < len(tokens) and not tokens[k][1] and tokens[k][0].startswith('_'):
                tags.append(tokens[k][0])
                k += 1
            values = []
            while k < len(tokens) and (tokens[k][1] or not (tokens[k][0].startswith('_') or tokens[k][0] == 'loop_'
                                                              or tokens[k][0].startswith('data_'))):
                values.append(tokens[k][0])
                k += 1
            category = tags[0].split('.')[0][1:] if tags else ''
            if category in out:
                names = [t.split('.', 1)[1] for t in tags]
                n = len(names)
                out[category] = [dict(zip(names, values[j:j + n])) for j in range(0, len(values) - n + 1, n)]
        elif not quoted and text.startswith('_') and '.' in text:
            category, name = text[1:].split('.', 1)
            value = tokens[k + 1][0] if k + 1 < len(tokens) else ''
            if category in out:
                if not out[category]:
                    out[category].append({})
                out[category][0][name] = value
            k += 2
        else:
            k += 1
    return out


def load_structure(pdb):
    cif = read_cif(CACHE / f'{pdb}.cif.gz', ('atom_site', 'entity', 'struct_asym'))
    model = None
    atoms = []
    for row in cif['atom_site']:
        if row['group_PDB'] != 'ATOM' or row['type_symbol'] in ('H', 'D'):
            continue
        if row.get('label_alt_id', '.') not in ('.', '?', 'A'):
            continue
        num = row.get('pdbx_PDB_model_num', '1')
        if model is None:
            model = num
        if num != model:
            continue
        seq = row['label_seq_id']
        atoms.append({
            'asym': row['label_asym_id'], 'seq': int(seq) if seq not in ('.', '?') else None,
            'name': row['label_atom_id'], 'res': row['label_comp_id'],
            'xyz': (float(row['Cartn_x']), float(row['Cartn_y']), float(row['Cartn_z'])),
        })
    entity_of = {r['id']: r['entity_id'] for r in cif['struct_asym']}
    describe = {r['id']: r.get('pdbx_description', '') for r in cif['entity']}
    return atoms, {asym: describe.get(ent, '') for asym, ent in entity_of.items()}


# ---------------------------------------------------------------- small vector helpers

def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def scale(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def median(xs):
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def top_eigenvector(m):
    """Largest eigenvector of a symmetric 3x3 matrix (power iteration)."""
    v = norm((1.0, 0.7, 0.3))
    for _ in range(200):
        w = norm(tuple(sum(m[r][c] * v[c] for c in range(3)) for r in range(3)))
        if dot(w, v) > 1 - 1e-12:
            return w
        v = w
    return v


def segment_axis(points):
    """Unit direction of a run of C-alpha atoms (first quarter to last quarter, means)."""
    q = max(1, len(points) // 4)
    head = scale(tuple(map(sum, zip(*points[:q]))), 1 / q)
    tail = scale(tuple(map(sum, zip(*points[-q:]))), 1 / q)
    return norm(sub(tail, head)), head, tail


# ---------------------------------------------------------------- orientation

def membrane_frame(atoms, segments):
    """Normal, centre height and band of the membrane from the annotated segments."""
    ca = {}
    for a in atoms:
        if a['name'] == 'CA' and a['seq'] is not None:
            ca[(a['asym'], a['seq'])] = a['xyz']
    runs = []
    for asym, beg, end in segments:
        pts = [ca[(asym, s)] for s in range(beg, end + 1) if (asym, s) in ca]
        if len(pts) >= 8:
            d, head, tail = segment_axis(pts)
            runs.append({'d': d, 'head': head, 'tail': tail, 'len': len(pts)})
    if len(runs) < 1:
        raise ValueError('no transmembrane segment has C-alpha atoms')
    kept = runs
    for _ in range(2):
        m = [[sum(r['len'] * r['d'][i] * r['d'][j] for r in kept) for j in range(3)] for i in range(3)]
        normal = top_eigenvector(m)
        kept = [r for r in runs if abs(dot(r['d'], normal)) >= math.cos(math.radians(MAX_TILT))] or runs
    # The two ends of each segment, the lower one first along the normal.
    ends = [sorted((dot(r['head'], normal), dot(r['tail'], normal))) for r in kept]
    centre = median([(lo + hi) / 2 for lo, hi in ends])
    band = (median([lo for lo, _ in ends]) - centre, median([hi for _, hi in ends]) - centre)
    return normal, centre, band, len(kept), len(runs)


def anchor_height(atoms, chains, anchor, normal, centre):
    key = anchor['entity'].lower()
    asyms = {asym for asym, text in chains.items() if key in text.lower()}
    if not asyms:
        raise ValueError(f'anchor entity "{anchor["entity"]}" matches no chain')
    lo, hi = anchor.get('residues', [-10 ** 9, 10 ** 9])
    hs = [dot(a['xyz'], normal) - centre for a in atoms
          if a['asym'] in asyms and a['name'] == 'CA' and a['seq'] is not None and lo <= a['seq'] <= hi]
    if not hs:
        raise ValueError(f'anchor {anchor} has no C-alpha atoms')
    return sum(hs) / len(hs), len(asyms)


def side_checks(atoms, normal, centre, band):
    """(Lys+Arg just outside the band on the +normal side, on the -normal side), (atoms above, below)."""
    plus = minus = above = below = 0
    for a in atoms:
        h = dot(a['xyz'], normal) - centre
        if h > 0:
            above += 1
        else:
            below += 1
        if a['name'] == 'CA' and a['res'] in ('LYS', 'ARG'):
            if band[1] < h <= band[1] + CHARGE_WINDOW:
                plus += 1
            elif band[0] - CHARGE_WINDOW <= h < band[0]:
                minus += 1
    return (plus, minus), (above, below)


def view_axis(atoms, normal):
    """In-plane unit vector of largest spread (the view looks across it, at the widest outline)."""
    e1 = norm(cross(normal, (1.0, 0.0, 0.0) if abs(normal[0]) < 0.9 else (0.0, 1.0, 0.0)))
    e2 = cross(normal, e1)
    us = [(dot(a['xyz'], e1), dot(a['xyz'], e2)) for a in atoms]
    mu = (sum(u for u, _ in us) / len(us), sum(v for _, v in us) / len(us))
    sxx = sum((u - mu[0]) ** 2 for u, _ in us)
    syy = sum((v - mu[1]) ** 2 for _, v in us)
    sxy = sum((u - mu[0]) * (v - mu[1]) for u, v in us)
    angle = 0.5 * math.atan2(2 * sxy, sxx - syy)
    return norm((e1[0] * math.cos(angle) + e2[0] * math.sin(angle),
                 e1[1] * math.cos(angle) + e2[1] * math.sin(angle),
                 e1[2] * math.cos(angle) + e2[2] * math.sin(angle)))


# ---------------------------------------------------------------- outline on a grid

def disk(r):
    return [(dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if dx * dx + dy * dy <= r * r]


def dilate(cells, w, h, r):
    out = bytearray(w * h)
    offs = disk(r)
    for idx in range(w * h):
        if cells[idx]:
            x, y = idx % w, idx // w
            for dx, dy in offs:
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h:
                    out[yy * w + xx] = 1
    return out


def erode(cells, w, h, r):
    inv = bytearray(1 - c for c in cells)
    grown = dilate(inv, w, h, r)
    return bytearray(1 - c for c in grown)


def fill_holes(cells, w, h, keep):
    """Fill the holes (background not reached from the border) smaller than `keep` cells."""
    seen = bytearray(w * h)
    stack = [i for i in range(w * h) if (i % w in (0, w - 1) or i // w in (0, h - 1)) and not cells[i]]
    for i in stack:
        seen[i] = 1
    while stack:
        i = stack.pop()
        x, y = i % w, i // w
        for j in ((i - 1) if x > 0 else -1, (i + 1) if x < w - 1 else -1, (i - w) if y > 0 else -1, (i + w) if y < h - 1 else -1):
            if j >= 0 and not seen[j] and not cells[j]:
                seen[j] = 1
                stack.append(j)
    holes = bytearray(0 if seen[i] or cells[i] else 1 for i in range(w * h))
    out = bytearray(cells)
    for members in pieces(holes, w, h):
        if len(members) < keep:
            for i in members:
                out[i] = 1
    return out


def pieces(cells, w, h):
    """Connected pieces (4-neighbour) as lists of cell indices."""
    label = [0] * (w * h)
    out = []
    for start in range(w * h):
        if cells[start] and not label[start]:
            label[start] = len(out) + 1
            stack, members = [start], []
            while stack:
                i = stack.pop()
                members.append(i)
                x, y = i % w, i // w
                for j in ((i - 1) if x > 0 else -1, (i + 1) if x < w - 1 else -1, (i - w) if y > 0 else -1, (i + w) if y < h - 1 else -1):
                    if j >= 0 and cells[j] and not label[j]:
                        label[j] = len(out) + 1
                        stack.append(j)
            out.append(members)
    return out


def trace(members, w):
    """Outer boundary of one filled piece, as grid-corner points, counter-clockwise (y up)."""
    inside = {(i % w, i // w) for i in members}
    nxt = {}
    for x, y in inside:
        # Each cell edge facing outside, directed with the cell on its left (y up); cell (x, y)
        # has corners (x, y) and (x + 1, y + 1).
        if (x, y - 1) not in inside:
            nxt.setdefault((x, y), []).append((x + 1, y))
        if (x + 1, y) not in inside:
            nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if (x, y + 1) not in inside:
            nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if (x - 1, y) not in inside:
            nxt.setdefault((x, y + 1), []).append((x, y))
    loops = []
    while nxt:
        start = min(nxt)
        loop, at, prev = [start], start, None
        while True:
            outs = nxt[at]
            if len(outs) == 1:
                step = outs[0]
            else:
                # Where two pieces touch at a corner, keep to the left (each loop round its own piece).
                dx0, dy0 = (at[0] - prev[0], at[1] - prev[1]) if prev else (1, 0)
                step = max(outs, key=lambda q: dx0 * (q[1] - at[1]) - dy0 * (q[0] - at[0]))
            outs.remove(step)
            if not outs:
                del nxt[at]
            prev, at = at, step
            if at == start:
                break
            loop.append(at)
        loops.append(loop)
    # The outer boundary runs counter-clockwise (positive area), holes clockwise.
    return sorted(loops, key=lambda lp: -area(lp))


def area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def simplify(pts, eps):
    """Douglas-Peucker on a closed loop, split at its two farthest-apart points."""
    def dp(seq):
        if len(seq) < 3:
            return seq
        (x0, y0), (x1, y1) = seq[0], seq[-1]
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        far, at = -1.0, 0
        for k in range(1, len(seq) - 1):
            d = abs(dy * (seq[k][0] - x0) - dx * (seq[k][1] - y0)) / length
            if d > far:
                far, at = d, k
        if far <= eps:
            return [seq[0], seq[-1]]
        return dp(seq[:at + 1])[:-1] + dp(seq[at:])
    a = 0
    b = max(range(len(pts)), key=lambda k: (pts[k][0] - pts[0][0]) ** 2 + (pts[k][1] - pts[0][1]) ** 2)
    first = dp(pts[a:b + 1])
    second = dp(pts[b:] + [pts[a]])
    return first[:-1] + second[:-1]


def outline(points):
    """Outline loops (A) of a set of projected atom positions."""
    pad = GROW + 2
    x0 = math.floor(min(p[0] for p in points)) - pad
    y0 = math.floor(min(p[1] for p in points)) - pad
    w = math.ceil(max(p[0] for p in points)) - x0 + pad + 1
    h = math.ceil(max(p[1] for p in points)) - y0 + pad + 1
    cells = bytearray(w * h)
    for x, y in points:
        cells[int(round(y - y0)) * w + int(round(x - x0))] = 1
    cells = fill_holes(erode(dilate(cells, w, h, GROW), w, h, SHRINK), w, h, KEEP_HOLE)
    found = pieces(cells, w, h)
    total = sum(len(p) for p in found)
    loops = []
    for members in sorted(found, key=len, reverse=True):
        if len(members) < MIN_PIECE * total:
            continue
        for loop in trace(members, w):
            # Grid corners -> A; cell (i, j) covers [i, i+1] x [j, j+1] round its point at i + 0.5.
            loop = simplify([(x + x0 - 0.5, y + y0 - 0.5) for x, y in loop], SIMPLIFY)
            if len(loop) >= 3:
                loops.append(loop)
    return loops, total


# ---------------------------------------------------------------- one protein

def shape_of(entry, info, report):
    pdb = entry['pdb']
    atoms, chains = load_structure(pdb)
    segments = membrane_segments(info)
    normal, centre, band, n_used, n_all = membrane_frame(atoms, segments)
    side, n_chains = anchor_height(atoms, chains, entry['anchor'], normal, centre)
    if band[0] < side < band[1]:
        raise ValueError(f'{pdb}: the anchor sits inside the membrane band ({side:.1f} A); pick another')
    # +normal points to the side the anchor names.
    if (side > 0) != (entry['anchor']['side'] == 'N'):
        normal = scale(normal, -1)
        band = (-band[1], -band[0])
        centre = -centre
    (kr_n, kr_p), (mass_n, mass_p) = side_checks(atoms, normal, centre, band)
    xaxis = view_axis(atoms, normal)
    if entry.get('view'):
        # Turned about the normal by "view" degrees from the widest outline.
        a = math.radians(entry['view']['turn'])
        yaxis = cross(normal, xaxis)
        xaxis = norm(tuple(xaxis[i] * math.cos(a) + yaxis[i] * math.sin(a) for i in range(3)))
    pts = [(dot(a['xyz'], xaxis), dot(a['xyz'], normal) - centre) for a in atoms]
    mid = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
    pts = [(x - mid, y) for x, y in pts]
    loops, cells = outline(pts)
    xs = [x for lp in loops for x, _ in lp]
    ys = [y for lp in loops for _, y in lp]
    agree = 'agrees' if kr_n > kr_p else 'DISAGREES'
    report.append(f'{entry["id"]:10s} {pdb}  {len(atoms):6d} atoms  segments {n_used}/{n_all}  '
                  f'band {band[0]:+.1f}..{band[1]:+.1f} A  anchor {abs(side):.0f} A on {entry["anchor"]["side"]} '
                  f'({n_chains} chain{"s" if n_chains > 1 else ""})  K+R N:P {kr_n}:{kr_p} ({agree})  '
                  f'atoms N:P {mass_n}:{mass_p}  size {max(xs) - min(xs):.0f} x {max(ys) - min(ys):.0f} A  '
                  f'{len(loops)} loop(s), {sum(len(lp) for lp in loops)} points')
    r1 = lambda v: round(v * 2) / 2 or 0.0
    return {
        'paths': [[[r1(x), r1(y)] for x, y in lp] for lp in loops],
        'box': [r1(min(xs)), r1(min(ys)), r1(max(xs)), r1(max(ys))],
        'band': [r1(band[0]), r1(band[1])],
    }, {'atoms': len(atoms), 'segments': n_used, 'positive_inside': [kr_n, kr_p]}


def membrane_segments(info):
    """(asym, first, last) of each transmembrane segment; OPM where it has any, else PDBTM."""
    found = {'OPM': [], 'PDBTM': []}
    for ent in info['polymer_entities']:
        for inst in ent['polymer_entity_instances'] or []:
            asym = inst['rcsb_polymer_entity_instance_container_identifiers']['asym_id']
            for feat in inst['rcsb_polymer_instance_feature'] or []:
                if feat['type'] == 'MEMBRANE_SEGMENT' and feat['provenance_source'] in found:
                    found[feat['provenance_source']].extend((asym, p['beg_seq_id'], p['end_seq_id']) for p in feat['feature_positions'])
    return found['OPM'] or found['PDBTM']


def source_of(entry, info):
    """Where the structure comes from, for the page's credit line."""
    key = entry['anchor']['entity'].lower()
    organism = ''
    for ent in info['polymer_entities']:
        if key in (ent['rcsb_polymer_entity']['pdbx_description'] or '').lower():
            names = ent.get('rcsb_entity_source_organism') or []
            organism = names[0]['scientific_name'] if names else ''
    cite = info.get('rcsb_primary_citation') or {}
    res = (info.get('rcsb_entry_info') or {}).get('resolution_combined') or []
    return {
        'title': info['struct']['title'],
        'organism': organism,
        'method': ', '.join(e['method'] for e in info.get('exptl') or []),
        'resolution': round(res[0], 2) if res else None,
        'citation': {k: cite.get(k) for k in ('title', 'journal_abbrev', 'year', 'pdbx_database_id_DOI')},
    }


# ---------------------------------------------------------------- checks for tools/build.py

KEYS = {'about', 'skip_cells', 'proteins'}
PROTEIN_KEYS = {'id', 'pdb', 'reactions', 'name', 'anchor', 'view', 'skip_cells', 'shape', 'source'}
ANCHOR_KEYS = {'entity', 'residues', 'side', 'why'}
PDB_ID = re.compile(r'^[0-9][A-Z0-9]{3}$')


def validate(data, equation, report, check_text):
    """Check data/proteins.json; return what the page needs, or None when there is nothing."""
    where = 'proteins.json'
    if not data:
        return None
    for key in data:
        if key not in KEYS:
            report.error(where, f'unknown key "{key}"')
    check_text(data.get('about'), f'{where} about', report)
    skip = data.get('skip_cells') or {}
    if not isinstance(skip, dict) or not all(isinstance(k, str) and isinstance(v, str) and v for k, v in skip.items()):
        report.error(where, '"skip_cells" must map a cell id to the reason its membranes keep plain badges')
        skip = {}
    out = []
    seen, taken = set(), {}
    for i, entry in enumerate(data.get('proteins') or []):
        pid = entry.get('id') if isinstance(entry, dict) else None
        if not isinstance(pid, str) or not pid or pid in seen:
            report.error(where, f'protein {i + 1} needs a unique "id"')
            continue
        seen.add(pid)
        pw = f'{where} {pid}'
        for key in entry:
            if key not in PROTEIN_KEYS:
                report.error(pw, f'unknown key "{key}"')
        if not PDB_ID.match(str(entry.get('pdb', ''))):
            report.error(pw, '"pdb" must be a PDB id such as "5XTD"')
        rids = entry.get('reactions')
        if not isinstance(rids, list) or not rids:
            report.error(pw, '"reactions" must list the reactions this protein carries out')
            rids = []
        for rid in rids:
            if rid not in equation:
                report.error(pw, f'reaction "{rid}" is not in the network')
            elif rid in taken:
                report.error(pw, f'reaction "{rid}" is already drawn as {taken[rid]}')
            else:
                taken[rid] = pid
        check_text(entry.get('name'), f'{pw} name', report)
        anchor = entry.get('anchor')
        if not isinstance(anchor, dict) or anchor.get('side') not in ('N', 'P') or not anchor.get('entity') \
                or not anchor.get('why') or set(anchor) - ANCHOR_KEYS:
            report.error(pw, '"anchor" needs "entity", "side" ("N" or "P") and "why" (and maybe "residues")')
        elif 'residues' in anchor and not (isinstance(anchor['residues'], list) and len(anchor['residues']) == 2
                                           and all(isinstance(v, int) for v in anchor['residues'])):
            report.error(pw, 'anchor "residues" must be [first, last] (label_seq_id)')
        view = entry.get('view')
        if view is not None and not (isinstance(view, dict) and isinstance(view.get('turn'), (int, float))
                                     and view.get('why') and set(view) <= {'turn', 'why'}):
            report.error(pw, '"view" must be {"turn": degrees, "why": "..."}')
        pskip = entry.get('skip_cells')
        if pskip is not None and not (isinstance(pskip, list) and all(isinstance(c, str) and c for c in pskip)):
            report.error(pw, '"skip_cells" must be a list of cell ids')
        shape = entry.get('shape')
        ok = isinstance(shape, dict) and isinstance(shape.get('paths'), list) and shape['paths'] \
            and all(isinstance(lp, list) and len(lp) >= 3 and all(isinstance(pt, list) and len(pt) == 2
                    and all(isinstance(v, (int, float)) for v in pt) for pt in lp) for lp in shape['paths']) \
            and isinstance(shape.get('box'), list) and len(shape['box']) == 4 \
            and isinstance(shape.get('band'), list) and len(shape['band']) == 2
        if not ok or not isinstance(entry.get('source'), dict):
            report.error(pw, 'no outline yet; run python3 tools/protein_shapes.py fetch, then python3 tools/protein_shapes.py')
            continue
        item = {k: entry[k] for k in ('id', 'pdb', 'reactions', 'name', 'shape', 'source')}
        if pskip:
            item['skip_cells'] = list(pskip)
        out.append(item)
    return {'about': data.get('about'), 'skip_cells': sorted(skip), 'proteins': out} if out else None


# ---------------------------------------------------------------- commands

def fetch(entries):
    CACHE.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        pdb = entry['pdb']
        cif = CACHE / f'{pdb}.cif.gz'
        if not cif.exists():
            with urllib.request.urlopen(f'https://files.rcsb.org/download/{pdb}.cif.gz', timeout=120) as r:
                cif.write_bytes(r.read())
            print('downloaded', cif.name)
        meta = CACHE / f'{pdb}.rcsb.json'
        if not meta.exists():
            body = json.dumps({'query': QUERY, 'variables': {'id': pdb}}).encode()
            req = urllib.request.Request(GRAPHQL, data=body, headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=60) as r:
                answer = json.loads(r.read())
            if answer.get('errors'):
                raise SystemExit(f'{pdb}: {answer["errors"]}')
            meta.write_text(json.dumps(answer['data']['entry'], indent=1), encoding='utf-8')
            print('fetched', meta.name)


def draw_svg(entry, shape, out):
    """A look at one outline: the membrane band in grey, N side up."""
    x0, y0, x1, y1 = shape['box']
    pad = 12
    w, h = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    tx = lambda x: x - x0 + pad
    ty = lambda y: y1 - y + pad
    lo, hi = shape['band']
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w * 3:.0f}">',
             f'<rect x="0" y="{ty(hi):.1f}" width="{w:.0f}" height="{hi - lo:.1f}" fill="#e8dcc0"/>',
             f'<text x="4" y="10" font-size="7">N side ({entry["id"]}, {entry["pdb"]})</text>',
             f'<text x="4" y="{h - 3:.0f}" font-size="7">P side</text>']
    d = ''.join('M' + 'L'.join(f'{tx(x):.1f} {ty(y):.1f}' for x, y in lp) + 'Z' for lp in shape['paths'])
    parts.append(f'<path d="{d}" fill="#6a8fc8" fill-opacity="0.55" fill-rule="evenodd" stroke="#234" stroke-width="0.6"/>')
    parts.append('</svg>')
    out.write_text('\n'.join(parts), encoding='utf-8')


def main(argv):
    doc = json.loads(DATA.read_text(encoding='utf-8'))
    entries = doc['proteins']
    if argv[:1] == ['fetch']:
        fetch(entries)
        return
    svg_dir = Path(argv[1]) if argv[:1] == ['svg'] and len(argv) > 1 else None
    report = []
    for entry in entries:
        info = json.loads((CACHE / f'{entry["pdb"]}.rcsb.json').read_text(encoding='utf-8'))
        shape, _ = shape_of(entry, info, report)
        entry['shape'] = shape
        entry['source'] = source_of(entry, info)
        if svg_dir:
            svg_dir.mkdir(parents=True, exist_ok=True)
            draw_svg(entry, shape, svg_dir / f'{entry["id"]}.svg')
    print('\n'.join(report))
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    # Lists of plain numbers or ids go on one line, so the file stays readable.
    item = r'(?:-?[\d.]+|null|"[^"\\,\[\]]*")'
    text = re.sub(r'\[\s*(' + item + r'(?:,\s*' + item + r')*)\s*\]',
                  lambda m: '[' + re.sub(r',\s*', ', ', m.group(1)) + ']', text)
    DATA.write_text(text + '\n', encoding='utf-8')
    print('wrote', DATA.relative_to(ROOT))


if __name__ == '__main__':
    main(sys.argv[1:])
