"""Which atoms change in a reaction, for highlighting in the drawn structural equation.

    python3 tools/changes.py RID [RID ...]     print the atom mapping and the changed atoms

The page draws each reaction's main metabolites (cofactors such as ATP, NAD+,
CoA, H2O are written on the arrow, as in web/app.js structEqHtml). This module
maps the atoms of those substrates onto those products and marks an atom as
changed when, between the two sides, it

  * has no partner, or its partner is in a cofactor written on the arrow and it
    belongs to the smaller part of its molecule (so a leaving PPi or CO2 is marked
    as a whole, but not the UMP part of UDP-glucose that comes from UTP),
  * gains or loses a bond, or a bond changes order (aromatic counts as single
    or double, so Kekule and aromatic spellings of one ring agree),
  * gains or loses H, or changes charge,
  * or keeps its bonds but inverts its configuration (epimerases), or sits on a
    double bond that turns cis <-> trans (maleylacetoacetate isomerase).

A phosphorus that changes takes its terminal oxygens with it, so a transferred
phosphoryl group is marked as a whole.

The mapping is greedy and deterministic. The carbon skeleton is mapped first,
one common fragment at a time: start from an atom pair whose surroundings agree
far out and grow along bonds that exist on both sides. For each fragment the
best few seeds are tried, each is completed into a whole mapping, and the seed
whose mapping changes the fewest bonds wins (a bond made or broken counts 1, a
change of order 1/2, C-C bonds CC_WEIGHT times), so transaldolase moves a 3-carbon unit
instead of matching the longest chain and moving a phosphate; on a tie, the
mapping that changes carbon oxidation levels least.
Then the other atoms are grown outward from the skeleton, and whatever is left
is seeded the same way, keeping the largest fragment. Fewest changes is the aim;
it is a heuristic, not a mechanism, so the CLI prints each mapping for review
and the page says what the marks mean.

Reactions are not marked when a drawn species has a coefficient above
MAX_COPIES (fatty acid synthase's 7 malonyl-CoA), since the copies are capped.

Only the standard library is used.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures  # noqa: E402

RADIUS = 12          # how far out atom surroundings are compared
SEEDS = 24           # seeds tried per fragment (the most similar pairs)
MARK = 1             # SMILES atom class used for highlighted atoms
MAX_COPIES = 3       # a species with coefficient n takes part n times, up to this
CC_WEIGHT = 3        # a C-C bond made or broken costs this much (the skeleton rarely changes)


class Mol:
    """Heavy-atom graph of one drawn structure."""

    def __init__(self, smiles):
        self.smiles = smiles
        self.atoms = structures.parse_smiles(smiles)
        a = self.atoms
        self.heavy = [i for i, x in enumerate(a) if x['element'] != 'H']
        self.h = {i: structures.own_h(a[i]) + sum(1 for j, _ in a[i]['nbrs'] if a[j]['element'] == 'H')
                  for i in self.heavy}
        self.adj = {i: {j: o for j, o in a[i]['nbrs'] if a[j]['element'] != 'H'} for i in self.heavy}


def same_order(a, b):
    return a == b or (1.5 in (a, b) and {a, b} <= {1.0, 1.5, 2.0})


class Mapping:
    def __init__(self, left, right):
        # left/right: list of (key, Mol). Nodes are (side, k, atom index).
        self.mols = {('L', k): m for k, (_, m) in enumerate(left)}
        self.mols.update({('R', k): m for k, (_, m) in enumerate(right)})
        self.nodes = {'L': [], 'R': []}
        for (side, k), m in sorted(self.mols.items()):
            self.nodes[side] += [(side, k, i) for i in m.heavy]
        self.adj = {}
        for (side, k), m in self.mols.items():
            for i in m.heavy:
                self.adj[(side, k, i)] = {(side, k, j): o for j, o in m.adj[i].items()}
        self.pos = {n: i for side in self.nodes for i, n in enumerate(self.nodes[side])}
        self.el = {n: self.atom(n)['element'] for side in self.nodes for n in self.nodes[side]}
        self._invariants()
        self._depth = {}
        # Every same-element pair, most alike first: where seeds are picked from.
        self.pairs = sorted(((x, y) for x in self.nodes['L'] for y in self.nodes['R'] if self.el[x] == self.el[y]),
                            key=lambda p: (self.depth(*p), self.el[p[0]] == 'C', -self.pos[p[0]], -self.pos[p[1]]),
                            reverse=True)
        self.fwd = {}
        self.back = {}

    def atom(self, n):
        return self.mols[n[:2]].atoms[n[2]]

    def elem(self, n):
        return self.el[n]

    def hcount(self, n):
        return self.mols[n[:2]].h[n[2]]

    def _invariants(self):
        """Refined labels per radius: topo (elements only) and exact (H, charge, bond orders)."""
        every = self.nodes['L'] + self.nodes['R']
        topo = {n: self.elem(n) for n in every}
        exact = {n: (self.elem(n), self.atom(n)['charge'], self.hcount(n)) for n in every}
        self.topo, self.exact = [topo], [exact]
        for _ in range(RADIUS):
            seen_t, seen_e = {}, {}
            nt, ne = {}, {}
            for n in every:
                kt = (topo[n], tuple(sorted(topo[m] for m in self.adj[n])))
                ke = (exact[n], tuple(sorted((o, exact[m]) for m, o in self.adj[n].items())))
                nt[n] = seen_t.setdefault(kt, len(seen_t))
                ne[n] = seen_e.setdefault(ke, len(seen_e))
            topo, exact = nt, ne
            self.topo.append(topo)
            self.exact.append(exact)

    def depth(self, x, y):
        """How far out the surroundings of x and y agree: (exact radius, topo radius)."""
        if (x, y) in self._depth:
            return self._depth[(x, y)]
        de = dt = -1
        for r in range(RADIUS + 1):
            if self.exact[r][x] != self.exact[r][y]:
                break
            de = r
        for r in range(RADIUS + 1):
            if self.topo[r][x] != self.topo[r][y]:
                break
            dt = r
        self._depth[(x, y)] = (de, dt)
        return de, dt

    def _consistency(self, x, y, fwd, back):
        good = bad = 0
        for u, o in self.adj[x].items():
            if u in fwd:
                if fwd[u] in self.adj[y]:
                    good += 2 if same_order(o, self.adj[y][fwd[u]]) else 1
                else:
                    bad += 1
        for v in self.adj[y]:
            if v in back and back[v] not in self.adj[x]:
                bad += 1
        return good, bad

    def _grow(self, seed, fwd, back, only=None):
        """Extend the mapping (from a new seed pair, or from what is mapped when seed is None)
        along bonds present on both sides; returns the pairs added.
        only: restrict the new pairs to this element (the carbon-skeleton pass)."""
        el, adj, pos = self.el, self.adj, self.pos
        added = []
        if seed:
            fwd[seed[0]], back[seed[1]] = seed[1], seed[0]
            added.append(seed)
        cand = {}                              # free pair next to a mapped pair -> its key

        def add_around(x, y):
            for u in adj[x]:
                if u in fwd or (only and el[u] != only):
                    continue
                for v in adj[y]:
                    if v not in back and el[v] == el[u]:
                        cand[(u, v)] = None
        for x, y in list(fwd.items()):
            add_around(x, y)
        dirty = list(cand)
        while True:
            for pair in dirty:
                u, v = pair
                good, bad = self._consistency(u, v, fwd, back)
                cand[pair] = (good - 2 * bad, self.depth(u, v), -pos[u], -pos[v])
            if not cand:
                return added
            best = max(cand, key=cand.get)     # keys are unique (they end in the positions)
            if cand[best][0] <= 0:
                return added
            u, v = best
            fwd[u], back[v] = v, u
            added.append(best)
            for pair in [q for q in cand if q[0] == u or q[1] == v]:
                del cand[pair]
            # Only pairs next to u or v see their consistency change.
            dirty = [q for q in cand if q[0] in adj[u] or q[1] in adj[v]]
            before = set(cand)
            add_around(u, v)
            dirty += [q for q in cand if q not in before]

    def run(self):
        self.fwd, self.back = self._passes({}, {}, SEEDS)

    def _passes(self, fwd, back, seeds):
        # Carbon skeleton first (C-C bonds are rarely made or broken), then everything else.
        # The second pass first grows outward from the skeleton, so atoms on a carbon stay
        # on it (a phosphoryl group moves, the C-O oxygen stays), then maps what is left.
        fwd, back = self._fragments(fwd, back, 'C', seeds)
        self._grow(None, fwd, back)
        return self._fragments(fwd, back, None, seeds)

    def _fragments(self, fwd, back, only, seeds):
        start = 0                              # pairs before this one stay taken: the mapping only grows
        while True:
            ranked = []
            for i in range(start, len(self.pairs)):
                x, y = self.pairs[i]
                if x not in fwd and y not in back and (not only or self.el[x] == only):
                    if not ranked:
                        start = i
                    ranked.append((x, y))
                    if len(ranked) == seeds:
                        break
            if not ranked:
                return fwd, back
            best, best_key = None, None
            for seed in ranked:
                f, b = dict(fwd), dict(back)
                grown = self._grow(seed, f, b, only)
                key = (len(grown), sum(sum(self.depth(*p)) for p in grown))
                if only and len(ranked) > 1:   # a skeleton fragment is judged by where it leads
                    whole = self._passes(dict(f), dict(b), 1)
                    key = (-self.cost(*whole), -self.redox(whole[0])) + key
                if best_key is None or key > best_key:
                    best, best_key = (f, b), key
            fwd, back = best

    def _ox(self, n):
        """Oxidation level of a carbon: bonds to O/N/halogen minus H."""
        return sum(o for u, o in self.adj[n].items() if self.elem(u) in ('O', 'N', 'F', 'Cl', 'Br', 'I')) - self.hcount(n)

    def redox(self, fwd):
        """Total change in carbon oxidation level: the tie-break between mappings that change
        as many bonds (keep the ketose C=O at the hemiketal carbon, not swap CH2OH and C=O)."""
        return sum(abs(self._ox(x) - self._ox(y)) for x, y in fwd.items() if self.elem(x) == 'C')

    def cost(self, fwd, back):
        """Bonds made or broken (1 each) or changed in order (1/2) under this mapping; C-C bonds count CC_WEIGHT times."""
        total = 0
        for side, mine in (('L', fwd), ('R', back)):
            for n in self.nodes[side]:
                m = mine.get(n)
                for u, o in self.adj[n].items():
                    if self.pos[u] < self.pos[n]:
                        continue                         # each bond once
                    w = CC_WEIGHT if self.elem(n) == self.elem(u) == 'C' else 1
                    mu = mine.get(u)
                    if m is None or mu is None or mu not in self.adj[m]:
                        total += w
                    elif side == 'L' and not same_order(o, self.adj[m][mu]):
                        total += w / 2                   # a C=O becoming C-OH is a smaller change
        return total

    # ------------------------------------------------------------ what changed
    def _stereo_inverted(self, x, y):
        ax, ay = self.atom(x), self.atom(y)
        if not ax['chiral'] or not ay['chiral']:
            return False

        def order(n, atom):
            out = []
            for j in atom['order']:
                out.append('H' if self.mols[n[:2]].atoms[j]['element'] == 'H' else (n[0], n[1], j))
            if atom['hcount']:
                out.insert(1 if atom['prev'] is not None else 0, 'H')
            return out
        ox = [m if m == 'H' else self.fwd.get(m) for m in order(x, ax)]
        oy = order(y, ay)
        if None in ox or sorted(map(str, ox)) != sorted(map(str, oy)) or len(ox) != 4:
            return False                       # bonding differs: already marked
        perm = [oy.index(m) for m in ox]
        odd = sum(1 for i in range(4) for j in range(i + 1, 4) if perm[i] > perm[j]) % 2
        return (ax['chiral'] == ay['chiral']) == bool(odd)

    def _side(self, n, a, x):
        """+1/-1: whether neighbour x of double-bond atom a (partner n) is drawn above or below."""
        mol = self.mols[a[:2]]
        dirs = mol.atoms[a[2]]['dirs']
        if x[2] in dirs:
            return dirs[x[2]]
        others = [j for j in dirs if j != n[2]]
        return -dirs[others[0]] if others else None

    def _geometry_flipped(self, x, y):
        """Does the double bond x=w (left) become cis/trans-inverted as y=fwd[w] (right)?"""
        for w, o in self.adj[x].items():
            if o != 2.0 or w not in self.fwd or self.fwd[w] not in self.adj[y] or self.adj[y][self.fwd[w]] != 2.0:
                continue
            z = self.fwd[w]
            for p in self.adj[x]:
                for q in self.adj[w]:
                    if p == w or q == x or p not in self.fwd or q not in self.fwd:
                        continue
                    sides = (self._side(w, x, p), self._side(x, w, q), self._side(z, y, self.fwd[p]),
                             self._side(y, z, self.fwd[q]))
                    if None not in sides and (sides[0] == sides[1]) != (sides[2] == sides[3]):
                        return True
        return False

    def changed(self, n):
        side = n[0]
        mine, theirs = (self.fwd, self.back) if side == 'L' else (self.back, self.fwd)
        if n not in mine:
            return True
        m = mine[n]
        if self.hcount(n) != self.hcount(m) or self.atom(n)['charge'] != self.atom(m)['charge']:
            return True
        for u, o in self.adj[n].items():
            if u not in mine or mine[u] not in self.adj[m] or not same_order(o, self.adj[m][mine[u]]):
                return True
        for v in self.adj[m]:
            if v not in theirs or theirs[v] not in self.adj[n]:
                return True
        x, y = (n, m) if side == 'L' else (m, n)
        return self._stereo_inverted(x, y) or self._geometry_flipped(x, y)

    def marks(self, hidden=()):
        """{(side, k): set of atom indices} to highlight. hidden: molecules written on the
        arrow. The atoms of a drawn molecule that go to or come from one of them are marked
        when they are the smaller part of it (a leaving PPi or CO2, the CoA of an acyl-CoA),
        not when they are most of it (the UMP part of UDP-glucose comes from UTP)."""
        out = {key: set() for key in self.mols}
        for side in ('L', 'R'):
            mine = self.fwd if side == 'L' else self.back
            moved = {}
            for n in self.nodes[side]:
                if self.changed(n):
                    out[n[:2]].add(n[2])
                m = mine.get(n)
                if n[:2] not in hidden and m is not None and m[:2] in hidden:
                    moved.setdefault((n[:2], m[:2]), set()).add(n[2])
            for (key, _), idx in moved.items():
                if 2 * len(idx) < len(self.mols[key].heavy):
                    out[key] |= idx
        for key, idx in out.items():           # a moving phosphoryl group is marked whole
            mol = self.mols[key]
            for i in list(idx):
                if mol.atoms[i]['element'] == 'P':
                    idx.update(j for j in mol.adj[i] if mol.atoms[j]['element'] == 'O' and len(mol.adj[j]) == 1)
        return out


def annotate(smiles, marked):
    """The SMILES with the marked atoms written as bracket atoms of class MARK."""
    atoms = structures.parse_smiles(smiles)
    out = smiles
    for i in sorted(marked, key=lambda i: atoms[i]['span'][0], reverse=True):
        a = atoms[i]
        start, end = a['span']
        if a['hcount'] is not None:                          # already a bracket atom
            new = out[start:end - 1] + f':{MARK}]'
        else:
            h = structures.own_h(a)
            new = '[' + out[start:end] + ('H' + (str(h) if h > 1 else '') if h else '') + f':{MARK}]'
        out = out[:start] + new + out[end:]
    if structures.smiles_formula(out) != structures.smiles_formula(smiles):
        raise ValueError(f'annotating changed the formula of {smiles}')
    return out


def uid_of(bigg_id):
    head, _, tail = bigg_id.rpartition('_')
    return head if head and len(tail) == 1 and tail.isalpha() else bigg_id


def drawn_participants(participants, metabolites, kind):
    """(substrates, products) the page draws for this reaction, as web/app.js picks them."""
    if kind in ('transport', 'exchange'):
        return None
    minor = lambda u: u in ('h', 'h2o')
    main = [p for p in participants if not metabolites.get(uid_of(p['bigg_id']), {}).get('currency')]
    if not main:
        main = [p for p in participants if not minor(uid_of(p['bigg_id']))]
    return ([uid_of(p['bigg_id']) for p in main if p['coefficient'] < 0],
            [uid_of(p['bigg_id']) for p in main if p['coefficient'] > 0])


def shown_smiles(info):
    """What the page draws: acyl-CoAs as R-CO-S-CoA."""
    smiles = info.get('smiles')
    return (structures.coa_short(smiles) or smiles) if smiles else None


def hidden_smiles(uid, info):
    """A cofactor written on the arrow still takes part in the mapping. Free CoA is written as
    HS-CoA ("S*") to match the shortened acyl-CoAs, so only its thiol S is compared."""
    return 'S*' if uid == 'coa' else info.get('smiles')


def reaction_marks(participants, metabolites, kind):
    """({'s': {uid: annotated SMILES}, 'p': {...}}, Mapping, keys) for the drawn substrates and
    products that change; (None, None, None) when there is nothing to mark.

    Cofactors on the arrow are mapped too (so atoms that come from ATP or go to AMP are not
    mistaken for new or lost atoms) but never marked. A species with coefficient n takes part
    n times (at most MAX_COPIES); its drawn structure shows the union of the marks of its copies."""
    picked = drawn_participants(participants, metabolites, kind)
    if not picked or kind == 'lumped':
        return None, None, None
    if any(abs(p['coefficient']) > MAX_COPIES and uid_of(p['bigg_id']) in picked[0] + picked[1]
           for p in participants):
        return None, None, None
    drawn = {'L': set(picked[0]), 'R': set(picked[1])}
    sides = {'L': [], 'R': []}
    for p in sorted(participants, key=lambda p: p['bigg_id']):
        uid = uid_of(p['bigg_id'])
        if uid == 'h':
            continue
        side = 'L' if p['coefficient'] < 0 else 'R'
        info = metabolites.get(uid, {})
        shown = uid in drawn[side]
        smiles = shown_smiles(info) if shown else hidden_smiles(uid, info)
        if not smiles:
            continue
        coef = abs(p['coefficient'])
        copies = min(int(round(coef)), MAX_COPIES) if abs(coef - round(coef)) < 1e-9 and coef >= 1 else 1
        for _ in range(copies):
            sides[side].append(((uid, shown), Mol(smiles)))
    # Nothing to compare when one side has no drawn structure (e.g. glycogen, thioredoxin).
    if not any(k[1] for k, _ in sides['L']) or not any(k[1] for k, _ in sides['R']):
        return None, None, None
    mapping = Mapping(sides['L'], sides['R'])
    mapping.run()
    keys = {('L', k): key for k, (key, _) in enumerate(sides['L'])}
    keys.update({('R', k): key for k, (key, _) in enumerate(sides['R'])})
    marks = mapping.marks(hidden_keys(keys))
    union = {}
    for mk, idx in marks.items():
        uid, shown = keys[mk]
        if shown:
            union.setdefault((mk[0], uid), (mapping.mols[mk].smiles, set()))[1].update(idx)
    out = {'s': {}, 'p': {}}
    for (side, uid), (smiles, idx) in sorted(union.items()):
        if idx:
            out['s' if side == 'L' else 'p'][uid] = annotate(smiles, idx)
    return out, mapping, keys


def network_marks(equation, metabolites, kinds, cache_file=None):
    """({rid: {'s': {uid: annotated SMILES}, 'p': {...}}}, [(rid, error)]) for every reaction.

    Results are cached per reaction in cache_file (JSON), keyed by a hash of this module, the
    SMILES parser and everything the reaction's mapping reads, so a rebuild only maps what changed."""
    import hashlib
    import json
    here = Path(__file__).resolve().parent
    code = hashlib.sha256((here / 'changes.py').read_bytes() + (here / 'structures.py').read_bytes()).hexdigest()
    cache = {}
    if cache_file and Path(cache_file).exists():
        try:
            cache = json.loads(Path(cache_file).read_text())
        except ValueError:
            cache = {}
    kept, out, errors = {}, {}, []
    for rid, participants in sorted(equation.items()):
        uids = sorted({uid_of(p['bigg_id']) for p in participants})
        inputs = {'code': code, 'participants': participants, 'kind': kinds.get(rid),
                  'mets': {u: [metabolites.get(u, {}).get('smiles'), bool(metabolites.get(u, {}).get('currency'))]
                           for u in uids}}
        key = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        if key in cache:
            result = cache[key]
        else:
            try:
                result, _, _ = reaction_marks(participants, metabolites, kinds.get(rid))
            except Exception as exc:                        # report, never break the build
                errors.append((rid, f'{type(exc).__name__}: {exc}'))
                continue
        kept[key] = result
        if result and (result['s'] or result['p']):
            out[rid] = result
    if cache_file:
        Path(cache_file).parent.mkdir(parents=True, exist_ok=True)
        Path(cache_file).write_text(json.dumps(kept, sort_keys=True))
    return out, errors


def hidden_keys(keys):
    return {mk for mk, (_, shown) in keys.items() if not shown}


def describe(mapping, keys):
    """Readable lines: each molecule with its marked atoms and their partners."""
    lines = []
    marks = mapping.marks(hidden_keys(keys))
    for (side, k), mol in sorted(mapping.mols.items()):
        uid, shown = keys[(side, k)]
        bits = []
        for i in sorted(marks[(side, k)]):
            n = (side, k, i)
            other = (mapping.fwd if side == 'L' else mapping.back).get(n)
            el = mol.atoms[i]['element']
            nb = ''.join(sorted(mol.atoms[j]['element'] for j in mol.adj[i]))
            where = f'->{keys[other[:2]][0]}#{other[2]}' if other else ' (no partner)'
            bits.append(f'{el}{i}[{nb}]{where}')
        tag = '' if shown else ' (on arrow)'
        lines.append(f'  {side} {uid}{tag}: ' + (', '.join(bits) if bits else 'unchanged'))
    return lines


if __name__ == '__main__':
    import json
    root = Path(__file__).resolve().parent.parent
    metabolites = json.loads((root / 'data' / 'metabolites.json').read_text())
    reactions, kinds = {}, {}
    for f in sorted((root / 'data' / 'maps').glob('*.escher.json')):
        body = json.loads(f.read_text())
        maps = body[1] if isinstance(body, list) else body
        for r in maps['reactions'].values():
            reactions[r['bigg_id']] = r['metabolites']
    for f in sorted((root / 'data' / 'reactions').glob('*.json')):
        for rid, ann in json.loads(f.read_text()).items():
            kinds[rid] = ann.get('kind')
    for rid in sys.argv[1:] or sorted(reactions):
        out, mapping, keys = reaction_marks(reactions[rid], metabolites, kinds.get(rid))
        if mapping is None:
            print(f'{rid}: not marked')
            continue
        print(rid)
        print('\n'.join(describe(mapping, keys)))
