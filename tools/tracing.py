#!/usr/bin/env python3
"""Isotope tracing on the metabolic network.

data/tracing.json names the traced C and N atoms of each metabolite and gives
an atom map for each reaction. This module parses and validates the maps and
propagates a label through the network step by step, the same way web/app.js
does (see propagate()). tools/build.py calls validate() and check_presets().

Usage:
    python3 tools/tracing.py                    check every preset, one line each
    python3 tools/tracing.py PRESET             print the step-by-step trace of a preset
    python3 tools/tracing.py --label glc__D_c:C1 [--label ...] [--off PCm ...]
                                                trace a label of your own

Only the Python standard library is used.
"""
import re
from collections import defaultdict

TOKEN = re.compile(r'^([A-Za-z0-9_]+)\(([A-Za-z]*)(?::([A-Za-z]*))?\)$')
COMPARTMENT = re.compile(r'^(.*)_([a-z])$')
ELEMENT = re.compile(r'([A-Z][a-z]?)(\d*)')
MAX_STEPS = 200
EXPECT_KEYS = {'met', 'labeled', 'never', 'first', 'via', 'atoms', 'by', 'before'}


def base_id(bigg_id):
    match = COMPARTMENT.match(bigg_id)
    return match.group(1) if match else bigg_id


def element_counts(formula):
    counts = defaultdict(int)
    for element, number in ELEMENT.findall(formula or ''):
        counts[element] += int(number) if number else 1
    return counts


def atom_names(spec):
    """Expand {"C": 3, "N": ["Na", "Nb"]} into (["C1", "C2", "C3"], ["Na", "Nb"])."""
    out = []
    for element in ('C', 'N'):
        value = spec.get(element, 0)
        if isinstance(value, int):
            names = [element] if value == 1 else [f'{element}{i}' for i in range(1, value + 1)]
        else:
            names = list(value)
        out.append(names)
    return out[0], out[1]


def parse_side(text):
    """'a_c(ab) + b_c(c:d)' -> [('a_c', 'ab', ''), ('b_c', 'c', 'd')]; raises ValueError."""
    items = []
    for raw in text.split(' + '):
        match = TOKEN.match(raw.strip())
        if not match:
            raise ValueError(f'cannot read "{raw.strip()}"; write met_c(abc) or met_c(abc:de)')
        items.append((match.group(1), match.group(2), match.group(3) or ''))
    return items


def parse_map(text):
    if text.count(' -> ') != 1:
        raise ValueError('write exactly one " -> " between the two sides')
    left, right = text.split(' -> ')
    return parse_side(left), parse_side(right)


class Network:
    """Compiled atom maps: per reaction, a list of (src_met, src_atom, dst_met, dst_atom).

    dst_atom is None when the destination metabolite has no atom definition:
    the label leaves the traced network there (an "exit")."""

    def __init__(self, atoms, transfers, reversible):
        self.atoms = atoms                # base id -> {'C': [...], 'N': [...], 'sym': {...}}
        self.transfers = transfers        # rid -> [(sm, sa, dm, da)]
        self.reversible = reversible      # rid -> bool

    def names(self, met):
        spec = self.atoms.get(base_id(met))
        return (spec['C'] + spec['N']) if spec else []

    def partners(self, met, atom):
        spec = self.atoms.get(base_id(met))
        return spec['sym'].get(atom, []) if spec else []


def validate(tracing, equation, reversible, metabolites, report, check_text, check_refs, figures):
    """Check data/tracing.json against the drawn reactions. Returns a Network (or None)."""
    where = 'tracing.json'
    if not isinstance(tracing, dict):
        report.error(where, 'expected an object with "atoms", "maps" and "presets"')
        return None
    check_text(tracing.get('about'), f'{where} about', report)

    atoms = {}
    for uid, spec in (tracing.get('atoms') or {}).items():
        spot = f'{where} atoms.{uid}'
        if uid not in metabolites:
            report.error(spot, 'not in data/metabolites.json')
            continue
        unknown = set(spec) - {'C', 'N', 'partial', 'sym', 'note'}
        if unknown:
            report.error(spot, f'unknown key(s) {sorted(unknown)}')
        c_names, n_names = atom_names(spec)
        names = c_names + n_names
        if len(set(names)) != len(names):
            report.error(spot, 'atom names must be unique')
        if any(not isinstance(n, str) or not n for n in names):
            report.error(spot, 'atom names must be non-empty strings')
        if not names:
            report.error(spot, 'defines no atoms')
        formula = element_counts(metabolites[uid].get('formula', ''))
        for element, listed in (('C', c_names), ('N', n_names)):
            have = formula.get(element, 0)
            if spec.get('partial'):
                if len(listed) > have:
                    report.error(spot, f'{len(listed)} {element} atoms named but the formula has only {have}')
            elif len(listed) != have:
                report.error(spot, f'{len(listed)} {element} atoms named but the formula has {have}; '
                                   f'name them all or mark the metabolite "partial"')
        sym = defaultdict(list)
        for group in spec.get('sym', []):
            if not isinstance(group, list) or len(group) < 2 or any(a not in names for a in group):
                report.error(spot, f'sym group {group!r} must list at least two of its own atom names')
                continue
            for a in group:
                sym[a].extend(b for b in group if b != a)
        if 'note' in spec:
            check_text(spec['note'], f'{spot} note', report)
        atoms[uid] = {'C': c_names, 'N': n_names, 'sym': dict(sym)}

    transfers = {}
    for rid, text in (tracing.get('maps') or {}).items():
        spot = f'{where} maps.{rid}'
        if rid not in equation:
            report.error(spot, 'reaction is not drawn on any map')
            continue
        try:
            left, right = parse_map(text)
        except ValueError as exc:
            report.error(spot, str(exc))
            continue
        coef = {p['bigg_id']: p['coefficient'] for p in equation[rid]}
        # A map may be written in either direction; orient it like the model equation.
        if left and coef.get(left[0][0], 0) > 0:
            left, right = right, left
        ok = True
        letters = []   # per side: letter -> (met, atom or None, element)
        for side, items, sign in (('left', left, -1), ('right', right, 1)):
            seen = {}
            count = defaultdict(int)
            for met, c_letters, n_letters in items:
                count[met] += 1
                if met not in coef:
                    report.error(spot, f'{met} is not in the equation of {rid}')
                    ok = False
                    continue
                if coef[met] * sign <= 0:
                    report.error(spot, f'{met} is on the wrong side of the arrow')
                    ok = False
                    continue
                spec = atoms.get(base_id(met))
                if spec:
                    if len(c_letters) != len(spec['C']) or len(n_letters) != len(spec['N']):
                        report.error(spot, f'{met} needs {len(spec["C"])} carbon and {len(spec["N"])} nitrogen '
                                           f'letters, got {len(c_letters)} and {len(n_letters)}')
                        ok = False
                        continue
                    names = list(zip(c_letters, spec['C'], 'C' * len(c_letters))) + \
                        list(zip(n_letters, spec['N'], 'N' * len(n_letters)))
                else:
                    formula = element_counts(metabolites.get(base_id(met), {}).get('formula', ''))
                    if len(c_letters) > formula.get('C', 0) or len(n_letters) > formula.get('N', 0):
                        report.error(spot, f'{met} has more letters than C/N atoms in its formula')
                        ok = False
                        continue
                    names = [(l, None, 'C') for l in c_letters] + [(l, None, 'N') for l in n_letters]
                for letter, name, element in names:
                    if letter in seen:
                        report.error(spot, f'letter "{letter}" is used twice on the {side} side')
                        ok = False
                    seen[letter] = (met, name, element)
            for met, c in coef.items():
                if c * sign > 0 and base_id(met) in atoms and count[met] != round(abs(c)):
                    report.error(spot, f'{met} has coefficient {abs(c):g} in the equation, so write it '
                                       f'{round(abs(c))} time(s) on the {side} side (found {count[met]})')
                    ok = False
                elif c * sign > 0 and count[met] > round(abs(c)):
                    report.error(spot, f'{met} is written more often than its coefficient {abs(c):g}')
                    ok = False
            letters.append(seen)
        if not ok:
            continue
        src, dst = letters
        if set(src) != set(dst):
            only_left = ''.join(sorted(set(src) - set(dst)))
            only_right = ''.join(sorted(set(dst) - set(src)))
            report.error(spot, f'every letter must appear once on each side '
                               f'(only left: "{only_left}", only right: "{only_right}")')
            continue
        pairs = []
        for letter, (sm, sa, se) in src.items():
            dm, da, de = dst[letter]
            if se != de:
                report.error(spot, f'letter "{letter}" is a {se} on the left but a {de} on the right')
                ok = False
            if sa is None and da is None:
                report.error(spot, f'letter "{letter}" joins two metabolites without atom definitions')
                ok = False
            pairs.append((sm, sa, dm, da))
        if ok:
            transfers[rid] = pairs

    mapped = {base_id(m) for pairs in transfers.values() for p in pairs for m in (p[0], p[2])}
    for uid in atoms:
        if uid not in mapped:
            report.warn(where, f'atoms of "{uid}" are defined but no reaction map uses them')
    check_text(tracing.get('skipped'), f'{where} skipped', report)
    return Network(atoms, transfers, {rid: bool(reversible.get(rid)) for rid in transfers})


def propagate(net, label, off=()):
    """Spread a label through the network one reaction step at a time.

    label: {met: [atom, ...]} at step 0. Every step applies all reactions (both
    directions for reversible ones) to the atoms that became labeled in the
    previous step; symmetric atoms are labeled together. Returns
        first[met][atom] = step,  via[met][atom] = sorted reaction ids,
        rx_step[rid] = first step the reaction carried label,
        exits[met] = first step label left the network there,  steps = last step."""
    off = set(off)
    first = defaultdict(dict)
    via = defaultdict(dict)
    def settle(arrivals, step):
        """Label the arrivals (with their symmetric partners) at this step."""
        for (met, atom), rids in list(arrivals.items()):
            for name in net.partners(met, atom):
                if name not in first[met]:
                    arrivals.setdefault((met, name), set()).update(rids)
        bucket = []
        for (met, atom), rids in sorted(arrivals.items()):
            if atom not in first[met]:
                first[met][atom] = step
                via[met][atom] = sorted(rids)
                bucket.append((met, atom))
        return bucket

    frontier = settle({(met, atom): set() for met, names in label.items() for atom in names}, 0)
    rx_step, exits = {}, {}
    moves = []
    for rid, pairs in net.transfers.items():
        if rid in off:
            continue
        for sm, sa, dm, da in pairs:
            moves.append((rid, sm, sa, dm, da))
            if net.reversible[rid]:
                moves.append((rid, dm, da, sm, sa))
    by_source = defaultdict(list)
    for rid, sm, sa, dm, da in moves:
        if sa is not None:
            by_source[(sm, sa)].append((rid, dm, da))
    step = 0
    while frontier and step < MAX_STEPS:
        step += 1
        arrivals = defaultdict(set)
        for key in frontier:
            for rid, dm, da in by_source.get(key, []):
                rx_step.setdefault(rid, step)
                if da is None:
                    exits.setdefault(dm, step)
                elif da not in first[dm]:
                    arrivals[(dm, da)].add(rid)
        frontier = settle(arrivals, step)
    last = max([s for atoms in first.values() for s in atoms.values()]
               + list(rx_step.values()) + list(exits.values()) + [0])
    return {'first': first, 'via': via, 'rx_step': rx_step, 'exits': exits, 'steps': last}


def first_arrival(result, met):
    atoms = result['first'].get(met, {})
    if not atoms:
        return None, set(), set()
    step = min(atoms.values())
    names = {a for a, s in atoms.items() if s == step}
    rids = {r for a in names for r in result['via'][met][a]}
    return step, names, rids


def check_presets(net, tracing, report, check_text, check_refs, figures):
    """Validate the presets and run each one. Returns (presets, expectations) counts."""
    where = 'tracing.json presets'
    seen = set()
    n_expect = 0
    known = {m for pairs in net.transfers.values() for p in pairs for m in (p[0], p[2])}
    for preset in tracing.get('presets', []):
        pid = preset.get('id')
        spot = f'{where} {pid}'
        if not pid or pid in seen:
            report.error(spot, 'missing or duplicate id')
            continue
        seen.add(pid)
        for key in ('title', 'summary', 'source'):
            check_text(preset.get(key), f'{spot} {key}', report)
        for i, fact in enumerate(preset.get('facts', [])):
            check_text(fact, f'{spot} facts[{i}]', report)
            check_refs([fact.get('ref')] if fact.get('ref') else [], figures, f'{spot} facts[{i}]', report)
        check_refs(preset.get('ref', []), figures, spot, report)
        if not set(preset.get('isotope', [])) <= {'13C', '14C', '15N'} or not preset.get('isotope'):
            report.error(spot, 'isotope must list some of "13C", "14C", "15N"')
        label = {}
        for item in preset.get('label', []):
            met, names = item.get('met'), item.get('atoms', [])
            if met not in known:
                report.error(spot, f'label metabolite "{met}" does not appear in any atom map')
                continue
            bad = [a for a in names if a not in net.names(met)]
            if bad or not names:
                report.error(spot, f'{met} has no atom(s) {bad}; it has {net.names(met)}')
                continue
            label[met] = names
        if not label:
            report.error(spot, 'nothing is labeled')
            continue
        off = preset.get('off', [])
        for rid in off:
            if rid not in net.transfers:
                report.error(spot, f'"off" reaction {rid} has no atom map')
        result = propagate(net, label, off)
        for i, exp in enumerate(preset.get('expect', [])):
            n_expect += 1
            for message in check_expectation(net, result, exp, known):
                report.error(f'{spot} expect[{i}]', message)
    return len(seen), n_expect


def check_expectation(net, result, exp, known):
    """Return a list of failure messages for one expectation."""
    unknown = set(exp) - EXPECT_KEYS
    if unknown:
        return [f'unknown key(s) {sorted(unknown)}']
    if 'before' in exp:
        a, b = exp['before']
        sa, sb = first_arrival(result, a)[0], first_arrival(result, b)[0]
        if sa is None or sb is None:
            return [f'{a if sa is None else b} is never labeled']
        return [] if sa < sb else [f'{a} is first labeled at step {sa}, not before {b} (step {sb})']
    met = exp.get('met')
    if met not in known:
        return [f'"{met}" does not appear in any atom map']
    labeled = result['first'].get(met, {})
    step, names, rids = first_arrival(result, met)
    problems = []
    if exp.get('labeled') and not labeled:
        problems.append(f'{met} is never labeled')
    if exp.get('never') and labeled:
        problems.append(f'{met} is labeled ({fmt(labeled)})')
    if 'first' in exp and names != set(exp['first']):
        problems.append(f'{met} is first labeled at {sorted(names) or "nothing"}, expected {exp["first"]}')
    if 'via' in exp and exp['via'] not in rids:
        problems.append(f'{met} is first labeled via {sorted(rids) or "nothing"}, expected {exp["via"]}')
    if 'atoms' in exp:
        limit = exp.get('by')
        have = {a for a, s in labeled.items() if limit is None or s <= limit}
        rule = exp['atoms']
        wanted = set(rule.get('equal', [])) | set(rule.get('include', [])) | set(rule.get('exclude', []))
        bad = wanted - set(net.names(met))
        if bad:
            return [f'{met} has no atom(s) {sorted(bad)}']
        when = f' by step {limit}' if limit is not None else ''
        if 'equal' in rule and have != set(rule['equal']):
            problems.append(f'{met} is labeled at {sorted(have)}{when}, expected exactly {rule["equal"]}')
        if not set(rule.get('include', [])) <= have:
            problems.append(f'{met} lacks {sorted(set(rule["include"]) - have)}{when}')
        if set(rule.get('exclude', [])) & have:
            problems.append(f'{met} is labeled at {sorted(set(rule["exclude"]) & have)}{when}')
    return problems


def fmt(atoms):
    return ', '.join(f'{a}@{s}' for a, s in sorted(atoms.items(), key=lambda kv: (kv[1], kv[0])))


def compile_for_web(net, tracing):
    """What web/app.js needs: atom names, transfers per reaction, presets."""
    atoms = {}
    for uid, spec in net.atoms.items():
        raw = tracing['atoms'][uid]
        entry = {'C': spec['C'], 'N': spec['N']}
        if spec['sym']:
            entry['sym'] = raw['sym']
        if raw.get('partial'):
            entry['partial'] = True
        if raw.get('note'):
            entry['note'] = raw['note']
        atoms[uid] = entry
    maps = {rid: [[sm, sa, dm, da] for sm, sa, dm, da in pairs] for rid, pairs in net.transfers.items()}
    presets = []
    for preset in tracing.get('presets', []):
        result = propagate(net, {i['met']: i['atoms'] for i in preset.get('label', [])}, preset.get('off', []))
        presets.append({**preset, 'focus': focus_step(result, preset.get('expect', []))})
    return {'about': tracing.get('about'), 'skipped': tracing.get('skipped'), 'atoms': atoms,
            'maps': maps, 'presets': presets}


def focus_step(result, expectations):
    """The step by which everything a preset's expectations talk about has happened;
    the web page opens the preset at this step."""
    steps = [1]
    for exp in expectations:
        if 'before' in exp:
            steps += [s for s in (first_arrival(result, m)[0] for m in exp['before']) if s is not None]
            continue
        labeled = result['first'].get(exp.get('met'), {})
        if not labeled or exp.get('never'):
            continue
        if 'atoms' in exp:
            named = set(exp['atoms'].get('equal', [])) | set(exp['atoms'].get('include', []))
            steps += [labeled[a] for a in named if a in labeled] or [exp.get('by') or min(labeled.values())]
        else:
            steps.append(min(labeled.values()))
    return max(steps)


def main():
    import argparse
    import build   # same directory; imported here so build.py can import this module

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('preset', nargs='?')
    parser.add_argument('--label', action='append', default=[], metavar='MET:ATOM[,ATOM]')
    parser.add_argument('--off', nargs='+', default=[], metavar='RID')
    args = parser.parse_args()

    report = build.Report()
    loaded = build.load_everything(report)
    metabolites, figures, maps = loaded[1], loaded[5], loaded[8]
    equation, reversible = {}, {}
    for body in maps.values():
        for reaction in body['reactions'].values():
            equation[reaction['bigg_id']] = reaction['metabolites']
            reversible[reaction['bigg_id']] = bool(reaction.get('reversibility'))
    tracing = build.read_json(build.DATA / 'tracing.json', report) or {}
    net = validate(tracing, equation, reversible, metabolites, report, build.check_text, build.check_refs, figures)
    if net is None or report.errors:
        print('\n'.join(report.errors))
        return 1
    presets = {p['id']: p for p in tracing.get('presets', [])}

    if args.label or args.preset:
        if args.label:
            label = {}
            for item in args.label:
                met, _, names = item.partition(':')
                label[met] = names.split(',') if names else net.names(met)
            off = args.off
        else:
            preset = presets[args.preset]
            label = {i['met']: i['atoms'] for i in preset['label']}
            off = preset.get('off', []) + args.off
        result = propagate(net, label, off)
        by_step = defaultdict(list)
        for met, atoms in result['first'].items():
            for atom, step in atoms.items():
                by_step[step].append((met, atom, result['via'][met][atom]))
        for step in range(result['steps'] + 1):
            rows = defaultdict(list)
            for met, atom, rids in by_step.get(step, []):
                rows[(met, tuple(rids))].append(atom)
            for (met, rids), names in sorted(rows.items()):
                print(f'{step:3d}  {met:12s} {",".join(names):24s} via {",".join(rids) or "(label)"}')
            for met, s in result['exits'].items():
                if s == step:
                    print(f'{step:3d}  {met:12s} {"(leaves the network)":24s}')
        return 0

    for preset in tracing.get('presets', []):
        label = {i['met']: i['atoms'] for i in preset['label']}
        result = propagate(net, label, preset.get('off', []))
        known = {m for pairs in net.transfers.values() for p in pairs for m in (p[0], p[2])}
        failures = [m for e in preset.get('expect', []) for m in check_expectation(net, result, e, known)]
        print(f'{preset["id"]:12s} {len(preset.get("expect", []))} expectation(s), {result["steps"]} steps: '
              f'{"ok" if not failures else "FAILED"}')
        for line in failures:
            print('      x', line)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
