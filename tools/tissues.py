"""Tissue profiles: what a tissue mainly does, and what it lacks, marked on the network's reactions.

data/tissues.json lists tissues. Each tissue has groups of reactions, chosen by pathway id,
compartment or reaction id and marked "on" (the textbook names it as a main job of the tissue)
or "off" (the textbook says the tissue lacks it or has very little of it). Every group needs a
textbook reference. A reaction named by id overrides the pathway and compartment groups, so a
tissue can keep one enzyme of a pathway it otherwise lacks; any other disagreement is an error.
A pathway or compartment group may list reactions under "except" to leave them unmarked (for
example the liver's fructose 1-phosphate route, drawn in the glycolysis colour, in muscle).

The web page shows a tissue by brightening its "on" reactions, crossing out its "off" ones and
leaving the rest faint: an unmarked reaction is not a claim either way.
"""

KEYS = {'about', 'tissues'}
TISSUE_KEYS = {'id', 'title', 'role', 'summary', 'ref', 'groups'}
GROUP_KEYS = {'state', 'title', 'pathways', 'compartments', 'reactions', 'except', 'why', 'ref'}
STATES = ('on', 'off')


def compartments_of(participants):
    """Compartment letters of a reaction's participants (BiGG ids end in _c, _m ...)."""
    return {p['bigg_id'].rsplit('_', 1)[1] for p in participants if '_' in p['bigg_id']}


def string_list(value, where, what, report):
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        report.error(where, f'"{what}" must be a list of strings')
        return []
    return value


def validate(data, equation, pathway_of, pathway_ids, compartment_ids, report, check_text, check_refs, figures):
    """Check every tissue; return the compiled list for the web page.

    equation: {reaction id: participants} for every drawn reaction (insertion order is kept).
    pathway_of: {reaction id: pathway id} from the annotations.
    """
    where = 'tissues.json'
    if not data:
        return []
    for key in data:
        if key not in KEYS:
            report.error(where, f'unknown key "{key}"')
    check_text(data.get('about'), f'{where} about', report)
    out = []
    seen = set()
    for i, tissue in enumerate(data.get('tissues') or []):
        tid = tissue.get('id') if isinstance(tissue, dict) else None
        if not isinstance(tid, str) or not tid:
            report.error(where, f'tissue {i + 1} needs an "id"')
            continue
        tw = f'{where} {tid}'
        if tid in seen:
            report.error(tw, 'duplicate tissue id')
            continue
        seen.add(tid)
        for key in tissue:
            if key not in TISSUE_KEYS:
                report.error(tw, f'unknown key "{key}"')
        for key in ('title', 'role', 'summary'):
            check_text(tissue.get(key), f'{tw} {key}', report)
        check_refs(tissue.get('ref', []), figures, tw, report)
        groups = tissue.get('groups') or []
        if not groups:
            report.error(tw, 'needs at least one group')

        # Pass 1: reactions named one by one.
        explicit = {}
        parsed = []
        for j, group in enumerate(groups):
            gw = f'{tw} group {j + 1}'
            for key in group:
                if key not in GROUP_KEYS:
                    report.error(gw, f'unknown key "{key}"')
            state = group.get('state')
            if state not in STATES:
                report.error(gw, f'"state" must be one of {", ".join(STATES)}')
                parsed.append(None)
                continue
            check_text(group.get('title'), f'{gw} title', report)
            check_text(group.get('why'), f'{gw} why', report)
            if not group.get('ref'):
                report.error(gw, 'needs a textbook reference')
            else:
                check_refs(group.get('ref'), figures, gw, report)
            pws = string_list(group.get('pathways'), gw, 'pathways', report)
            comps = string_list(group.get('compartments'), gw, 'compartments', report)
            rxs = string_list(group.get('reactions'), gw, 'reactions', report)
            if not (pws or comps or rxs):
                report.error(gw, 'name some pathways, compartments or reactions')
            for p in pws:
                if p not in pathway_ids:
                    report.error(gw, f'pathway "{p}" does not exist')
            for c in comps:
                if c not in compartment_ids:
                    report.error(gw, f'compartment "{c}" does not exist')
            for rid in rxs:
                if rid not in equation:
                    report.error(gw, f'reaction {rid} is not drawn on any map')
                elif rid in explicit:
                    report.error(gw, f'reaction {rid} is already listed in group {explicit[rid][1] + 1}')
                else:
                    explicit[rid] = (state, j)
            skip = string_list(group.get('except'), gw, 'except', report)
            if skip and not (pws or comps):
                report.error(gw, '"except" only applies to pathway or compartment groups')
            for rid in skip:
                if rid not in equation:
                    report.error(gw, f'reaction {rid} in "except" is not drawn on any map')
                elif rid in rxs:
                    report.error(gw, f'reaction {rid} is both listed and excepted')
                elif pathway_of.get(rid) not in pws and not (compartments_of(equation[rid]) & set(comps)):
                    report.error(gw, f'reaction {rid} in "except" is not in this group\'s pathways or compartments')
            parsed.append((state, set(pws), set(comps), set(skip)))

        # Pass 2: pathway and compartment groups, for reactions not named one by one.
        final = dict(explicit)
        for j, entry in enumerate(parsed):
            if not entry:
                continue
            state, pws, comps, skip = entry
            if not (pws or comps):
                continue
            for rid, participants in equation.items():
                if rid in explicit or rid in skip:
                    continue
                if pathway_of.get(rid) not in pws and not (compartments_of(participants) & comps):
                    continue
                if rid in final and final[rid][0] != state:
                    report.error(f'{tw} group {j + 1}',
                                 f'{rid} is "{state}" here but "{final[rid][0]}" in group {final[rid][1] + 1}; '
                                 f'list it by id in one of them')
                    continue
                final.setdefault(rid, (state, j))

        compiled = []
        for j, group in enumerate(groups):
            if not parsed[j]:
                continue
            members = [rid for rid in equation if final.get(rid, (None, None))[1] == j]
            if not members:
                report.error(f'{tw} group {j + 1}', 'no reaction is left in this group')
            compiled.append({'state': group['state'], 'title': group.get('title'), 'why': group.get('why'),
                             'ref': group.get('ref', []), 'reactions': members})
        out.append({'id': tid, 'title': tissue.get('title'), 'role': tissue.get('role'),
                    'summary': tissue.get('summary'), 'ref': tissue.get('ref', []), 'groups': compiled})
    return out
