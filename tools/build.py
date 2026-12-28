#!/usr/bin/env python3
"""Validate data/ and bundle it for the web page.

Usage:
    python3 tools/build.py                      validate, write web/data.js
    python3 tools/build.py --check              validate only (used by CI)
    python3 tools/build.py --single             also write dist/metabolic-network.html
    python3 tools/build.py --require-complete MODULE [MODULE ...]
                                                incomplete annotations in these modules
                                                become errors ("all" = every module)

Exit code 0 means no errors. Warnings (incomplete annotations, naming hints)
never fail the build unless --require-complete asks for it.

Only the Python standard library is used.
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import cells
import extras
import ledger
import protein_shapes
import roots
import structures
import changes
import tissues
import tracing

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
WEB = ROOT / 'web'
DIST = ROOT / 'dist'
EXTRAS = ROOT / 'extras'

COMPARTMENT = re.compile(r'^(.*)_([a-z])$')
ELEMENT = re.compile(r'([A-Z][a-z]?)(\d*)')
EC_NUMBER = re.compile(r'^\d+\.\d+\.\d+\.(\d+|-)$')
REF_FIGURE = re.compile(r'^(Fig\.|Table|Box) \d{1,2}-\d{1,2}$')
REF_PAGE = re.compile(r'^p\. \d{1,4}(-\d{1,4})?$')
REF_FREE = re.compile(r'^(Slides|Reading): .+')

EFFECTS = {'activate', 'inhibit'}
MODES = {'allosteric', 'competitive', 'covalent', 'hormonal', 'transcriptional', 'product', 'substrate', 'sequestration'}
CASE_EFFECTS = {'up', 'down', 'block'}
# lumped: several enzymes drawn as one step; spontaneous: a non-enzymatic step (no EC number)
KINDS = {None, 'transport', 'exchange', 'lumped', 'spontaneous'}

NUCLEOTIDES = {'atp', 'adp', 'amp', 'gtp', 'gdp', 'gmp', 'utp', 'udp', 'ctp', 'cdp', 'itp', 'idp'}
REDOX = {'nad', 'nadh', 'nadp', 'nadph', 'fad', 'fadh2', 'fmn', 'fmnh2', 'q10', 'q10h2', 'o2'}
PROTON_WATER = {'h', 'h2o'}


def universal_id(bigg_id):
    """Strip the compartment suffix: 'g6p_c' -> 'g6p'."""
    match = COMPARTMENT.match(bigg_id)
    return match.group(1) if match else bigg_id


def compartment_of(bigg_id):
    match = COMPARTMENT.match(bigg_id)
    return match.group(2) if match else ''


def parse_formula(formula):
    counts = defaultdict(int)
    for element, number in ELEMENT.findall(formula or ''):
        counts[element] += int(number) if number else 1
    return counts


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, where, message):
        self.errors.append(f'{where}: {message}')

    def warn(self, where, message):
        self.warnings.append(f'{where}: {message}')


def read_json(path, report):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        report.error(str(path.relative_to(ROOT)), 'file is missing')
    except json.JSONDecodeError as exc:
        report.error(str(path.relative_to(ROOT)), f'invalid JSON ({exc})')
    return None


def check_refs(refs, figures, where, report):
    if not isinstance(refs, list):
        report.error(where, '"ref" must be a list of strings')
        return
    for ref in refs:
        if not isinstance(ref, str):
            report.error(where, f'reference {ref!r} is not a string')
        elif REF_FIGURE.match(ref):
            if ref not in figures:
                report.error(where, f'reference "{ref}" does not exist in the textbook index')
        elif not (REF_PAGE.match(ref) or REF_FREE.match(ref)):
            report.error(where, f'reference "{ref}" has an unknown form; use "Fig. 14-2", "Table 14-2", '
                                f'"Box 14-1", "p. 602-606", "Slides: ..." or "Reading: ..."')


def check_text(obj, where, report, required=True):
    """Bilingual text: {"zh": ..., "en": ...}."""
    if not isinstance(obj, dict) or not all(isinstance(obj.get(k), str) for k in ('zh', 'en')):
        report.error(where, 'expected {"zh": "...", "en": "..."}')
        return
    if required and not (obj['zh'].strip() and obj['en'].strip()):
        report.error(where, 'both zh and en text are required')


def load_everything(report):
    meta = read_json(DATA / 'meta.json', report) or {}
    metabolites = read_json(DATA / 'metabolites.json', report) or {}
    stages = read_json(DATA / 'stages.json', report) or []
    cases = read_json(DATA / 'cases.json', report) or []
    coverage = read_json(DATA / 'coverage.json', report) or {'items': []}
    figures = (read_json(DATA / 'textbook_figures.json', report) or {}).get('entries', {})

    annotations = {}
    annotation_file = {}
    for path in sorted((DATA / 'reactions').glob('*.json')):
        content = read_json(path, report) or {}
        for rid, entry in content.items():
            if rid in annotations:
                report.error(f'reactions/{path.name}', f'{rid} is already annotated in {annotation_file[rid]}')
                continue
            annotations[rid] = entry
            annotation_file[rid] = f'reactions/{path.name}'

    maps = {}
    for module in meta.get('modules', []):
        raw = read_json(DATA / module['file'], report)
        if raw is None:
            continue
        if not (isinstance(raw, list) and len(raw) == 2 and 'reactions' in raw[1] and 'nodes' in raw[1]):
            report.error(module['file'], 'not an Escher map: expected [header, {reactions, nodes, ...}]')
            continue
        maps[module['id']] = raw[1]
    return meta, metabolites, stages, cases, coverage, figures, annotations, annotation_file, maps


def check_reaction_annotation(rid, entry, where, ctx, report):
    """Return a list of reasons why the annotation is incomplete (empty = complete)."""
    pathways, stage_ids, figures = ctx
    kind = entry.get('kind')
    if kind not in KINDS:
        report.error(where, f'kind must be one of transport, exchange, lumped, spontaneous or absent, got {kind!r}')
    incomplete = []
    if entry.get('todo'):
        incomplete.append('still marked "todo"')
    enzyme = entry.get('enzyme') or {}
    if not str(enzyme.get('en', '')).strip():
        incomplete.append('enzyme.en is empty')
    if not str(enzyme.get('zh', '')).strip():
        incomplete.append('enzyme.zh is empty')
    if entry.get('pathway') not in pathways:
        if entry.get('pathway'):
            report.error(where, f'unknown pathway "{entry.get("pathway")}" (see data/meta.json)')
        else:
            incomplete.append('pathway is empty')
    if entry.get('stage') is None:
        incomplete.append('stage is empty')
    elif entry.get('stage') not in stage_ids:
        report.error(where, f'unknown stage {entry.get("stage")!r} (see data/stages.json)')
    ec = entry.get('ec', '')
    if ec and not EC_NUMBER.match(ec):
        report.error(where, f'EC number "{ec}" is malformed')
    if kind is None and not ec:
        incomplete.append('ec is empty')
    if kind in (None, 'lumped', 'spontaneous') and not entry.get('ref'):
        incomplete.append('ref is empty')
    check_refs(entry.get('ref', []), figures, where, report)
    for i, item in enumerate(entry.get('regulation', [])):
        spot = f'{where} regulation[{i}]'
        if not str(item.get('effector', '')).strip():
            report.error(spot, 'effector is empty')
        if item.get('effect') not in EFFECTS:
            report.error(spot, f'effect must be one of {sorted(EFFECTS)}')
        if item.get('mode') not in MODES:
            report.error(spot, f'mode must be one of {sorted(MODES)}')
        if 'note' in item:
            check_text(item['note'], f'{spot} note', report, required=False)
    if 'note' in entry:
        check_text(entry['note'], f'{where} note', report, required=False)
    return incomplete


def naming_hints(rid, entry, participants, metabolites, report):
    """Cheap sanity checks tying the enzyme name to the reaction equation."""
    if entry.get('kind') is not None:
        return
    name = str((entry.get('enzyme') or {}).get('en', '')).lower()
    ids = {universal_id(p['bigg_id']) for p in participants}
    where = f'{rid} ({name})'
    if 'kinase' in name and not ids & NUCLEOTIDES:
        report.warn(where, 'a kinase without a nucleotide (ATP/ADP, GTP/GDP ...) in the equation')
    if 'dehydrogenase' in name and not ids & REDOX:
        report.warn(where, 'a dehydrogenase without NAD(P)/FAD in the equation')
    if 'carboxylase' in name and 'decarboxylase' not in name and not ids & {'co2', 'hco3'}:
        report.warn(where, 'a carboxylase without CO2/HCO3 in the equation')
    if 'synthetase' in name and not ids & NUCLEOTIDES:
        report.warn(where, 'a synthetase without a nucleoside triphosphate in the equation')
    if any(word in name for word in ('isomerase', 'mutase', 'epimerase')):
        main = [p for p in participants
                if universal_id(p['bigg_id']) not in PROTON_WATER
                and not metabolites.get(universal_id(p['bigg_id']), {}).get('currency')]
        left = sum(1 for p in main if p['coefficient'] < 0)
        right = sum(1 for p in main if p['coefficient'] > 0)
        if (left, right) != (1, 1):
            report.warn(where, f'an isomerase/mutase/epimerase should be 1 substrate -> 1 product, found {left} -> {right}')


def mass_balance(rid, participants, metabolites, report):
    """Return True if checked and balanced, False if unbalanced, None if not checkable."""
    if len(participants) < 2:
        return None
    total = defaultdict(float)
    for part in participants:
        formula = metabolites.get(universal_id(part['bigg_id']), {}).get('formula', '')
        if not formula:
            return None
        counts = parse_formula(formula)
        if any(el in counts for el in ('R', 'X')):
            return None
        for element, n in counts.items():
            total[element] += part['coefficient'] * n
    off = {el: v for el, v in total.items() if abs(v) > 1e-6}
    if off:
        detail = ', '.join(f'{el}{v:+g}' for el, v in sorted(off.items()))
        report.error(rid, f'equation is not mass-balanced ({detail}); check the map or the formulas')
        return False
    return True


def check_case_effects(effects, where, equation, used_metabolites, report):
    """Check a case's (or a case step's) {"reactions": {rid: effect}, "metabolites": {uid: effect}}."""
    if not isinstance(effects, dict) or set(effects) - {'reactions', 'metabolites'}:
        report.error(where, '"effects" must be an object with "reactions" and/or "metabolites"')
        return
    for rid, effect in effects.get('reactions', {}).items():
        if rid not in equation:
            report.error(where, f'reaction "{rid}" is not on any map')
        if effect not in CASE_EFFECTS:
            report.error(where, f'effect of {rid} must be one of {sorted(CASE_EFFECTS)}')
    for uid, effect in effects.get('metabolites', {}).items():
        if uid not in used_metabolites:
            report.error(where, f'metabolite "{uid}" is not on any map')
        if effect not in {'up', 'down'}:
            report.error(where, f'effect of {uid} must be "up" or "down"')


def validate(args, report):
    (meta, metabolites, stages, cases, coverage, figures,
     annotations, annotation_file, maps) = load_everything(report)

    pathways = {p['id'] for p in meta.get('pathways', [])}
    stage_ids = {s.get('id') for s in stages}
    ctx = (pathways, stage_ids, figures)

    # ---- maps: stoichiometry, consistency, metabolite registry ----
    equation = {}            # rid -> participants
    reversible = {}          # rid -> bool
    reaction_modules = defaultdict(list)
    used_metabolites = set()
    for module_id, body in maps.items():
        for reaction in body['reactions'].values():
            rid = reaction['bigg_id']
            participants = sorted(reaction['metabolites'], key=lambda p: p['bigg_id'])
            reaction_modules[rid].append(module_id)
            reversible[rid] = bool(reaction.get('reversibility'))
            if rid in equation:
                if equation[rid] != participants:
                    report.error(rid, f'stoichiometry differs between modules {reaction_modules[rid]}')
            else:
                equation[rid] = participants
            for part in participants:
                uid = universal_id(part['bigg_id'])
                used_metabolites.add(uid)
                if uid not in metabolites:
                    report.error(f'maps/{module_id}', f'metabolite "{uid}" (in {rid}) is missing from data/metabolites.json; '
                                                      f'run tools/import_escher.py')

    # ---- module placement: maps must not sit on top of each other ----
    boxes = {}
    for module in meta.get('modules', []):
        body = maps.get(module['id'])
        if not body or not body['nodes']:
            continue
        xs = [n['x'] + (module.get('dx') or 0) for n in body['nodes'].values()]
        ys = [n['y'] + (module.get('dy') or 0) for n in body['nodes'].values()]
        boxes[module['id']] = (min(xs), min(ys), max(xs), max(ys))
    names = sorted(boxes)
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            a, c = boxes[first], boxes[second]
            if a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]:
                report.error('meta.json modules', f'module "{first}" overlaps module "{second}" on the map; '
                                                  f'move one of them with "dx"/"dy" (see CONTRIBUTING.md for free slots)')

    # ---- metabolites ----
    incomplete_mets = []
    for uid, entry in metabolites.items():
        for field in ('label', 'en', 'zh'):
            if not str(entry.get(field, '')).strip():
                incomplete_mets.append(f'{uid}: {field} is empty')
    for line in incomplete_mets:
        report.warn('metabolites.json', line)
    # Structural formulas: the drawn SMILES must give exactly the (charged) formula shown beside it.
    n_structures = 0
    for uid, entry in sorted(metabolites.items()):
        if entry.get('smiles'):
            n_structures += 1
            reason = structures.compare(entry['smiles'], entry.get('formula', ''))
            if reason:
                report.error(f'metabolites.json {uid}', f'{reason}; fix "smiles" or pin another "chebi" '
                                                        f'(python3 tools/structures.py fetch {uid})')
            if not re.fullmatch(r'CHEBI:\d+', str(entry.get('chebi', ''))):
                report.error(f'metabolites.json {uid}', '"smiles" needs its source, e.g. "chebi": "CHEBI:15361"')
            if entry.get('smiles_source', 'manual') != 'manual':
                report.error(f'metabolites.json {uid}', '"smiles_source" can only be "manual"')
            if entry.get('smiles_source') == 'manual' and not entry.get('smiles_note'):
                report.error(f'metabolites.json {uid}', 'a hand-written SMILES needs "smiles_note" saying how it was made')
            if 'smiles_note' in entry:
                check_text(entry['smiles_note'], f'metabolites.json {uid} smiles_note', report)
            short = structures.coa_short(entry['smiles'])
            if short:
                reason = structures.check_coa_short(short, entry.get('formula', ''),
                                                    metabolites.get('coa', {}).get('formula', ''))
                if reason:
                    report.error(f'metabolites.json {uid}', f'acyl-CoA short form: {reason}')
        elif entry.get('structure_note'):
            check_text(entry['structure_note'], f'metabolites.json {uid} structure_note', report)
        elif uid in used_metabolites:
            report.warn('metabolites.json', f'{uid}: no structure; run python3 tools/structures.py fetch {uid} '
                                            f'or explain with "structure_note"')

    # Atoms that change in each reaction, highlighted in the structural equation (tools/changes.py).
    reaction_changes, failures = changes.network_marks(
        equation, metabolites, {rid: (annotations.get(rid) or {}).get('kind') for rid in equation},
        ROOT / '.cache' / 'changes.json')
    for rid, message in failures:
        report.warn(rid, f'could not work out which atoms change ({message}); its structures are drawn unmarked')

    # ---- reaction annotations ----
    incomplete = defaultdict(list)   # module -> [(rid, reasons)]
    balance = {'ok': 0, 'unchecked': 0}
    for rid, participants in equation.items():
        entry = annotations.get(rid)
        modules = reaction_modules[rid]
        if entry is None:
            for m in modules:
                incomplete[m].append((rid, ['no annotation at all']))
            continue
        where = f'{annotation_file[rid]} {rid}'
        reasons = check_reaction_annotation(rid, entry, where, ctx, report)
        if reasons and not entry.get('hidden'):
            for m in modules:
                incomplete[m].append((rid, reasons))
        naming_hints(rid, entry, participants, metabolites, report)
        if entry.get('kind') != 'exchange':
            result = mass_balance(rid, participants, metabolites, report)
            balance['ok' if result else 'unchecked'] += 1 if result is not False else 0
    for rid in annotations:
        if rid not in equation:
            report.warn(annotation_file[rid], f'{rid} is annotated but not drawn on any map')

    required = set(maps) if 'all' in args.require_complete else set(args.require_complete)
    for unknown in required - set(maps):
        report.error('--require-complete', f'unknown module "{unknown}"')
    for module_id, items in incomplete.items():
        for rid, reasons in items:
            message = f'{rid} incomplete: ' + '; '.join(reasons)
            if module_id in required:
                report.error(f'module {module_id}', message)
            else:
                report.warn(f'module {module_id}', message)

    # ---- stages ----
    for stage in stages:
        where = f'stages.json stage {stage.get("id")}'
        for field in ('title', 'need', 'adds', 'connects', 'conflict', 'resolution'):
            check_text(stage.get(field), f'{where} {field}', report)
        for hub in stage.get('hubs', []):
            if hub not in metabolites:
                report.error(where, f'hub "{hub}" is not in data/metabolites.json')
        check_refs(stage.get('ref', []), figures, where, report)
    if sorted(stage_ids) != list(range(len(stages))):
        report.error('stages.json', 'stage ids must be 0, 1, 2, ... without gaps')

    # ---- cases ----
    seen_cases = set()
    for case in cases:
        where = f'cases.json {case.get("id")}'
        if case.get('id') in seen_cases:
            report.error(where, 'duplicate case id')
        seen_cases.add(case.get('id'))
        if case.get('status') not in {'ready', 'todo'}:
            report.error(where, 'status must be "ready" or "todo"')
        check_text(case.get('title'), f'{where} title', report)
        check_refs(case.get('ref', []), figures, where, report)
        if case.get('status') != 'ready':
            continue
        check_text(case.get('summary'), f'{where} summary', report)
        check_case_effects(case.get('effects', {}), where, equation, used_metabolites, report)
        if not case.get('steps'):
            report.error(where, 'a ready case needs at least one step')
        for i, step in enumerate(case.get('steps', [])):
            spot = f'{where} step {i + 1}'
            check_text(step.get('text'), f'{spot} text', report)
            check_refs(step.get('ref', []), figures, spot, report)
            # A case told in phases gives a step its own effects; the map shows them for that step.
            if 'effects' in step:
                check_case_effects(step['effects'], spot, equation, used_metabolites, report)
            focus = step.get('focus', {})
            for rid in focus.get('reactions', []):
                if rid not in equation:
                    report.error(spot, f'reaction "{rid}" is not on any map')
            for uid in focus.get('metabolites', []):
                if uid not in used_metabolites:
                    report.error(spot, f'metabolite "{uid}" is not on any map')

    # ---- coverage of the teacher's keywords and of the group's pathway checklist ----
    complete_reactions = {rid for rid in equation
                          if rid in annotations and not any(rid == r for items in incomplete.values() for r, _ in items)}
    for where, items in (('coverage.json items', coverage.get('items', [])),
                         ('coverage.json pathways', coverage.get('pathways', []))):
        for index, item in enumerate(items):
            needs = item.get('needs', {})
            missing = []
            for rid in needs.get('reactions', []):
                if rid not in complete_reactions:
                    missing.append(f'reaction {rid}')
            for uid in needs.get('metabolites', []):
                if uid not in used_metabolites:
                    missing.append(f'metabolite {uid}')
            for rid in needs.get('regulated', []):
                if not (rid in complete_reactions and annotations[rid].get('regulation')):
                    missing.append(f'regulation of {rid}')
            has_needs = any(needs.get(k) for k in ('reactions', 'metabolites', 'regulated'))
            if item.get('draw') is False:
                # Mentioned in the slides only; the map does not plan to draw it.
                if has_needs:
                    report.error(f'{where}[{index}]', '"draw": false items must not list needs')
                item['status'] = 'text'
            elif not has_needs:
                item['status'] = 'manual'
            else:
                item['status'] = 'pending' if missing else 'covered'
            item['missing'] = missing

    # ---- isotope tracing: atom maps and textbook presets ----
    tracing_data = read_json(DATA / 'tracing.json', report) or {}
    net = tracing.validate(tracing_data, equation, reversible, metabolites, report, check_text, check_refs, figures)
    n_presets = n_expect = 0
    tracing_bundle = None
    if net is not None:
        n_presets, n_expect = tracing.check_presets(net, tracing_data, report, check_text, check_refs, figures)
        tracing_bundle = tracing.compile_for_web(net, tracing_data)

    # ---- word roots and affixes in metabolite and enzyme names ----
    roots_data = read_json(DATA / 'roots.json', report) or {}
    dictionary = roots.validate(roots_data, report, check_text, check_refs, figures)
    roots_bundle = None
    roots_stats = {'roots_morphemes': 0, 'roots_used': 0, 'roots_terms': 0, 'roots_words': 0,
                   'roots_covered': 0, 'roots_with_ref': 0, 'roots_notes': 0}
    if dictionary is not None:
        names = roots.collect_names(annotations, metabolites, equation.keys(), used_metabolites)
        roots_bundle, roots_stats, missing, unused = roots.compile_for_web(dictionary, roots_data, names)
        for word, count in missing.most_common():
            report.warn('data/roots.json', f'"{word}" ({count}x in names) is not fully split; add its morphemes '
                                           f'or list it under "plain"')
        if unused:
            report.warn('data/roots.json', f'morphemes not used by any name: {", ".join(unused)}')

    # ---- net equations and ATP bookkeeping computed from the network ----
    ledgers_data = read_json(DATA / 'ledgers.json', report) or {}
    ledger_routes = ledger.validate(ledgers_data, equation, reversible, metabolites, stages, report,
                                    check_text, check_refs, figures)
    ledger_bundle = {'about': ledgers_data.get('about'), 'routes': ledger_routes} if ledger_routes else None

    # ---- tissue profiles marked on the reactions ----
    tissues_data = read_json(DATA / 'tissues.json', report) or {}
    tissue_list = tissues.validate(tissues_data, equation, {rid: a.get('pathway') for rid, a in annotations.items()},
                                   pathways, {c['id'] for c in meta.get('compartments', [])}, report,
                                   check_text, check_refs, figures)
    tissue_bundle = {'about': tissues_data.get('about'), 'tissues': tissue_list} if tissue_list else None

    # ---- cell view: reactions written into the compartments of drawn cells ----
    cells_data = read_json(DATA / 'cells.json', report) or {}
    cell_bundle = cells.validate(cells_data, equation, {rid: a.get('pathway') for rid, a in annotations.items()},
                                 {rid for rid, a in annotations.items() if a.get('kind') == 'exchange' or a.get('hidden')},
                                 [p['id'] for p in meta.get('pathways', [])],
                                 [c['id'] for c in meta.get('compartments', [])], {t['id'] for t in tissue_list},
                                 report, check_text, check_refs, figures)

    # ---- membrane proteins outlined from their PDB structures ----
    protein_bundle = protein_shapes.validate(read_json(DATA / 'proteins.json', report) or {}, equation, report, check_text)

    # ---- standalone pages under extras/ ----
    extra_list = extras.validate(EXTRAS, {c.get('id') for c in cases}, report, check_text)

    # ---- peer / alumni classmate works directory ----
    peers_bundle = None
    peers_path = DATA / 'peers.json'
    if peers_path.exists():
        peers_raw = read_json(peers_path, report) or {}
        if isinstance(peers_raw, dict):
            check_text(peers_raw.get('about'), 'peers.json about', report)
            check_text(peers_raw.get('disclaimer'), 'peers.json disclaimer', report)
            for i, item in enumerate(peers_raw.get('timeline') or []):
                where = f'peers.json timeline[{i}]'
                if not isinstance(item, dict) or not item.get('year'):
                    report.error(where, 'needs year, title and note')
                else:
                    check_text(item.get('title'), f'{where} title', report)
                    check_text(item.get('note'), f'{where} note', report)
            seen_peers = set()
            for i, work in enumerate(peers_raw.get('works') or []):
                where = f'peers.json works[{i}]'
                wid = work.get('id') if isinstance(work, dict) else None
                if not isinstance(wid, str) or not wid or wid in seen_peers:
                    report.error(where, 'needs a unique "id"')
                    continue
                seen_peers.add(wid)
                if not isinstance(work.get('year'), int):
                    report.error(where, 'needs integer "year"')
                if not isinstance(work.get('repo'), str) or '/' not in work['repo']:
                    report.error(where, 'needs "owner/repo"')
                if not isinstance(work.get('repo_url'), str) or not work['repo_url'].startswith('https://'):
                    report.error(where, 'needs https "repo_url"')
                web_url = work.get('web_url') or ''
                if web_url and not web_url.startswith('https://'):
                    report.error(where, '"web_url" must start with https:// or be empty')
                check_text(work.get('summary'), f'{where} summary', report)
                if work.get('notice'):
                    check_text(work['notice'], f'{where} notice', report)
            peers_bundle = peers_raw

    stats = {
        'modules': len(maps),
        'reactions': len(equation),
        'reactions_complete': len(complete_reactions),
        'metabolites': len(used_metabolites),
        'structures': n_structures,
        'changes': len(reaction_changes),
        'balanced': balance['ok'],
        'cases_ready': sum(1 for c in cases if c.get('status') == 'ready'),
        'cases_total': len(cases),
        'coverage_covered': sum(1 for i in coverage.get('items', []) if i.get('status') == 'covered'),
        'coverage_total': len(coverage.get('items', [])),
        'pathways_covered': sum(1 for i in coverage.get('pathways', []) if i.get('status') == 'covered'),
        'pathways_pending': sum(1 for i in coverage.get('pathways', []) if i.get('status') == 'pending'),
        'pathways_total': len(coverage.get('pathways', [])),
        'tracing_maps': len(net.transfers) if net else 0,
        'tracing_metabolites': len(net.atoms) if net else 0,
        'tracing_presets': n_presets,
        'tracing_expectations': n_expect,
        **roots_stats,
        'ledgers': len(ledger_routes),
        'ledgers_textbook': sum(1 for r in ledger_routes if (r['expect'] or {}).get('matches') or r['expect_atp']),
        'tissues': len(tissue_list),
        'tissue_marks': sum(len(g['reactions']) for t in tissue_list for g in t['groups']),
        'tissue_groups': sum(len(t['groups']) for t in tissue_list),
        'cells': len((cell_bundle or {}).get('cells', [])),
        'cell_placed': sum(c['placed'] for c in (cell_bundle or {}).get('cells', [])),
        'proteins': len((protein_bundle or {}).get('proteins', [])),
        'extras': len(extra_list),
        'peers': len((peers_bundle or {}).get('works', [])),
        'peers_live': sum(1 for w in (peers_bundle or {}).get('works', []) if w.get('web_url')),
    }
    bundle_parts = (meta, metabolites, stages, cases, coverage, figures, annotations, maps, tracing_bundle,
                    roots_bundle, ledger_bundle, tissue_bundle, cell_bundle, protein_bundle, extra_list,
                    peers_bundle, reaction_changes)
    return stats, bundle_parts, incomplete


def referenced_figures(figures, annotations, stages, cases, tracing_bundle, roots_bundle, ledger_bundle,
                       tissue_bundle, cell_bundle):
    keys = set()
    def take(refs):
        for ref in refs or []:
            if isinstance(ref, str) and REF_FIGURE.match(ref):
                keys.add(ref)
    for entry in annotations.values():
        take(entry.get('ref'))
    for stage in stages:
        take(stage.get('ref'))
    for case in cases:
        take(case.get('ref'))
        for step in case.get('steps', []):
            take(step.get('ref'))
    for preset in (tracing_bundle or {}).get('presets', []):
        take(preset.get('ref'))
        take([fact.get('ref') for fact in preset.get('facts', [])])
    for entry in list((roots_bundle or {}).get('morphemes', {}).values()) + list((roots_bundle or {}).get('terms', {}).values()):
        take(entry.get('r'))
    for route in (ledger_bundle or {}).get('routes', []):
        take(route.get('ref'))
        take((route.get('expect') or {}).get('ref'))
        take((route.get('expect_atp') or {}).get('ref'))
    for tissue in (tissue_bundle or {}).get('tissues', []):
        take(tissue.get('ref'))
        for group in tissue.get('groups', []):
            take(group.get('ref'))
    for cell in (cell_bundle or {}).get('cells', []):
        take(cell.get('ref'))
        for entry in cell.get('filters', []):
            take(entry.get('ref'))
        for panel in cell.get('absent', []):
            take(panel.get('ref'))
    return {key: figures[key] for key in sorted(keys) if key in figures}


def slim_map(body):
    """Keep what the renderer needs; round coordinates."""
    def r(value):
        return round(value, 1) if isinstance(value, (int, float)) else value

    nodes = {}
    for node_id, node in body['nodes'].items():
        slim = {'t': node['node_type'], 'x': r(node['x']), 'y': r(node['y'])}
        if node['node_type'] == 'metabolite':
            slim.update({'b': node['bigg_id'], 'lx': r(node['label_x']), 'ly': r(node['label_y']),
                         'p': bool(node.get('node_is_primary'))})
        nodes[node_id] = slim
    reactions = []
    for reaction in body['reactions'].values():
        segments = []
        for seg in reaction['segments'].values():
            item = {'f': seg['from_node_id'], 't': seg['to_node_id']}
            if seg.get('b1') and seg.get('b2'):
                item['b1'] = [r(seg['b1']['x']), r(seg['b1']['y'])]
                item['b2'] = [r(seg['b2']['x']), r(seg['b2']['y'])]
            segments.append(item)
        reactions.append({
            'id': reaction['bigg_id'],
            'rev': bool(reaction.get('reversibility')),
            'lx': r(reaction['label_x']), 'ly': r(reaction['label_y']),
            'mets': [{'b': p['bigg_id'], 'c': p['coefficient']} for p in reaction['metabolites']],
            'segs': segments,
        })
    labels = [{'x': r(t['x']), 'y': r(t['y']), 'text': t['text']} for t in body.get('text_labels', {}).values()]
    return {'nodes': nodes, 'reactions': reactions, 'labels': labels, 'canvas': body.get('canvas', {})}


def write_bundle(stats, parts):
    (meta, metabolites, stages, cases, coverage, figures, annotations, maps, tracing_bundle, roots_bundle,
     ledger_bundle, tissue_bundle, cell_bundle, protein_bundle, extra_list, peers_bundle, reaction_changes) = parts
    modules = []
    for module in meta.get('modules', []):
        if module['id'] in maps:
            modules.append({**{k: module.get(k) for k in ('id', 'dx', 'dy', 'source')}, **slim_map(maps[module['id']])})
    bundle = {
        'meta': {k: v for k, v in meta.items() if k != 'modules'},
        'modules': modules,
        # Acyl-CoAs also get the R-CO-S-CoA form the page draws in equations and tooltips.
        'metabolites': {uid: ({**m, 'smiles_short': structures.coa_short(m['smiles'])}
                              if m.get('smiles') and structures.coa_short(m['smiles']) else m)
                        for uid, m in metabolites.items()},
        'reactions': annotations,
        # rid -> {'s'|'p': {uid: SMILES with the changed atoms as class :1}} (tools/changes.py)
        'changes': reaction_changes,
        'stages': stages,
        'cases': cases,
        'coverage': coverage.get('items', []),
        'pathways': coverage.get('pathways', []),
        'figures': referenced_figures(figures, annotations, stages, cases, tracing_bundle, roots_bundle, ledger_bundle,
                                      tissue_bundle, cell_bundle),
        'tracing': tracing_bundle,
        'roots': roots_bundle,
        'ledgers': ledger_bundle,
        'tissues': tissue_bundle,
        'cells': cell_bundle,
        'proteins': protein_bundle,
        'extras': extra_list,
        'peers': peers_bundle,
        'build': {'generated': datetime.datetime.now().astimezone().isoformat(timespec='seconds'), 'stats': stats},
    }
    text = 'window.NETWORK_DATA = ' + json.dumps(bundle, ensure_ascii=False, separators=(',', ':')) + ';\n'
    (WEB / 'data.js').write_text(text, encoding='utf-8')
    return text


def write_single_file(data_js):
    html = (WEB / 'index.html').read_text(encoding='utf-8')
    css = (WEB / 'style.css').read_text(encoding='utf-8')
    app = (WEB / 'app.js').read_text(encoding='utf-8')
    drawer = (WEB / 'vendor' / 'smiles-drawer.min.js').read_text(encoding='utf-8')
    replacements = {
        '<link rel="preload" href="data.js" as="script">\n': '',
        '<link rel="stylesheet" href="style.css">': f'<style>\n{css}\n</style>',
        '<script src="data.js"></script>': f'<script>\n{data_js}\n</script>',
        '<script src="app.js" data-smiles="vendor/smiles-drawer.min.js"></script>':
            f'<script>\n{drawer}\n</script>\n<script>\n{app}\n</script>',
    }
    for needle, replacement in replacements.items():
        if needle not in html:
            sys.exit(f'web/index.html no longer contains {needle!r}; update tools/build.py')
        html = html.replace(needle, replacement)
    DIST.mkdir(exist_ok=True)
    out = DIST / 'metabolic-network.html'
    out.write_text(html, encoding='utf-8')
    # The standalone pages are linked as extras/<id>/..., next to the single file.
    if (DIST / 'extras').exists():
        shutil.rmtree(DIST / 'extras')
    if EXTRAS.is_dir():
        shutil.copytree(EXTRAS, DIST / 'extras', ignore=shutil.ignore_patterns('.*'))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='validate only, write nothing')
    parser.add_argument('--single', action='store_true', help='also write dist/metabolic-network.html')
    parser.add_argument('--require-complete', nargs='+', default=[], metavar='MODULE')
    parser.add_argument('--quiet', action='store_true', help='do not list warnings')
    args = parser.parse_args()

    report = Report()
    stats, parts, incomplete = validate(args, report)

    if report.warnings and not args.quiet:
        print(f'Warnings ({len(report.warnings)}):')
        for line in report.warnings:
            print('  -', line)
    if report.errors:
        print(f'Errors ({len(report.errors)}):')
        for line in report.errors:
            print('  x', line)

    print('Summary:')
    print(f'  modules {stats["modules"]}, reactions {stats["reactions"]} '
          f'({stats["reactions_complete"]} fully annotated), metabolites {stats["metabolites"]} '
          f'({stats["structures"]} with structural formulas)')
    print(f'  mass balance verified for {stats["balanced"]} reactions; '
          f'{stats["changes"]} with the changing atoms marked in their structural equation')
    print(f'  cases ready {stats["cases_ready"]}/{stats["cases_total"]}; '
          f'teacher keywords covered {stats["coverage_covered"]}/{stats["coverage_total"]}')
    print(f'  pathway checklist: {stats["pathways_covered"]}/{stats["pathways_total"]} covered, '
          f'{stats["pathways_pending"]} still to draw')
    print(f'  isotope tracing: {stats["tracing_maps"]} reaction maps, {stats["tracing_metabolites"]} metabolites '
          f'with atoms, {stats["tracing_presets"]} presets ({stats["tracing_expectations"]} expectations checked)')
    print(f'  word roots: {stats["roots_covered"]}/{stats["roots_words"]} name words split into '
          f'{stats["roots_used"]} morphemes; {stats["roots_terms"]} enzyme-name terms; '
          f'{stats["roots_with_ref"]}/{stats["roots_notes"]} notes cite the textbook')
    print(f'  energy ledgers: {stats["ledgers"]} routes summed from the network; '
          f'{stats["ledgers_textbook"]} checked against a textbook equation or ATP yield')
    print(f'  tissues: {stats["tissues"]} profiles, {stats["tissue_groups"]} referenced groups marking '
          f'{stats["tissue_marks"]} reactions')
    print(f'  cell view: {stats["cells"]} cell types, {stats["cell_placed"]} reaction placements')
    print(f'  membrane proteins outlined from PDB structures: {stats["proteins"]}')
    print(f'  standalone pages under extras/: {stats["extras"]}')
    if stats.get('peers'):
        print(f'  peer works linked: {stats["peers"]} ({stats["peers_live"]} with live pages)')
    for module_id, items in sorted(incomplete.items()):
        print(f'  module {module_id}: {len(items)} reaction(s) still incomplete')

    if report.errors:
        print('FAILED')
        return 1
    if not args.check:
        data_js = write_bundle(stats, parts)
        print(f'wrote web/data.js ({len(data_js) // 1024} KB)')
        if args.single:
            out = write_single_file(data_js)
            print(f'wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)')
    print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
