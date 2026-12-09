#!/usr/bin/env python3
"""Render the final report from report/report.src.md and the project data.

The prose is written by hand in report/report.src.md. Numbers and the sections
that restate the network (growth steps, key enzymes, shared regulatory signals,
metabolites where pathways meet, cases, tracer experiments, energy ledgers) are
generated from the bundle that tools/build.py writes for the web page, so the
report says exactly what the page shows.

Template syntax:
    {{stat.reactions}}            a number from the build summary
    {{member.siyuanj.name}}       a name or student number from the members file
    <!-- gen:stages -->           a generated block (on a line of its own)
    ![Caption](fig/name.png)      a figure from report/fig/ (made by tools/report_figures.mjs),
                                  copied next to the rendered report

Names and student numbers are read from report/members.local.json, which is
git-ignored, for example {"siyuanj": {"name": "...", "id": "..."}}. Without it
the member table keeps visible placeholders.

    python3 tools/report.py              # build, then write dist/report/report.md
    python3 tools/report.py --no-build   # reuse the current web/data.js
    python3 tools/report.py --final      # also fail on TODO marks or missing members
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'report' / 'report.src.md'
MEMBERS = ROOT / 'report' / 'members.local.json'
OUT = ROOT / 'dist' / 'report' / 'report.md'
DATA_JS = ROOT / 'web' / 'data.js'

# The same signal is written with a tissue or mechanism qualifier in some reaction notes
# ("AMP (muscle)", "Glucagon (cAMP)"); these are counted as one signal in the shared-signal table.
# The per-reaction wording stays in the key-enzyme table.
SIGNAL_GROUPS = {
    'Glucagon': 'Glucagon',
    'Glucagon, epinephrine': 'Glucagon',
    'Glucagon (cAMP)': 'Glucagon',
    'Glucagon (cAMP, PKA)': 'Glucagon',
    'Glucagon (PKA phosphorylation, liver L isozyme)': 'Glucagon',
    'AMP (muscle)': 'AMP',
    'Ca²⁺ (muscle)': 'Ca²⁺',
    'G6P': 'Glucose 6-phosphate',
}
# Metabolites that meet at least this many pathways are listed as junctions.
HUB_MIN_PATHWAYS = 3
# Pathways that only move a metabolite across a membrane do not count as a meeting of pathways.
NOT_A_PATHWAY = {'transport', 'shuttle'}
ACT_NAMES = {'prologue': 'Prologue', 'catabolism': 'Breaking down', 'anabolism': 'Building up',
             'integration': 'Integration'}


def en(obj):
    """English text of a {"en", "zh"} object; plain strings pass through."""
    if isinstance(obj, dict):
        return obj.get('en') or ''
    return '' if obj is None else str(obj)


def cell(text):
    """Make text safe for one Markdown table cell."""
    return str(text).replace('|', '\\|').replace('\n', ' ').strip()


def split_id(bigg):
    m = re.match(r'^(.*)_([a-z])$', bigg)
    return m.group(1) if m else bigg


def is_activation(entry):
    return str(entry.get('effect', '')).startswith('a')


def load_bundle():
    text = DATA_JS.read_text(encoding='utf-8')
    return json.loads(text[text.index('{'):text.rindex('}') + 1])


class Report:
    def __init__(self, data, members):
        self.D = data
        self.members = members
        self.stats = data['build']['stats']
        self.pathways = {p['id']: p for p in data['meta']['pathways']}
        self.ann = {rid: a for rid, a in data['reactions'].items() if not a.get('hidden')}
        self.mets = data['metabolites']
        # rid -> participants, from the maps actually drawn (a reaction may appear in two modules)
        self.equation = {}
        for module in data['modules']:
            for rx in module['reactions']:
                if rx['id'] in self.ann:
                    self.equation.setdefault(rx['id'], rx['mets'])
        self.stage_order = {s['id']: i for i, s in enumerate(data['stages'])}
        self.missing = []

    # ---------- small helpers ----------
    def pathway_name(self, pid):
        return en(self.pathways.get(pid, {})) or pid

    def enzyme(self, rid):
        e = self.ann[rid].get('enzyme') or {}
        return e.get('short') or e.get('en') or rid

    def met_name(self, uid):
        m = self.mets.get(uid) or {}
        return m.get('label') or m.get('en') or uid

    def refs(self, refs):
        return '; '.join(refs or [])

    def short_eq(self, rid):
        """Main substrates → main products, leaving out cofactors (and anything on both sides)."""
        mets = self.equation.get(rid) or []
        sides = {-1: [], 1: []}
        for m in mets:
            uid = split_id(m['b'])
            side = sides[-1 if m['c'] < 0 else 1]
            if uid not in side:
                side.append(uid)
        both = set(sides[-1]) & set(sides[1])
        main = {k: [u for u in v if u not in both and not (self.mets.get(u) or {}).get('currency')]
                for k, v in sides.items()}
        if not main[-1] or not main[1]:
            main = {k: [u for u in v if u not in both] for k, v in sides.items()}
        return ' → '.join(' + '.join(self.met_name(u) for u in main[k]) for k in (-1, 1))

    @staticmethod
    def atoms(names):
        """C1, C2, C3, C4 → C1–C4; other atom names are kept as they are."""
        nums = [int(a[1:]) for a in names if re.fullmatch(r'C\d+', a)]
        if len(names) > 3 and len(nums) == len(names) and nums == list(range(nums[0], nums[0] + len(nums))):
            return f'C{nums[0]}–C{nums[-1]}'
        return ', '.join(names)

    def reactions_in_order(self, rids):
        return sorted(rids, key=lambda r: (self.stage_order.get(self.ann[r].get('stage'), 99),
                                           self.ann[r].get('pathway') or '', self.enzyme(r)))

    # ---------- generated blocks ----------
    def gen_scope(self):
        s = self.stats
        regulated = [r for r, a in self.ann.items() if a.get('regulation')]
        n_reg = sum(len(self.ann[r]['regulation']) for r in regulated)
        n_key = sum(1 for a in self.ann.values() if a.get('key'))
        rows = [
            ('Modules (maps)', s['modules']),
            ('Reactions (fully annotated: enzyme, EC, pathway, growth step, textbook reference)',
             f"{s['reactions']} ({s['reactions_complete']})"),
            ('Reactions whose element balance is checked by script', s['balanced']),
            ('Metabolites (with a structural formula)', f"{s['metabolites']} ({s['structures']})"),
            ('Key enzymes / regulated reactions / regulatory interactions', f'{n_key} / {len(regulated)} / {n_reg}'),
            ('Growth steps', len(self.D['stages'])),
            ('Cases ready (planned)', f"{s['cases_ready']} ({s['cases_total']})"),
            ('Isotope-tracing presets (expected results checked by script)',
             f"{s['tracing_presets']} ({s['tracing_expectations']})"),
            ('Energy ledgers (matching a textbook equation or ATP yield)', f"{s['ledgers']} ({s['ledgers_textbook']})"),
            ('Tissue profiles (reactions marked)', f"{s['tissues']} ({s['tissue_marks']})"),
            ('Word roots used to split enzyme and metabolite names', s['roots_used']),
            ('Course keywords found in the network', f"{s['coverage_covered']} / {s['coverage_total']}"),
            ('Course pathway checklist covered', f"{s['pathways_covered']} / {s['pathways_total']}"),
            ('Standalone pages by group members', s['extras']),
        ]
        out = ['| Item | Count |', '|---|---:|']
        out += [f'| {cell(a)} | {cell(b)} |' for a, b in rows]
        return '\n'.join(out)

    def gen_stages(self):
        by_stage = defaultdict(list)
        for rid, a in self.ann.items():
            by_stage[a.get('stage')].append(rid)
        out = []
        for st in self.D['stages']:
            rids = by_stage.get(st['id'], [])
            keys = list(dict.fromkeys(self.enzyme(r) for r in self.reactions_in_order(rids) if self.ann[r].get('key')))
            chapters = ', '.join(st.get('chapters') or [])
            out.append(f"#### Step {st['id']}. {en(st['title'])}")
            out.append('')
            # The prologue (currencies) and the closing integration step (organs) have no reactions of their own.
            count = (f'{len(rids)} reactions drawn' if rids else
                     '' if st.get('act') in ('prologue', 'integration') else 'no reactions drawn yet')
            meta = [ACT_NAMES.get(st.get('act'), st.get('act') or ''), chapters, count]
            out.append('*' + ' · '.join(x for x in meta if x) + '*')
            out.append('')
            for label, field in (('Need', 'need'), ('Adds', 'adds'), ('Connects', 'connects'),
                                 ('Conflict', 'conflict'), ('Resolution', 'resolution')):
                if en(st.get(field)):
                    out.append(f'- **{label}.** {en(st[field])}')
            if keys:
                out.append(f"- **Key enzymes on the map.** {', '.join(keys)}")
            if st.get('hubs'):
                out.append(f"- **Junctions.** {', '.join(self.met_name(u) for u in st['hubs'])}")
            if st.get('ref'):
                out.append(f"- **Textbook.** {self.refs(st['ref'])}")
            out.append('')
        return '\n'.join(out).rstrip()

    def gen_key_enzymes(self):
        rids = self.reactions_in_order([r for r, a in self.ann.items() if a.get('key') or a.get('regulation')])
        out = ['| Step | Enzyme | Reaction | EC | Pathway | Activated by | Inhibited by | Mode | Textbook |',
               '|---:|---|---|---|---|---|---|---|---|']
        for rid in rids:
            a = self.ann[rid]
            reg = a.get('regulation') or []
            act = ', '.join(r['effector'] for r in reg if is_activation(r)) or '–'
            inh = ', '.join(r['effector'] for r in reg if not is_activation(r)) or '–'
            modes = ', '.join(sorted({r.get('mode') for r in reg if r.get('mode')})) or '–'
            star = '★ ' if a.get('key') else ''
            out.append(f"| {a.get('stage')} | {cell(star + self.enzyme(rid))} | {cell(self.short_eq(rid))} | "
                       f"{cell(a.get('ec') or '–')} | "
                       f"{cell(self.pathway_name(a.get('pathway')))} | {cell(act)} | {cell(inh)} | {cell(modes)} | "
                       f"{cell(self.refs(a.get('ref')))} |")
        return '\n'.join(out)

    def gen_signals(self):
        hits = defaultdict(dict)  # signal -> rid -> set of effects
        for rid, a in self.ann.items():
            for r in a.get('regulation') or []:
                name = SIGNAL_GROUPS.get(r['effector'], r['effector'])
                hits[name].setdefault(rid, set()).add('+' if is_activation(r) else '-')
        rows = [(name, by_rx) for name, by_rx in hits.items() if len(by_rx) >= 2]
        # Signals that push some steps up and others down come first: they are the coordinating ones.
        rows.sort(key=lambda x: (-(any('+' in e for e in x[1].values()) and any('-' in e for e in x[1].values())),
                                 -len(x[1]), x[0]))
        out = ['| Signal | Activates | Inhibits |', '|---|---|---|']
        for name, by_rx in rows:
            def side(sign):
                items = list(dict.fromkeys(f'{self.enzyme(r)} ({self.pathway_name(self.ann[r].get("pathway"))})'
                             for r in self.reactions_in_order([r for r, e in by_rx.items() if sign in e])))
                return '; '.join(items) or '–'
            out.append(f'| {cell(name)} | {cell(side("+"))} | {cell(side("-"))} |')
        return '\n'.join(out)

    def gen_hubs(self):
        seen = defaultdict(set)
        for rid, mets in self.equation.items():
            pid = self.ann[rid].get('pathway')
            if pid in NOT_A_PATHWAY:
                continue
            for m in mets:
                uid = split_id(m['b'])
                if not (self.mets.get(uid) or {}).get('currency'):
                    seen[uid].add(pid)
        hubs = sorted(((u, p) for u, p in seen.items() if len(p) >= HUB_MIN_PATHWAYS),
                      key=lambda x: (-len(x[1]), self.met_name(x[0])))
        order = {p['id']: i for i, p in enumerate(self.D['meta']['pathways'])}
        out = ['| Metabolite | Pathways | Which |', '|---|---:|---|']
        for uid, pids in hubs:
            names = ', '.join(self.pathway_name(p) for p in sorted(pids, key=lambda p: order.get(p, 99)))
            out.append(f'| {cell(self.met_name(uid))} | {len(pids)} | {cell(names)} |')
        return '\n'.join(out)

    def gen_cases(self):
        out = ['| Case | What happens in the network | Steps | Sources |', '|---|---|---:|---|']
        todo = []
        for c in self.D['cases']:
            if c.get('status') != 'ready':
                todo.append(en(c.get('title')))
                continue
            out.append(f"| {cell(en(c.get('title')))} | {cell(en(c.get('summary')))} | {len(c.get('steps') or [])} | "
                       f"{cell(self.refs(c.get('ref')))} |")
        if todo:
            out += ['', f"Still being written by the group: {'; '.join(todo)}."]
        return '\n'.join(out)

    def gen_presets(self):
        out = ['| Experiment | Label | Textbook source | Conclusions checked |', '|---|---|---|---:|']
        for p in self.D['tracing']['presets']:
            label = '; '.join(f"{self.met_name(split_id(x['met']))} {self.atoms(x.get('atoms') or [])}"
                              for x in p.get('label') or [])
            out.append(f"| {cell(en(p.get('title')))} | {cell(label)} | {cell(en(p.get('source')))} | "
                       f"{len(p.get('expect') or [])} |")
        return '\n'.join(out)

    def gen_ledgers(self):
        def fmt(x):
            x = float(x)
            return str(int(x)) if x == int(x) else f'{x:g}'
        out = [en(self.D['ledgers'].get('about')), '', 'Negative numbers are costs.', '',
               '| Route | ATP equivalents | NADPH | Checked against |', '|---|---:|---:|---|']
        for r in self.D['ledgers']['routes']:
            e = r.get('energy') or {}
            atp = fmt(e['low']) if e.get('low') == e.get('high') else f"{fmt(e['low'])} to {fmt(e['high'])}"
            check = []
            if (r.get('expect') or {}).get('matches'):
                check.append('equation ' + self.refs(r['expect'].get('ref')))
            if r.get('expect_atp'):
                check.append('ATP yield ' + self.refs(r['expect_atp'].get('ref')))
            out.append(f"| {cell(en(r.get('title')))} | {atp} | {fmt(e.get('nadph', 0))} | {cell('; '.join(check) or '–')} |")
        return '\n'.join(out)

    # ---------- template ----------
    def placeholder(self, m):
        kind, _, rest = m.group(1).partition('.')
        if kind == 'stat' and rest in self.stats:
            return str(self.stats[rest])
        if kind == 'member':
            handle, _, field = rest.rpartition('.')
            value = (self.members.get(handle) or {}).get(field)
            if value:
                return str(value)
            self.missing.append(rest)
            return f'[{handle} {field}]'
        raise KeyError(f'unknown placeholder {{{{{m.group(1)}}}}}')

    def render(self, src):
        # The note at the top of the source is for whoever edits it, not for the reader.
        if src.startswith('<!--\n'):
            src = src[src.index('-->') + 3:].lstrip('\n')
        blocks = {name[4:]: getattr(self, name) for name in dir(self) if name.startswith('gen_')}

        def block(m):
            name = m.group(1)
            if name not in blocks:
                raise KeyError(f'unknown block <!-- gen:{name} -->')
            return blocks[name]()
        text = re.sub(r'^<!-- gen:([a-z_]+) -->$', block, src, flags=re.M)
        return re.sub(r'\{\{([a-z_]+(?:\.[A-Za-z0-9_-]+)+)\}\}', self.placeholder, text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--no-build', action='store_true', help='reuse web/data.js instead of running build.py')
    parser.add_argument('--final', action='store_true', help='fail on TODO marks or missing member details')
    args = parser.parse_args()

    if not args.no_build:
        run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build.py'), '--quiet'],
                             capture_output=True, text=True, cwd=ROOT)
        if run.returncode != 0 or not run.stdout.strip().endswith('OK'):
            sys.stdout.write(run.stdout + run.stderr)
            print('build.py failed; the report was not written')
            return 1
    members = {}
    if MEMBERS.exists():
        members = json.loads(MEMBERS.read_text(encoding='utf-8'))

    rep = Report(load_bundle(), members)
    try:
        text = rep.render(SRC.read_text(encoding='utf-8'))
    except KeyError as err:
        print(f'error: {err.args[0]}')
        return 1
    todo = [i + 1 for i, line in enumerate(text.splitlines()) if 'TODO' in line]
    figures = sorted(set(re.findall(r'!\[[^\]]*\]\((fig/[^)\s]+)\)', text)))
    lost = [f for f in figures if not (SRC.parent / f).is_file()]
    if lost:
        print(f'error: figures missing from report/: {", ".join(lost)} (run node tools/report_figures.mjs)')
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding='utf-8')
    for f in figures:
        (OUT.parent / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SRC.parent / f, OUT.parent / f)
    print(f'wrote {OUT.relative_to(ROOT)} ({len(text.split())} words)')
    if rep.missing:
        print(f'  member details not filled in ({MEMBERS.relative_to(ROOT)}): {", ".join(sorted(set(rep.missing)))}')
    if todo:
        print(f'  TODO marks on lines {", ".join(map(str, todo))}')
    if args.final and (rep.missing or todo):
        print('not final')
        return 1
    print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
