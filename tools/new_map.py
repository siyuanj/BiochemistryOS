#!/usr/bin/env python3
"""Generate an Escher map for a pathway from a short spec and register it as a module.

Use this when no ready-made Escher map exists for a pathway and you do not want
to draw one by hand. The result is an ordinary Escher map: it can still be
opened and rearranged in Escher Builder (https://escher.github.io) afterwards.

Usage:
    python3 tools/new_map.py data/specs/MODULE.json [--stage N] [--pathway ID] [--dry-run]

Spec (JSON):
    {
      "module": "urea_cycle",                    module id, also the map file name
      "name": "Urea cycle",                      map title
      "model": "recon1",                         model with stoichiometry, names, formulas
                                                 (downloaded on first use, see tools/models.py)
      "dx": 4400, "dy": 3300,                    position of the module on the big map
      "paths": [
        {"layout": "cycle", "center": [900, 900], "radius": 450,
         "start_angle": 180, "clockwise": true,
         "reactions": ["OCBTm", "CITRtm", "ARGSS", "ARGSL", "ARGN", "ORNt3m"]},
        {"layout": "line", "end_at": "cbp_m", "direction": "right",
         "reactions": ["CBPSam"]}
      ],
      "main": {"CBPSam": ["nh4_m", "cbp_m"]},     optional: main reactant and product of a reaction
      "reactions": {                              optional: reactions that are not in the model
        "RBPC": {"name": "RuBisCO", "reversible": false,
                 "metabolites": {"rb15bp_h": -1, "co2_h": -1, "h2o_h": -1, "3pg_h": 2, "h_h": 2}}
      },
      "metabolites": {                            optional: metabolites that are not in the model
        "rb15bp_h": {"name": "Ribulose 1,5-bisphosphate", "formula": "C5H8O11P2"}
      },
      "reversible": {"PGK": true}                 optional: override the model's reversibility
    }

Layouts:
    line    reactions in order along a straight line.
            "start": [x, y]  or  "start_at": "bigg_id" (begin at a metabolite already on this map)
            or  "end_at": "bigg_id" (finish at a metabolite already on this map);
            "direction": right | left | up | down;  "step": distance between metabolites (420)
    cycle   reactions in order around a circle; the last one returns to the first metabolite.
            "center": [x, y]  or  "start_at": "bigg_id" (the first metabolite is a node already
            on this map; the circle is placed so that this node sits at start_angle);
            "radius";  "start_angle" in degrees (0 = east, 90 = south);  "clockwise": true | false.
            Two reactions make a substrate cycle (A -> B -> A) drawn as two arcs; give both in "main".

Each reaction has one main reactant and one main product (the backbone of the
path). They are inferred from the metabolites that neighbouring reactions
share; give "main" where the script says it cannot decide. Everything else in
the reaction is drawn as a side branch: small nodes for cofactors (ATP, NADH,
H2O, ...), full-size nodes for the rest.

After writing data/maps/MODULE.escher.json the script registers the module the
same way tools/import_escher.py does.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_escher import COMPARTMENT, DATA, ROOT, load, register, universal_id  # noqa: E402
from models import model_path  # noqa: E402

CURRENCY = {
    'atp', 'adp', 'amp', 'gtp', 'gdp', 'gmp', 'utp', 'udp', 'ump', 'ctp', 'cdp', 'cmp', 'itp', 'idp',
    'nad', 'nadh', 'nadp', 'nadph', 'fad', 'fadh2', 'fmn', 'fmnh2', 'q10', 'q10h2',
    'h', 'h2o', 'pi', 'ppi', 'co2', 'hco3', 'coa', 'o2', 'nh4', 'h2o2',
}
DIRECTIONS = {'right': (1.0, 0.0), 'left': (-1.0, 0.0), 'down': (0.0, 1.0), 'up': (0.0, -1.0)}
STEP = 420.0          # distance between consecutive main metabolites
MARKER_GAP = 20.0     # distance from the midmarker to each multimarker
CARBON = re.compile(r'C(?![a-z])(\d*)')


def compartment(bigg_id):
    """Compartment suffix of a BiGG id: 'g6p_c' -> 'c'; empty when there is none."""
    match = COMPARTMENT.match(bigg_id)
    return match.group(2) if match else ''


def fail(message):
    sys.exit(f'new_map: {message}')


def carbons(formula):
    match = CARBON.search(formula or '')
    if not match:
        return 0
    return int(match.group(1) or 1)


class Builder:
    """Collects nodes and reactions and writes them out in the Escher map format."""

    def __init__(self, defs, mets, currency):
        self.defs = defs            # reaction id -> {name, metabolites, reversible}
        self.mets = mets            # bigg id -> {name, formula}
        self.currency = currency
        self.nodes = {}
        self.reactions = {}
        self.by_bigg = {}           # bigg id -> node id of a full-size node (for start_at / end_at)
        self.counter = 0

    def next_id(self):
        self.counter += 1
        return str(self.counter)

    def is_currency(self, bigg_id):
        return universal_id(bigg_id) in self.currency

    def name_of(self, bigg_id):
        name = (self.mets.get(bigg_id) or {}).get('name')
        if not name:
            fail(f'metabolite "{bigg_id}" has no name: it is not in the model, add it under "metabolites" in the spec')
        return name

    def add_metabolite(self, bigg_id, x, y, primary, label_dir):
        """Add a metabolite node. label_dir is the unit vector from the node towards its label."""
        name = self.name_of(bigg_id)
        node_id = self.next_id()
        self.nodes[node_id] = {
            'node_type': 'metabolite', 'x': x, 'y': y, 'bigg_id': bigg_id, 'name': name,
            'label_x': x + label_dir[0] * 60 - len(bigg_id) * 5.5, 'label_y': y + label_dir[1] * 60 + 8,
            'node_is_primary': primary,
        }
        if primary:
            self.by_bigg.setdefault(bigg_id, node_id)
        return node_id

    def add_marker(self, kind, x, y):
        node_id = self.next_id()
        self.nodes[node_id] = {'node_type': kind, 'x': x, 'y': y}
        return node_id

    def add_reaction(self, rid, frame, from_node, to_node, main):
        """Draw one reaction between two existing main nodes.

        frame describes the geometry: points A, M (midmarker), B, the two
        multimarkers, travel tangents, side normals and the bezier helper.
        """
        definition = self.defs[rid]
        coefficients = definition['metabolites']
        main_from, main_to = main
        if main_from not in coefficients or main_to not in coefficients:
            fail(f'{rid}: main metabolites {main} are not both part of the reaction {sorted(coefficients)}')
        if coefficients[main_from] * coefficients[main_to] > 0:
            fail(f'{rid}: main metabolites {main_from} and {main_to} are on the same side of the reaction')

        mid = self.add_marker('midmarker', *frame['M'])
        mm1 = self.add_marker('multimarker', *frame['mm1'])
        mm2 = self.add_marker('multimarker', *frame['mm2'])
        segments = {}

        def segment(a, b, b1=None, b2=None):
            segments[self.next_id()] = {
                'from_node_id': a, 'to_node_id': b,
                'b1': {'x': b1[0], 'y': b1[1]} if b1 else None,
                'b2': {'x': b2[0], 'y': b2[1]} if b2 else None,
            }

        segment(from_node, mm1, *frame['curve_in'])
        segment(mm1, mid)
        segment(mid, mm2)
        segment(mm2, to_node, *frame['curve_out'])

        # Side branches: metabolites on the reactant side fan out behind the first
        # multimarker, those on the product side fan out ahead of the second one.
        # In a transport reaction (main metabolites in different compartments) a
        # side metabolite goes to the end that lies in its own compartment, so the
        # counter-ion of an antiporter is drawn on the correct side of the membrane.
        sign_in = 1 if coefficients[main_from] > 0 else -1
        comp_from, comp_to = compartment(main_from), compartment(main_to)

        def at_start(m, c):
            if comp_from != comp_to and compartment(m) in (comp_from, comp_to):
                return compartment(m) == comp_from
            return (c > 0) == (sign_in > 0)

        total_small = sum(1 for m in coefficients if m not in main and self.is_currency(m))

        for marker, point, tangent, normal, incoming in (
            (mm1, frame['mm1'], frame['t1'], frame['n1'], True),
            (mm2, frame['mm2'], frame['t2'], frame['n2'], False),
        ):
            side = [m for m, c in coefficients.items() if m not in main and at_start(m, c) == incoming]
            small = sorted(m for m in side if self.is_currency(m))
            large = sorted(m for m in side if not self.is_currency(m))
            back = (-tangent[0], -tangent[1]) if incoming else tangent
            placements = []
            # More than two large side metabolites at one end alternate between the two
            # sides of the line, so their arrows do not wrap round (the lumped IMP
            # synthesis takes in Gly, Gln and Asp).
            split_large = len(large) > 2
            for i, bigg_id in enumerate(large):
                j = i // 2 if split_large else i
                side_sign = -frame['large_side'] if split_large and i % 2 else frame['large_side']
                placements.append((bigg_id, True, 240.0, math.radians(42 + 34 * j), side_sign))
            # Up to four small side metabolites fan out on the small side. With more, the fan
            # would wrap round to the other end of the reaction, so they alternate between the
            # two sides of the line instead (nitrogenase releases five cofactors). The two
            # end fans also meet in the middle when together they hold more than six (the
            # lumped IMP synthesis takes in three cofactors and releases four).
            split = len(small) > 4 or total_small > 6
            for i, bigg_id in enumerate(small):
                j = i // 2 if split else i
                side_sign = -frame['small_side'] if split and i % 2 else frame['small_side']
                placements.append((bigg_id, False, 125.0 + 14 * j, math.radians(32 + 26 * j), side_sign))
            for bigg_id, primary, reach, angle, side_sign in placements:
                px = point[0] + reach * (back[0] * math.cos(angle) + normal[0] * side_sign * math.sin(angle))
                py = point[1] + reach * (back[1] * math.cos(angle) + normal[1] * side_sign * math.sin(angle))
                away = (px - point[0], py - point[1])
                length = math.hypot(*away) or 1.0
                node = self.add_metabolite(bigg_id, px, py, primary, (away[0] / length, away[1] / length))
                pull = 0.5 * length
                if incoming:
                    segment(node, marker, (px + tangent[0] * pull, py + tangent[1] * pull),
                            (point[0] - tangent[0] * pull * 0.9, point[1] - tangent[1] * pull * 0.9))
                else:
                    segment(marker, node, (point[0] + tangent[0] * pull * 0.9, point[1] + tangent[1] * pull * 0.9),
                            (px - tangent[0] * pull, py - tangent[1] * pull))

        label = frame['label_dir']
        self.reactions[self.next_id()] = {
            'name': definition['name'], 'bigg_id': rid, 'reversibility': definition['reversible'],
            'label_x': frame['M'][0] + label[0] * 60 - 40, 'label_y': frame['M'][1] + label[1] * 60 + 10,
            'gene_reaction_rule': '', 'genes': [],
            'metabolites': [{'bigg_id': m, 'coefficient': c} for m, c in sorted(coefficients.items())],
            'segments': segments,
        }

    def to_escher(self, name):
        xs = [n['x'] for n in self.nodes.values()]
        ys = [n['y'] for n in self.nodes.values()]
        margin = 300
        header = {
            'map_name': name, 'map_id': re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_'),
            'map_description': 'Generated by tools/new_map.py',
            'homepage': 'https://escher.github.io',
            'schema': 'https://escher.github.io/escher/jsonschema/1-0-0#',
        }
        body = {
            'reactions': self.reactions, 'nodes': self.nodes, 'text_labels': {},
            'canvas': {'x': min(xs) - margin, 'y': min(ys) - margin,
                       'width': max(xs) - min(xs) + 2 * margin, 'height': max(ys) - min(ys) + 2 * margin},
        }
        return [header, body]


def infer_mains(rids, builder, explicit, cyclic, start_at, end_at):
    """Return [(main reactant, main product)] for the reactions of one path."""
    defs = builder.defs
    count = len(rids)

    def candidates(rid):
        return [m for m in defs[rid]['metabolites'] if not builder.is_currency(m)]

    def heaviest(rid, options, what):
        if not options:
            fail(f'{rid}: cannot find the {what}; add "main": {{"{rid}": ["from_id", "to_id"]}} to the spec')
        ranked = sorted(options, key=lambda m: -carbons((builder.mets.get(m) or {}).get('formula')))
        top = carbons((builder.mets.get(ranked[0]) or {}).get('formula'))
        if len(ranked) > 1 and carbons((builder.mets.get(ranked[1]) or {}).get('formula')) == top:
            fail(f'{rid}: the {what} is ambiguous between {ranked[:2]}; '
                 f'add "main": {{"{rid}": ["from_id", "to_id"]}} to the spec')
        return ranked[0]

    # joint[i] is the metabolite that links reaction i to reaction i + 1.
    joint = [None] * count
    links = count if cyclic else count - 1
    for i in range(links):
        a, b = rids[i], rids[(i + 1) % count]
        if a in explicit:
            joint[i] = explicit[a][1]
        elif b in explicit:
            joint[i] = explicit[b][0]
        else:
            shared = [m for m in candidates(a) if m in defs[b]['metabolites']]
            if not shared:
                fail(f'{a} and {b} share no metabolite (other than cofactors); check the order of "reactions" or give "main"')
            joint[i] = shared[0] if len(shared) == 1 else heaviest(a, shared, f'metabolite shared with {b}')

    mains = []
    for i, rid in enumerate(rids):
        if rid in explicit:
            mains.append(tuple(explicit[rid]))
            continue
        coefficients = defs[rid]['metabolites']
        before = joint[i - 1] if (i > 0 or cyclic) else start_at
        after = joint[i] if (i < count - 1 or cyclic) else end_at
        if before is None and after is None:
            before = heaviest(rid, [m for m in candidates(rid) if coefficients[m] < 0], 'main reactant')
        if before is None:
            before = heaviest(rid, [m for m in candidates(rid) if m != after and coefficients[m] * coefficients[after] < 0],
                              'main metabolite at the start of the path')
        if after is None:
            after = heaviest(rid, [m for m in candidates(rid) if m != before and coefficients[m] * coefficients[before] < 0],
                             'main metabolite at the end of the path')
        mains.append((before, after))
    return mains


def line_frames(points, side):
    """Geometry for reactions along straight segments between consecutive points."""
    frames = []
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        length = math.hypot(bx - ax, by - ay)
        u = ((bx - ax) / length, (by - ay) / length)
        normal = (-u[1] * side, u[0] * side)      # the side where full-size side nodes and labels go
        mid = ((ax + bx) / 2, (ay + by) / 2)
        frames.append({
            'M': mid,
            'mm1': (mid[0] - u[0] * MARKER_GAP, mid[1] - u[1] * MARKER_GAP),
            'mm2': (mid[0] + u[0] * MARKER_GAP, mid[1] + u[1] * MARKER_GAP),
            't1': u, 't2': u, 'n1': normal, 'n2': normal,
            'curve_in': (None, None), 'curve_out': (None, None),
            'large_side': 1, 'small_side': -1, 'label_dir': normal,
        })
    return frames


def cycle_frames(center, radius, angles, turn):
    """Geometry for reactions along arcs between consecutive angles (radians)."""
    def at(angle):
        return (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))

    def tangent(angle):
        return (-math.sin(angle) * turn, math.cos(angle) * turn)

    def arc(p, q):
        pull = 4.0 / 3.0 * math.tan(abs(q - p) / 4.0) * radius
        start, end = at(p), at(q)
        tp, tq = tangent(p), tangent(q)
        return ((start[0] + tp[0] * pull, start[1] + tp[1] * pull), (end[0] - tq[0] * pull, end[1] - tq[1] * pull))

    frames = []
    gap = MARKER_GAP / radius * turn
    for a0, a1 in zip(angles, angles[1:]):
        am = (a0 + a1) / 2
        outward = (math.cos(am), math.sin(am))
        frames.append({
            'M': at(am), 'mm1': at(am - gap), 'mm2': at(am + gap),
            't1': tangent(am - gap), 't2': tangent(am + gap),
            'n1': (math.cos(am - gap), math.sin(am - gap)), 'n2': (math.cos(am + gap), math.sin(am + gap)),
            'curve_in': arc(a0, am - gap), 'curve_out': arc(am + gap, a1),
            'large_side': 1, 'small_side': 1, 'label_dir': (-outward[0], -outward[1]),
        })
    return frames


def build_map(spec, builder):
    explicit = spec.get('main', {})
    for index, path in enumerate(spec.get('paths', [])):
        where = f'paths[{index}]'
        rids = path.get('reactions') or []
        if not rids:
            fail(f'{where}: "reactions" is empty')
        for rid in rids:
            if rid not in builder.defs:
                fail(f'{where}: reaction "{rid}" is not in the model; define it under "reactions" in the spec')
        layout = path.get('layout', 'line')
        count = len(rids)

        if layout == 'cycle':
            if count < 2:
                fail(f'{where}: a cycle needs at least 2 reactions')
            start_at = path.get('start_at')
            if start_at and start_at not in builder.by_bigg:
                fail(f'{where}: "{start_at}" is not on the map yet; an anchor must be drawn by an earlier path')
            mains = infer_mains(rids, builder, explicit, True, None, None)
            if start_at and mains[0][0] != start_at:
                fail(f'{where}: start_at is "{start_at}" but the first reaction starts from "{mains[0][0]}"')
            turn = 1 if path.get('clockwise', True) else -1
            radius = float(path.get('radius', STEP / (2 * math.sin(math.pi / count))))
            start = math.radians(path.get('start_angle', 180))
            if start_at:
                # Place the circle so that the existing node lies on it at start_angle.
                anchor = builder.nodes[builder.by_bigg[start_at]]
                center = [anchor['x'] - radius * math.cos(start), anchor['y'] - radius * math.sin(start)]
            else:
                center = path.get('center', [0, 0])
            angles = [start + turn * 2 * math.pi * i / count for i in range(count + 1)]
            frames = cycle_frames(center, radius, angles, turn)
            node_ids = []
            for i in range(count):
                if i == 0 and start_at:
                    node_ids.append(builder.by_bigg[start_at])
                    continue
                x = center[0] + radius * math.cos(angles[i])
                y = center[1] + radius * math.sin(angles[i])
                node_ids.append(builder.add_metabolite(mains[i][0], x, y, True, (math.cos(angles[i]), math.sin(angles[i]))))
            node_ids.append(node_ids[0])
        elif layout == 'line':
            start_at, end_at = path.get('start_at'), path.get('end_at')
            for anchor in (start_at, end_at):
                if anchor and anchor not in builder.by_bigg:
                    fail(f'{where}: "{anchor}" is not on the map yet; an anchor must be drawn by an earlier path')
            mains = infer_mains(rids, builder, explicit, False, start_at, end_at)
            if start_at and mains[0][0] != start_at:
                fail(f'{where}: start_at is "{start_at}" but the first reaction starts from "{mains[0][0]}"')
            if end_at and mains[-1][1] != end_at:
                fail(f'{where}: end_at is "{end_at}" but the last reaction ends in "{mains[-1][1]}"')
            if path.get('direction', 'right') not in DIRECTIONS:
                fail(f'{where}: direction must be one of {sorted(DIRECTIONS)}')
            u = DIRECTIONS[path.get('direction', 'right')]
            step = float(path.get('step', STEP))
            if start_at:
                origin = builder.nodes[builder.by_bigg[start_at]]
                first = (origin['x'], origin['y'])
            elif end_at:
                origin = builder.nodes[builder.by_bigg[end_at]]
                first = (origin['x'] - u[0] * step * count, origin['y'] - u[1] * step * count)
            elif 'start' in path:
                first = tuple(path['start'])
            else:
                fail(f'{where}: give "start": [x, y], "start_at" or "end_at"')
            points = [(first[0] + u[0] * step * i, first[1] + u[1] * step * i) for i in range(count + 1)]
            side = -1 if path.get('side', 'right') == 'left' else 1
            frames = line_frames(points, side)
            label_dir = (-u[1] * side, u[0] * side)
            node_ids = []
            for i in range(count + 1):
                bigg_id = mains[i][0] if i < count else mains[-1][1]
                if i == 0 and start_at:
                    node_ids.append(builder.by_bigg[start_at])
                elif i == count and end_at:
                    node_ids.append(builder.by_bigg[end_at])
                else:
                    node_ids.append(builder.add_metabolite(bigg_id, points[i][0], points[i][1], True, label_dir))
        else:
            fail(f'{where}: layout must be "line" or "cycle"')

        for i, rid in enumerate(rids):
            previous = i - 1 if i > 0 else (count - 1 if layout == 'cycle' else None)
            if previous is not None and mains[i][0] != mains[previous][1]:
                fail(f'{where}: {rids[previous]} ends in "{mains[previous][1]}" but {rid} starts from "{mains[i][0]}"')
            builder.add_reaction(rid, frames[i], node_ids[i], node_ids[i + 1], mains[i])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('spec', type=Path)
    parser.add_argument('--stage', type=int, default=None, help='default stage for new annotation stubs')
    parser.add_argument('--pathway', default='', help='default pathway id for new annotation stubs')
    parser.add_argument('--dry-run', action='store_true', help='build the map in memory and report, write nothing')
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding='utf-8'))
    module = spec.get('module') or fail('"module" is missing from the spec')

    defs, mets = {}, {}
    if spec.get('model'):
        # A bare id ("recon1", "iRC1080") is fetched and cached; anything else is a path to a model file.
        if '/' in spec['model'] or spec['model'].endswith('.json'):
            model_file = (ROOT / spec['model']) if not Path(spec['model']).is_absolute() else Path(spec['model'])
            if not model_file.exists():
                fail(f'model file {model_file} not found')
        else:
            model_file = model_path(spec['model'])
        model = json.loads(model_file.read_text(encoding='utf-8'))
        for reaction in model.get('reactions', []):
            defs[reaction['id']] = {
                'name': reaction.get('name') or reaction['id'],
                'metabolites': dict(reaction['metabolites']),
                'reversible': reaction.get('lower_bound', 0) < 0,
            }
        for met in model.get('metabolites', []):
            mets[met['id']] = {'name': met.get('name', ''), 'formula': met.get('formula', '')}
    for rid, custom in spec.get('reactions', {}).items():
        if not custom.get('metabolites'):
            fail(f'reactions.{rid}: "metabolites" is missing')
        defs[rid] = {
            'name': custom.get('name', rid),
            'metabolites': {m: float(c) for m, c in custom['metabolites'].items()},
            'reversible': bool(custom.get('reversible', False)),
        }
    for bigg_id, custom in spec.get('metabolites', {}).items():
        mets[bigg_id] = {'name': custom.get('name', ''), 'formula': custom.get('formula', '')}
    for rid, value in spec.get('reversible', {}).items():
        if rid not in defs:
            fail(f'reversible.{rid}: unknown reaction')
        defs[rid] = {**defs[rid], 'reversible': bool(value)}

    known = load(DATA / 'metabolites.json', {})
    currency = CURRENCY | {uid for uid, entry in known.items() if entry.get('currency')}
    # Names and formulas already recorded in the project fill gaps left by the model.
    for rid in {r for path in spec.get('paths', []) for r in path.get('reactions', [])}:
        for bigg_id in (defs.get(rid) or {}).get('metabolites', {}):
            entry = known.get(universal_id(bigg_id))
            if entry and not (mets.get(bigg_id) or {}).get('name'):
                mets[bigg_id] = {'name': entry.get('en', ''), 'formula': entry.get('formula', '')}

    builder = Builder(defs, mets, currency)
    build_map(spec, builder)
    raw = builder.to_escher(spec.get('name', module))
    print(f'{module}: {len(builder.reactions)} reactions, '
          f'{sum(1 for n in builder.nodes.values() if n["node_type"] == "metabolite")} metabolite nodes')
    if args.dry_run:
        return 0
    source = spec.get('source') or f'Generated by tools/new_map.py from {args.spec.name}' + (
        f'; stoichiometry from the {Path(spec["model"]).name} model' if spec.get('model') else '')
    register(raw, module, mets, args.pathway, args.stage, spec.get('dx'), spec.get('dy'), source)
    return 0


if __name__ == '__main__':
    sys.exit(main())
