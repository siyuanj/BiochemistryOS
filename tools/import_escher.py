#!/usr/bin/env python3
"""Import an Escher map as one module of the network.

The map file stays a valid Escher map, so it can be re-opened and edited in
Escher Builder (https://escher.github.io) and saved back over the same file.

Usage:
    python3 tools/import_escher.py MAP.json --module ID
        [--model MODEL.json] [--pathway PATHWAY_ID] [--stage N]
        [--dx 0 --dy 0] [--source "where the map came from"]

What it does:
    1. copies MAP.json to data/maps/ID.escher.json
    2. registers the module in data/meta.json (keeps an existing entry)
    3. adds stub annotations for new reactions to data/reactions/ID.json
    4. adds new metabolites to data/metabolites.json
       (English name from the map, formula from MODEL.json when given)

Stubs are marked "todo": true. Fill them in, then run tools/build.py.
Existing annotations and metabolite entries are never overwritten, so the
command can be repeated after the map has been edited.

To build a map from a list of reactions instead of drawing it, see tools/new_map.py.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
COMPARTMENT = re.compile(r'^(.*)_([a-z])$')


def universal_id(bigg_id: str) -> str:
    """Strip the compartment suffix: 'g6p_c' -> 'g6p', 'lac__L_m' -> 'lac__L'."""
    match = COMPARTMENT.match(bigg_id)
    return match.group(1) if match else bigg_id


def load(path: Path, default):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def register(raw, module, model_mets=None, pathway='', stage=None, dx=None, dy=None, source=''):
    """Store an Escher map as a module and add stubs for what is new in it.

    raw         the Escher map, [header, body]
    model_mets  {bigg_id: {"name": ..., "formula": ...}} for names and formulas
    dx, dy      offset of the module on the big map; None keeps an existing value
    Returns (number of reactions on the map, new reaction stubs, new metabolites).
    """
    if not re.fullmatch(r'[a-z][a-z0-9_]*', module):
        sys.exit('module id must be lowercase letters, digits and underscores')
    if not (isinstance(raw, list) and len(raw) == 2 and 'reactions' in raw[1] and 'nodes' in raw[1]):
        sys.exit('not an Escher map: expected [header, {reactions, nodes, ...}]')
    header, body = raw
    model_mets = model_mets or {}

    map_rel = f'maps/{module}.escher.json'
    dump(DATA / map_rel, raw)

    meta = load(DATA / 'meta.json', {'modules': []})
    modules = meta.setdefault('modules', [])
    entry = next((m for m in modules if m['id'] == module), None)
    if entry is None:
        entry = {'id': module, 'file': map_rel, 'dx': 0.0, 'dy': 0.0, 'source': header.get('map_name', '')}
        modules.append(entry)
    if dx is not None:
        entry['dx'] = dx
    if dy is not None:
        entry['dy'] = dy
    if source:
        entry['source'] = source
    dump(DATA / 'meta.json', meta)

    # Annotations may live in any file under data/reactions/.
    annotated = set()
    for path in sorted((DATA / 'reactions').glob('*.json')):
        annotated.update(load(path, {}).keys())

    rx_path = DATA / 'reactions' / f'{module}.json'
    rx_file = load(rx_path, {})
    new_rx = 0
    for reaction in body['reactions'].values():
        rid = reaction['bigg_id']
        if rid in annotated or rid in rx_file:
            continue
        rx_file[rid] = {
            'todo': True,
            'enzyme': {'en': reaction.get('name', rid), 'zh': '', 'short': ''},
            'ec': '',
            'pathway': pathway,
            'stage': stage,
            'key': False,
            'regulation': [],
            'ref': [],
        }
        new_rx += 1
    # Rewrite only when something was added, and keep the order the authors chose;
    # a brand-new file is sorted, later stubs go at the end.
    if new_rx:
        dump(rx_path, rx_file if rx_path.exists() else dict(sorted(rx_file.items())))

    met_path = DATA / 'metabolites.json'
    mets = load(met_path, {})
    names = {n['bigg_id']: n.get('name', '') for n in body['nodes'].values() if n.get('node_type') == 'metabolite'}
    new_met = 0
    for reaction in body['reactions'].values():
        for part in reaction['metabolites']:
            bigg_id = part['bigg_id']
            uid = universal_id(bigg_id)
            if uid in mets:
                continue
            from_model = model_mets.get(bigg_id, {})
            mets[uid] = {
                'en': names.get(bigg_id) or from_model.get('name', uid),
                'zh': '',
                'label': '',
                'formula': from_model.get('formula', ''),
            }
            new_met += 1
    if new_met:
        dump(met_path, dict(sorted(mets.items())))

    print(f'module {module}: {len(body["reactions"])} reactions on the map')
    print(f'  new reaction stubs: {new_rx} -> {rx_path.relative_to(ROOT)}')
    print(f'  new metabolites:    {new_met} -> {met_path.relative_to(ROOT)}')
    print(f'next: fill in the stubs, then run  python3 tools/build.py --require-complete {module}')
    return len(body['reactions']), new_rx, new_met


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('map', type=Path)
    parser.add_argument('--module', required=True, help='module id, e.g. beta_oxidation')
    parser.add_argument('--model', type=Path, help='BiGG/COBRA model JSON for names and formulas')
    parser.add_argument('--pathway', default='', help='default pathway id for new stubs')
    parser.add_argument('--stage', type=int, default=None, help='default stage for new stubs')
    parser.add_argument('--dx', type=float, default=None, help='x offset of the module on the big map')
    parser.add_argument('--dy', type=float, default=None, help='y offset of the module on the big map')
    parser.add_argument('--source', default='', help='attribution of the map')
    args = parser.parse_args()

    raw = json.loads(args.map.read_text(encoding='utf-8'))
    model_mets = {}
    if args.model:
        model = json.loads(args.model.read_text(encoding='utf-8'))
        model_mets = {m['id']: m for m in model.get('metabolites', [])}
    register(raw, args.module, model_mets, args.pathway, args.stage, args.dx, args.dy, args.source)
    return 0


if __name__ == '__main__':
    sys.exit(main())
