#!/usr/bin/env python3
"""Net equations and ATP bookkeeping computed from the network.

data/ledgers.json lists routes: a set of reactions on the map plus the
non-currency species allowed to enter or leave (boundary). The coefficient of
each reaction is not written by hand; it is solved so that every other species
cancels (pyruvate, acetyl-CoA, citric acid cycle intermediates ...). Currency
metabolites (ATP, NADH, CoA, CO2 ...) never have to cancel. The summed
equation is then compared with the textbook's overall equation, and the ATP
yield is computed with the textbook's P/O ratios.

Usage:
    python3 tools/ledger.py              one line per route
    python3 tools/ledger.py ROUTE        coefficients, net equation and ATP account

Only the Python standard library is used.
"""
import re
import sys
from fractions import Fraction

COMPARTMENT = re.compile(r'^(.*)_([a-z])$')

# Species that never have to cancel (universal ids, any compartment).
CURRENCY = {'atp', 'adp', 'amp', 'gtp', 'gdp', 'utp', 'udp', 'ctp', 'cdp', 'pi', 'ppi',
            'nad', 'nadh', 'nadp', 'nadph', 'fad', 'fadh2', 'q10', 'q10h2', 'coa',
            'h', 'h2o', 'co2', 'hco3', 'o2'}
# Ignored when comparing with the textbook: proton and water counts depend on the
# charge convention (our formulas are the charged forms at pH 7).
IGNORED = {'h', 'h2o'}
# HCO3- + H+ <=> CO2 + H2O, so both count as CO2 when comparing.
MERGED = {'hco3': 'co2'}
# Textbook P/O ratios (p. 649, Table 19-5): 2.5 ATP per mitochondrial NADH,
# 1.5 per FADH2 or ubiquinol; cytosolic NADH gives 1.5 (glycerol 3-phosphate
# shuttle) or 2.5 (malate-aspartate shuttle).
PHOSPHO = {'atp': 1, 'gtp': 1, 'utp': 1, 'ctp': 1, 'amp': -1}
KEYS = {'id', 'title', 'summary', 'stage', 'reactions', 'boundary', 'basis', 'expect', 'expect_atp', 'note', 'ref'}


def base_id(bigg_id):
    match = COMPARTMENT.match(bigg_id)
    return match.group(1) if match else bigg_id


def compartment(bigg_id):
    match = COMPARTMENT.match(bigg_id)
    return match.group(2) if match else ''


def nullspace(rows, n):
    """Basis of {x : A x = 0} over the rationals; rows are dicts column -> value."""
    matrix = [[Fraction(row.get(j, 0)) for j in range(n)] for row in rows]
    pivots = []
    r = 0
    for c in range(n):
        pivot = next((i for i in range(r, len(matrix)) if matrix[i][c] != 0), None)
        if pivot is None:
            continue
        matrix[r], matrix[pivot] = matrix[pivot], matrix[r]
        lead = matrix[r][c]
        matrix[r] = [v / lead for v in matrix[r]]
        for i in range(len(matrix)):
            if i != r and matrix[i][c] != 0:
                factor = matrix[i][c]
                matrix[i] = [a - factor * b for a, b in zip(matrix[i], matrix[r])]
        pivots.append(c)
        r += 1
        if r == len(matrix):
            break
    free = [c for c in range(n) if c not in pivots]
    basis = []
    for f in free:
        x = [Fraction(0)] * n
        x[f] = Fraction(1)
        for i, c in enumerate(pivots):
            x[c] = -matrix[i][f]
        basis.append(x)
    return basis


def solve(route, equation, reversible):
    """Return (coefficients {rid: Fraction}, net {bigg_id: Fraction}) or raise ValueError."""
    rids = route['reactions']
    free = set(route.get('boundary', []))
    species = {}
    for j, rid in enumerate(rids):
        for part in equation[rid]:
            species.setdefault(part['bigg_id'], {})[j] = Fraction(part['coefficient']).limit_denominator(1000)
    internal = {s: row for s, row in species.items() if base_id(s) not in CURRENCY and s not in free}
    basis = nullspace(list(internal.values()), len(rids))
    if not basis:
        raise ValueError('the intermediates cannot all cancel; check the reaction list and the boundary species')
    if len(basis) > 1:
        raise ValueError(f'the coefficients are not determined ({len(basis)} independent solutions); '
                         f'a reaction only exchanges currency or boundary species, or the route has two separate parts')
    x = basis[0]
    anchor, value = (route.get('basis') or [rids[0], 1])
    if anchor not in rids:
        raise ValueError(f'basis reaction {anchor} is not in the route')
    k = x[rids.index(anchor)]
    if k == 0:
        raise ValueError(f'basis reaction {anchor} drops out of the solution')
    x = [v * Fraction(value) / k for v in x]
    coeffs = {}
    for rid, v in zip(rids, x):
        if v == 0:
            raise ValueError(f'{rid} gets coefficient 0; remove it from the route')
        if v < 0 and not reversible.get(rid):
            raise ValueError(f'{rid} would have to run backwards ({fmt(v)}), but it is irreversible')
        coeffs[rid] = v
    net = {}
    for s, row in species.items():
        total = sum(row.get(j, 0) * x[j] for j in range(len(rids)))
        if total != 0:
            net[s] = total
    leftover = [s for s in net if s in internal]
    if leftover:
        raise ValueError(f'intermediates do not cancel: {", ".join(sorted(leftover))}')
    return coeffs, net


def normalized(net):
    out = {}
    for s, v in net.items():
        u = base_id(s)
        u = MERGED.get(u, u)
        if u in IGNORED:
            continue
        out[u] = out.get(u, 0) + Fraction(v)
    return {u: v for u, v in out.items() if v != 0}


def energy(net, boundary):
    """ATP account from the currency part of the net equation."""
    phos = Fraction(0)
    nadh_m = nadh_c = fadh = nadph = Fraction(0)
    for s, v in net.items():
        if s in boundary:
            continue
        u, c = base_id(s), compartment(s)
        if u in PHOSPHO:
            phos += PHOSPHO[u] * v
        elif u == 'nadh':
            if c == 'm':
                nadh_m += v
            else:
                nadh_c += v
        elif u in ('fadh2', 'q10h2'):
            fadh += v
        elif u == 'nadph':
            nadph += v
    fixed = phos + Fraction(5, 2) * nadh_m + Fraction(3, 2) * fadh
    ends = (fixed + Fraction(3, 2) * nadh_c, fixed + Fraction(5, 2) * nadh_c)
    return {'phos': phos, 'nadh_m': nadh_m, 'nadh_c': nadh_c, 'fadh2': fadh, 'nadph': nadph,
            'low': min(ends), 'high': max(ends)}


def fmt(value):
    value = Fraction(value)
    return str(value.numerator) if value.denominator == 1 else (f'{float(value):g}' if value.denominator in (2, 4, 5, 10) else f'{value}')


def number(value):
    value = Fraction(value)
    return value.numerator if value.denominator == 1 else float(value)


def validate(ledgers, equation, reversible, metabolites, stages, report, check_text, check_refs, figures):
    """Check every route; return the compiled list for the web page."""
    where = 'ledgers.json'
    if not ledgers:
        return []
    check_text(ledgers.get('about'), f'{where} about', report)
    stage_ids = {s.get('id') for s in stages}
    out = []
    seen = set()
    for i, route in enumerate(ledgers.get('routes', [])):
        rid_ = route.get('id')
        spot = f'{where} {rid_ or i}'
        if not rid_ or rid_ in seen:
            report.error(spot, 'each route needs a unique "id"')
            continue
        seen.add(rid_)
        unknown = set(route) - KEYS
        if unknown:
            report.error(spot, f'unknown keys: {", ".join(sorted(unknown))}')
        check_text(route.get('title'), f'{spot} title', report)
        check_text(route.get('summary'), f'{spot} summary', report)
        if route.get('note') is not None:
            check_text(route['note'], f'{spot} note', report)
        check_refs(route.get('ref', []), figures, spot, report)
        if route.get('stage') is not None and route['stage'] not in stage_ids:
            report.error(spot, f'stage {route["stage"]} does not exist')
        missing = [r for r in route.get('reactions', []) if r not in equation]
        if missing or not route.get('reactions'):
            report.error(spot, f'reactions not on any map: {", ".join(missing) or "(none listed)"}')
            continue
        for s in route.get('boundary', []):
            if not any(p['bigg_id'] == s for r in route['reactions'] for p in equation[r]):
                report.error(spot, f'boundary species {s} does not occur in the listed reactions')
        try:
            coeffs, net = solve(route, equation, reversible)
        except ValueError as err:
            report.error(spot, str(err))
            continue
        acc = energy(net, set(route.get('boundary', [])))
        expect = route.get('expect')
        matches = None
        if expect:
            check_text(expect.get('text'), f'{spot} expect text', report)
            check_refs(expect.get('ref', []), figures, f'{spot} expect', report)
            want = {MERGED.get(k, k): Fraction(v) for k, v in expect.get('species', {}).items() if k not in IGNORED}
            got = normalized(net)
            diff = sorted(f'{k}: computed {fmt(got.get(k, 0))}, textbook {fmt(want.get(k, 0))}'
                          for k in set(want) | set(got) if got.get(k, 0) != want.get(k, 0))
            if diff:
                report.error(spot, 'net equation differs from the textbook: ' + '; '.join(diff))
            matches = not diff
        expect_atp = route.get('expect_atp')
        if expect_atp:
            check_refs(expect_atp.get('ref', []), figures, f'{spot} expect_atp', report)
            lo, hi = Fraction(str(expect_atp['low'])), Fraction(str(expect_atp.get('high', expect_atp['low'])))
            if (acc['low'], acc['high']) != (lo, hi):
                report.error(spot, f'ATP yield {fmt(acc["low"])}–{fmt(acc["high"])} differs from the textbook '
                                   f'{fmt(lo)}–{fmt(hi)}')
        for s in net:
            if base_id(s) not in metabolites:
                report.error(spot, f'metabolite {s} is missing from data/metabolites.json')
        out.append({
            'id': rid_, 'title': route['title'], 'summary': route['summary'], 'stage': route.get('stage'),
            'note': route.get('note'), 'ref': route.get('ref', []),
            'reactions': [[r, number(coeffs[r])] for r in route['reactions']],
            'net': sorted(([s, number(v)] for s, v in net.items()), key=lambda p: (p[1] > 0, p[0])),
            'boundary': route.get('boundary', []),
            'energy': {k: number(v) for k, v in acc.items()},
            'expect': ({'text': expect['text'], 'ref': expect.get('ref', []), 'matches': matches} if expect else None),
            'expect_atp': ({'low': expect_atp['low'], 'high': expect_atp.get('high', expect_atp['low']),
                            'ref': expect_atp.get('ref', [])} if expect_atp else None),
        })
    return out


def main():
    sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
    import build
    report = build.Report()
    (meta, metabolites, stages, cases, coverage, figures,
     annotations, annotation_file, maps) = build.load_everything(report)
    equation, reversible = {}, {}
    for body in maps.values():
        for reaction in body['reactions'].values():
            equation[reaction['bigg_id']] = reaction['metabolites']
            reversible[reaction['bigg_id']] = bool(reaction.get('reversibility'))
    ledgers = build.read_json(build.DATA / 'ledgers.json', report) or {}
    routes = validate(ledgers, equation, reversible, metabolites, stages, report,
                      build.check_text, build.check_refs, figures)
    for line in report.errors:
        print('  x', line)
    wanted = sys.argv[1:]
    for route in routes:
        e = route['energy']
        atp = fmt(Fraction(str(e['low']))) if e['low'] == e['high'] else f'{fmt(Fraction(str(e["low"])))}–{fmt(Fraction(str(e["high"])))}'
        if not wanted:
            ok = '' if route['expect'] is None else (' textbook ok' if route['expect']['matches'] else ' textbook MISMATCH')
            print(f'{route["id"]:<20} {len(route["reactions"]):>2} reactions, ATP {atp}{ok}')
            continue
        if route['id'] not in wanted:
            continue
        print(f'{route["id"]}: {route["title"]["en"]}')
        print('  coefficients: ' + ', '.join(f'{fmt(Fraction(str(c)))} {r}' for r, c in route['reactions']))
        left = [f'{fmt(-Fraction(str(v)))} {s}' for s, v in route['net'] if v < 0]
        right = [f'{fmt(Fraction(str(v)))} {s}' for s, v in route['net'] if v > 0]
        print('  net: ' + ' + '.join(left) + ' -> ' + ' + '.join(right))
        print(f'  ATP: phosphoryl {e["phos"]}, matrix NADH {e["nadh_m"]}, cytosolic NADH {e["nadh_c"]}, '
              f'FADH2/QH2 {e["fadh2"]}, NADPH {e["nadph"]} => {atp} ATP')
        if route['expect']:
            print(f'  textbook: {route["expect"]["text"]["en"]}  ({"matches" if route["expect"]["matches"] else "MISMATCH"})')
    return 1 if report.errors else 0


if __name__ == '__main__':
    sys.exit(main())
