"""Cell view: the network's reactions written into the compartments of a drawn cell.

data/cells.json lists cell types. Each cell has a background picture (web/img/cells/, drawn on a
frame of "frame" pixels) and regions on it. A region takes the reactions of one or more
compartment keys and has a shape:

    "rects": [[x0, y0, x1, y1], ...]   boxes inside a compartment; reactions are written there
    "line":  [[x0, y0], [x1, y1]]      a stretch of membrane; transporters sit on it as badges
    "rrect": [x0, y0, x1, y1, r]       a rounded membrane (an organelle's inner membrane)
    "arc":   [cx, cy, r, a0, a1]       a circular membrane, angles in degrees (0 = right, clockwise)

A compartment key is the set of compartments a reaction's metabolites are in, written in the
order of meta.json: "c" for the cytosol, "m" for the matrix, "cm" for a reaction between the two
(a transporter or a respiratory complex in the inner membrane), "ce" across the plasma membrane.
The exchange reactions at the model's boundary are never placed.

A cell may "hide" pathways or reactions (a list of entries, each with a reason and a textbook
reference), or keep "only" some pathways and reactions (one entry). "absent" panels list
compartments the cell does not have (the erythrocyte's mitochondria); their reactions are drawn
crossed out in a panel beside the cell. A reaction left without a
region is a warning, so a new compartment cannot slip out of the view unnoticed.
"""

import hashlib

KEYS = {'about', 'frame', 'cells'}
CELL_KEYS = {'id', 'title', 'role', 'summary', 'ref', 'tissue', 'image', 'hide', 'only', 'regions', 'absent'}
REGION_KEYS = {'comps', 'rects', 'line', 'rrect', 'arc', 'label'}
SHAPES = ('rects', 'line', 'rrect', 'arc')
FILTER_KEYS = {'pathways', 'reactions', 'why', 'ref'}
ABSENT_KEYS = {'comps', 'rect', 'title', 'why', 'ref'}


def compartment_key(participants, order):
    """'cm' for a reaction with metabolites in the cytosol and the matrix, in meta.json order."""
    letters = {p['bigg_id'].rsplit('_', 1)[1] for p in participants if '_' in p['bigg_id']}
    return ''.join(sorted(letters, key=lambda c: order.index(c) if c in order else len(order)))


def is_number_list(value, n):
    return (isinstance(value, list) and len(value) == n
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value))


def check_box(box, frame, where, report):
    if not is_number_list(box, 4):
        report.error(where, f'a box must be [x0, y0, x1, y1], got {box!r}')
        return False
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= frame[0] and 0 <= y0 < y1 <= frame[1]):
        report.error(where, f'box {box} is empty or outside the {frame[0]}x{frame[1]} frame')
        return False
    return True


def check_shape(region, frame, where, report):
    """Return the region's shape name, or None after reporting what is wrong."""
    present = [s for s in SHAPES if s in region]
    if len(present) != 1:
        report.error(where, f'give exactly one of {", ".join(SHAPES)}')
        return None
    shape = present[0]
    value = region[shape]
    ok = True
    if shape == 'rects':
        if not isinstance(value, list) or not value:
            report.error(where, '"rects" must be a non-empty list of boxes')
            return None
        ok = all(check_box(box, frame, where, report) for box in value)
    elif shape == 'line':
        if not (isinstance(value, list) and len(value) == 2 and all(is_number_list(p, 2) for p in value)):
            report.error(where, '"line" must be [[x0, y0], [x1, y1]]')
            return None
        ok = all(0 <= p[0] <= frame[0] and 0 <= p[1] <= frame[1] for p in value) and value[0] != value[1]
    elif shape == 'rrect':
        ok = is_number_list(value, 5) and check_box(value[:4], frame, where, report) and \
            0 <= value[4] <= min(value[2] - value[0], value[3] - value[1]) / 2
    elif shape == 'arc':
        ok = is_number_list(value, 5) and value[2] > 0 and value[3] < value[4] <= value[3] + 360
    if not ok:
        report.error(where, f'"{shape}" {value!r} is not a valid shape inside the frame')
        return None
    return shape


def check_filter(entry, kind, pathway_ids, equation, where, report, check_text, check_refs, figures):
    """Validate "hide" or "only"; return (pathways, reactions) as sets."""
    if entry is None:
        return set(), set()
    if not isinstance(entry, dict):
        report.error(where, f'"{kind}" must be an object')
        return set(), set()
    for key in entry:
        if key not in FILTER_KEYS:
            report.error(where, f'unknown key "{key}" in "{kind}"')
    pws = entry.get('pathways') or []
    rxs = entry.get('reactions') or []
    if not (pws or rxs):
        report.error(where, f'"{kind}" names no pathways or reactions')
    for p in pws:
        if p not in pathway_ids:
            report.error(where, f'pathway "{p}" in "{kind}" does not exist')
    for rid in rxs:
        if rid not in equation:
            report.error(where, f'reaction {rid} in "{kind}" is not drawn on any map')
    check_text(entry.get('why'), f'{where} {kind} why', report)
    if not entry.get('ref'):
        report.error(where, f'"{kind}" needs a textbook reference')
    else:
        check_refs(entry['ref'], figures, f'{where} {kind}', report)
    return set(pws), set(rxs)


def check_keys(comps, order, where, report):
    if not isinstance(comps, list) or not comps or not all(isinstance(c, str) and c for c in comps):
        report.error(where, '"comps" must be a non-empty list of compartment keys such as "c" or "cm"')
        return []
    good = []
    for key in comps:
        bad = [c for c in key if c not in order]
        if bad or len(set(key)) != len(key) or key != ''.join(sorted(key, key=order.index)):
            report.error(where, f'compartment key "{key}" must be compartment ids in the order of meta.json '
                                f'({"".join(order)})')
        else:
            good.append(key)
    return good


def validate(data, equation, pathway_of, skip, pathway_order, compartment_order, tissue_ids, image_dir,
             report, check_text, check_refs, figures):
    """Check every cell; return the bundle for the web page (or None when there are no cells).

    equation: {reaction id: participants} for every drawn reaction (insertion order is kept).
    pathway_of: {reaction id: pathway id} from the annotations.
    skip: reactions never placed (exchange reactions at the model's boundary, hidden ones).
    pathway_order: pathway ids in meta.json order; reactions are listed in this order.
    compartment_order: compartment ids in meta.json order.
    """
    where = 'cells.json'
    if not data:
        return None
    for key in data:
        if key not in KEYS:
            report.error(where, f'unknown key "{key}"')
    check_text(data.get('about'), f'{where} about', report)
    frame = data.get('frame')
    if not (is_number_list(frame, 2) and frame[0] > 0 and frame[1] > 0):
        report.error(where, '"frame" must be [width, height] in pixels')
        return None
    rank = {p: i for i, p in enumerate(pathway_order)}
    by_rank = lambda p: rank.get(p, len(rank))   # unknown pathways (already reported) sort last
    placeable = [rid for rid in equation if rid not in skip]
    placeable.sort(key=lambda rid: rank.get(pathway_of.get(rid), len(rank)))   # stable: keeps map order
    key_of = {rid: compartment_key(equation[rid], compartment_order) for rid in placeable}

    out = []
    seen = set()
    for i, cell in enumerate(data.get('cells') or []):
        cid = cell.get('id') if isinstance(cell, dict) else None
        if not isinstance(cid, str) or not cid:
            report.error(where, f'cell {i + 1} needs an "id"')
            continue
        cw = f'{where} {cid}'
        if cid in seen:
            report.error(cw, 'duplicate cell id')
            continue
        seen.add(cid)
        for key in cell:
            if key not in CELL_KEYS:
                report.error(cw, f'unknown key "{key}"')
        for key in ('title', 'role', 'summary'):
            check_text(cell.get(key), f'{cw} {key}', report)
        if not cell.get('ref'):
            report.error(cw, 'needs a textbook reference')
        else:
            check_refs(cell['ref'], figures, cw, report)
        tissue = cell.get('tissue')
        if tissue is not None and tissue not in tissue_ids:
            report.error(cw, f'tissue "{tissue}" is not in data/tissues.json')
        image = cell.get('image')
        version = None
        if not isinstance(image, str) or '/' in image or not (image_dir / image).is_file():
            report.error(cw, f'image "{image}" is not a file in web/img/cells/')
        else:
            version = hashlib.sha256((image_dir / image).read_bytes()).hexdigest()[:10]
        if 'hide' in cell and 'only' in cell:
            report.error(cw, 'give "hide" or "only", not both')
        hides = cell.get('hide') or []
        if not isinstance(hides, list):
            report.error(cw, '"hide" must be a list of entries')
            hides = []
        hide_pws, hide_rxs, filters = set(), set(), []
        for entry in hides:
            pws, rxs = check_filter(entry, 'hide', rank, equation, cw, report, check_text, check_refs, figures)
            hide_pws |= pws
            hide_rxs |= rxs
            filters.append({'type': 'hide', 'pathways': sorted(pws, key=by_rank), 'reactions': sorted(rxs),
                            'why': entry.get('why'), 'ref': entry.get('ref', [])})
        only = cell.get('only')
        if only is not None and not isinstance(only, dict):
            report.error(cw, '"only" must be an object')
            only = None
        only_pws, only_rxs = check_filter(only, 'only', rank, equation, cw, report, check_text, check_refs, figures)
        if only:
            filters.append({'type': 'only', 'pathways': sorted(only_pws, key=by_rank), 'reactions': sorted(only_rxs),
                            'why': only.get('why'), 'ref': only.get('ref', [])})

        def shown(rid):
            if only is not None:
                return pathway_of.get(rid) in only_pws or rid in only_rxs
            return pathway_of.get(rid) not in hide_pws and rid not in hide_rxs

        members = [rid for rid in placeable if shown(rid)]
        owner = {}
        regions = []
        for j, region in enumerate(cell.get('regions') or []):
            rw = f'{cw} region {j + 1}'
            if not isinstance(region, dict):
                report.error(rw, 'must be an object')
                continue
            for key in region:
                if key not in REGION_KEYS:
                    report.error(rw, f'unknown key "{key}"')
            keys = check_keys(region.get('comps'), compartment_order, rw, report)
            shape = check_shape(region, frame, rw, report)
            if 'label' in region:
                check_text(region['label'], f'{rw} label', report)
            for key in keys:
                if key in owner:
                    report.error(rw, f'compartment key "{key}" is already placed by {owner[key]}')
                owner.setdefault(key, f'region {j + 1}')
            if shape:
                regions.append({'comps': keys, 'shape': shape, 'geom': region[shape], 'label': region.get('label'),
                                'reactions': [rid for rid in members if key_of[rid] in keys]})
        if not regions:
            report.error(cw, 'needs at least one region')
        absent = []
        for j, panel in enumerate(cell.get('absent') or []):
            aw = f'{cw} absent {j + 1}'
            if not isinstance(panel, dict):
                report.error(aw, 'must be an object')
                continue
            for key in panel:
                if key not in ABSENT_KEYS:
                    report.error(aw, f'unknown key "{key}"')
            keys = check_keys(panel.get('comps'), compartment_order, aw, report)
            check_box(panel.get('rect'), frame, aw, report)
            check_text(panel.get('title'), f'{aw} title', report)
            check_text(panel.get('why'), f'{aw} why', report)
            if not panel.get('ref'):
                report.error(aw, 'needs a textbook reference')
            else:
                check_refs(panel['ref'], figures, aw, report)
            for key in keys:
                if key in owner:
                    report.error(aw, f'compartment key "{key}" is already placed by {owner[key]}')
                owner.setdefault(key, f'absent panel {j + 1}')
            absent.append({'comps': keys, 'rect': panel.get('rect'), 'title': panel.get('title'),
                           'why': panel.get('why'), 'ref': panel.get('ref', []),
                           'reactions': [rid for rid in members if key_of[rid] in keys]})
        unplaced = [rid for rid in members if key_of[rid] not in owner]
        if unplaced:
            keys = sorted({key_of[rid] for rid in unplaced})
            report.warn(cw, f'{len(unplaced)} reaction(s) in compartments {", ".join(keys)} have no region: '
                            f'{", ".join(unplaced[:6])}{" ..." if len(unplaced) > 6 else ""}')
        out.append({'id': cid, 'title': cell.get('title'), 'role': cell.get('role'), 'summary': cell.get('summary'),
                    'ref': cell.get('ref', []), 'tissue': tissue,
                    'image': f'img/cells/{image}' + (f'?v={version}' if version else ''), 'file': image,
                    'filters': filters, 'regions': regions, 'absent': absent,
                    'placed': sum(len(r['reactions']) for r in regions)})
    if not out:
        return None
    return {'about': data.get('about'), 'frame': frame, 'cells': out}


def inline_images(bundle, image_dir):
    """{cell id: data: URL} so the single-file page needs no image files next to it."""
    import base64
    types = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'}
    out = {}
    for cell in (bundle or {}).get('cells', []):
        path = image_dir / cell['file']
        kind = types.get(path.suffix.lower())
        if kind and path.is_file():
            out[cell['id']] = f'data:{kind};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
    return out
