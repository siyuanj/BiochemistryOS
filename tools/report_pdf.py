#!/usr/bin/env python3
"""Build the PDF report from report/paper/report.tex and the project data.

The report is typeset with the ElegantPaper class by tectonic. The prose and the hand-drawn
schematics are in report/paper/report.tex; the screenshots are the panels that
tools/report_figures.mjs --set paper writes to report/paper/fig/. This script writes everything
that restates the network, so the PDF says exactly what the web page shows:

    gen/data.tex        \\stat{...} numbers, \\member{...}{...} names, pathway colors
    gen/legend.tex      the pathway color key under the whole-network panel
    gen/growth.tex      reactions on the map after each growth step
    gen/regmatrix.tex   signals x enzymes: who activates or inhibits what
    gen/hubs.tex        metabolites shared by three or more pathways
    gen/steps.tex       the table of the thirteen growth steps
    gen/stepcard.tex    one growth step told in its five questions (Figure 3b)
    gen/enzyme.tex      one key enzyme with its regulation (Figure 2c)
    gen/trace.tex       where the label of one tracing experiment goes (Figure 6b)
    gen/ledger.tex      one energy ledger: net equation and ATP count (Figure 6c)
    gen/case.tex        one case: what runs faster or slower, what piles up (Figure 6d)
    gen/paths.tex       two routes of the path finder, metabolite by metabolite (Figure 5b, c)
    gen/pairs.tex       enzymes that work against each other, with their signals (Figure 4b)

Names and student numbers come from report/members.local.json (git-ignored), so the build
directory and the PDF stay under dist/, which is not in Git either.

    python3 tools/report_pdf.py              # build the data, then write dist/report/BiochemistryOS-report.pdf
    python3 tools/report_pdf.py --no-build   # reuse the current web/data.js
    python3 tools/report_pdf.py --final      # also fail on TODO marks or missing member details

Needs tectonic (https://tectonic-typesetting.github.io); it downloads the LaTeX packages it needs.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import (ACT_NAMES, HUB_MIN_PATHWAYS, NOT_A_PATHWAY, SIGNAL_GROUPS, Report, en,  # noqa: E402
                    is_activation, load_bundle, split_id)

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / 'report' / 'paper'
SRC = SRC_DIR / 'report.tex'
MEMBERS = ROOT / 'report' / 'members.local.json'
BUILD = ROOT / 'dist' / 'report' / 'paper'
OUT = ROOT / 'dist' / 'report' / 'BiochemistryOS-report.pdf'

# Short pathway names for figures, where the full names do not fit.
PW_SHORT = {
    'glycolysis': 'Glycolysis', 'fermentation': 'Fermentation', 'ppp': 'Pentose phosphate pathway',
    'pdh_tca': 'PDH, citric acid cycle', 'glyoxylate': 'Glyoxylate cycle', 'oxphos': 'Oxidative phosphorylation',
    'shuttle': 'Shuttles', 'beta_oxidation': 'Fat oxidation, ketone bodies',
    'aa_catabolism': 'Amino acid catabolism, urea', 'photosynthesis': 'Photosynthesis, Calvin cycle',
    'gluconeogenesis': 'Gluconeogenesis', 'glycogen': 'Glycogen', 'lipid_synthesis': 'Lipid synthesis',
    'aa_synthesis': 'N fixation, amino acid synthesis', 'nucleotide': 'Nucleotide synthesis',
    'phosphagen': 'Phosphocreatine', 'transport': 'Membrane transport',
}
# What each growth step adds, in two or three words (the full titles are in the steps table).
STAGE_SHORT = {
    0: 'currencies', 1: 'glycolysis', 2: 'pentose phosphate', 3: 'citric acid cycle', 4: 'respiratory chain',
    5: 'fat oxidation', 6: 'amino acids, urea', 7: 'photosynthesis', 8: 'gluconeogenesis', 9: 'glycogen',
    10: 'lipid synthesis', 11: 'amino acids, nucleotides', 12: 'organs, hormones',
}
# The regulation matrix (Figure 4a) sorts enzymes into the side of metabolism they serve. A pathway's
# kind decides, except for the reactions listed here: glycogen metabolism holds both directions, and
# PFK-2 / FBPase-2 make and remove the signal fructose 2,6-bisphosphate rather than carry flux.
BREAKDOWN_PATHWAYS = {'glycolysis', 'fermentation', 'ppp', 'pdh_tca', 'oxphos', 'beta_oxidation', 'aa_catabolism'}
SIDE_OF = {'GLYP': 'breakdown', 'GLYS': 'synthesis', 'PFK26': 'switch', 'FBP26': 'switch'}
SIDES = [('breakdown', 'Breakdown and oxidation', 'sideA'), ('switch', 'F2,6BP switch', 'sideS'),
         ('synthesis', 'Synthesis and storage', 'sideB')]
# Rows of the matrix, grouped by what kind of signal it is. A signal not listed goes under "Other".
SIGNAL_CLASSES = [
    ('Hormones and kinases', ['Insulin', 'Glucagon', 'AMPK', 'Ca²⁺']),
    ('Energy charge and redox', ['ATP', 'ADP', 'AMP', 'NADH', 'Pi']),
    ('Pathway intermediates', ['Fructose 2,6-bisphosphate', 'Citrate', 'Acetyl-CoA', 'Malonyl-CoA',
                               'Glucose 6-phosphate', 'Xylulose 5-phosphate', 'Succinyl-CoA']),
    ('End products', ['GMP', 'dATP']),
    ('Light (plants)', ['Reduced thioredoxin']),
]
# Shown although it acts on one enzyme only: the textbook's example of synthesis switching oxidation off.
SIGNAL_ALWAYS = {'Malonyl-CoA'}
MATRIX_WIDTH = 14.5  # cm, row labels included; the slanted column heads need room at the right
# Left out of the matrix: a drug, not a signal of the cell.
SIGNAL_SKIP = {'Allopurinol (oxypurinol)'}
SIGNAL_LABEL = {'Reduced thioredoxin': 'Thioredoxin (reduced)'}
# Names short enough for a chip.
SIGNAL_SHORT = {'Fructose 2,6-bisphosphate': 'F2,6BP'}
GENERATED = '% Generated by tools/report_pdf.py; do not edit.'

# The examples worked out in the figures.
CARD_STAGE = 8                    # gluconeogenesis: the clearest conflict and resolution
CARD_ENZYME = 'PFK'               # PFK-1
CARD_PRESET = 'glc1'              # [1-14C]glucose, Chapter 16 Problem 18
CARD_LEDGER = 'glucose_oxidation'
CARD_CASE = 'diabetes'
# A reaction whose short label on the map says nothing without its neighbors.
CHIP_NAME = {'FAOXC140': 'β oxidation, six more rounds'}
# Pairs of enzymes that work against each other (Figure 4b): the side that breaks down or oxidizes,
# then the side that builds or stores, each with the name of what it does.
OPPOSING = [
    ('Glycolysis', 'PFK', 'Gluconeogenesis', 'FBP'),
    ('Glycogen breakdown', 'GLYP', 'Glycogen synthesis', 'GLYS'),
    ('Fatty acid oxidation', 'C160CPT1', 'Fatty acid synthesis', 'ACCOAC'),
]
# The path finder's routes, saved by tools/report_figures.mjs next to their pictures: macro name -> file.
PATH_ROUTES = {'pathala': 'f5b-ala-glc', 'pathpalm': 'f5c-glc-palm'}
# Compartments named on a route; the cytosol is the default and is not named.
COMPARTMENT_SHORT = {'m': 'mito', 'r': 'ER', 'x': 'perox', 'h': 'stroma', 'u': 'lumen', 'e': 'blood'}
# ATP per pair of electrons, as the textbook counts them (Table 19-5, p. 759).
ATP_PER_NADH, ATP_PER_FADH2, ATP_PER_CYTOSOLIC_NADH = 2.5, 1.5, (1.5, 2.5)

SUB = dict(zip('₀₁₂₃₄₅₆₇₈₉ₘ', '0123456789m'))
SUP = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻', '0123456789+-'))
TEX = {
    '\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}',
    '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
    '→': r'$\rightarrow$', '←': r'$\leftarrow$', '⇌': r'$\rightleftharpoons$', '↔': r'$\leftrightarrow$',
    '×': r'$\times$', '≈': r'$\approx$', '≥': r'$\geq$', '≤': r'$\leq$', '−': r'$-$', '·': r'\textperiodcentered{}',
    'α': r'$\alpha$', 'β': r'$\beta$', 'γ': r'$\gamma$', 'δ': r'$\delta$', 'Δ': r'$\Delta$', 'ν': r'$\nu$',
    '⊕': r'$\oplus$', '⊖': r'$\ominus$', '★': r'$\bigstar$', '✓': r'$\checkmark$', '✕': r'$\times$',
}


def tex(text):
    """Escape text for LaTeX; Unicode sub- and superscripts, Greek letters and arrows become commands."""
    out = []
    s = str(text)
    i = 0
    while i < len(s):
        ch = s[i]
        for table, cmd in ((SUB, 'textsubscript'), (SUP, 'textsuperscript')):
            if ch in table:
                j = i
                while j < len(s) and s[j] in table:
                    j += 1
                run = ''.join(table[c] for c in s[i:j]).replace('-', r'$-$')
                out.append(f'\\{cmd}{{{run}}}')
                i = j
                break
        else:
            out.append(TEX.get(ch, ch))
            i += 1
    return ''.join(out)


def define(name, value):
    """A LaTeX macro that holds one generated value."""
    return f'\\def\\{name}{{{value}}}'


def hexcolor(value):
    return value.lstrip('#').upper()


class Paper(Report):
    """The generated parts of the PDF report."""

    def __init__(self, data, members):
        super().__init__(data, members)
        self.order = {p['id']: i for i, p in enumerate(data['meta']['pathways'])}
        self.by_stage = defaultdict(list)
        for rid, a in self.ann.items():
            self.by_stage[a.get('stage')].append(rid)
        self.by_pathway = defaultdict(list)
        for rid, a in self.ann.items():
            self.by_pathway[a.get('pathway')].append(rid)
        # Counts take every reaction of the network, also the few that are kept for the equations and
        # not drawn on the map, so that they add up to the number of reactions the report states.
        self.n_stage = Counter(a.get('stage') for a in data['reactions'].values())
        self.n_pathway = Counter(a.get('pathway') for a in data['reactions'].values())

    # ---------- data shared by figures ----------
    def signals(self):
        """signal -> {rid: set of '+'/'-'}, with the same grouping of names as the Markdown report."""
        hits = defaultdict(dict)
        for rid, a in self.ann.items():
            for r in a.get('regulation') or []:
                name = SIGNAL_GROUPS.get(r['effector'], r['effector'])
                hits[name].setdefault(rid, set()).add('+' if is_activation(r) else '-')
        return hits

    def hubs(self):
        """[(metabolite, set of pathways)] for metabolites shared by several pathways, most shared first."""
        seen = defaultdict(set)
        for rid, mets in self.equation.items():
            pid = self.ann[rid].get('pathway')
            if pid in NOT_A_PATHWAY:
                continue
            for m in mets:
                uid = split_id(m['b'])
                if not (self.mets.get(uid) or {}).get('currency'):
                    seen[uid].add(pid)
        return sorted(((u, p) for u, p in seen.items() if len(p) >= HUB_MIN_PATHWAYS),
                      key=lambda x: (-len(x[1]), self.met_name(x[0])))

    def side(self, rid):
        if rid in SIDE_OF:
            return SIDE_OF[rid]
        return 'breakdown' if self.ann[rid].get('pathway') in BREAKDOWN_PATHWAYS else 'synthesis'

    # ---------- gen/data.tex ----------
    def gen_data(self):
        s = dict(self.stats)
        regulated = [r for r, a in self.ann.items() if a.get('regulation')]
        shown = self.matrix_rows()
        s.update({
            'key_enzymes': sum(1 for a in self.ann.values() if a.get('key')),
            'regulated': len(regulated),
            'regulation_entries': sum(len(self.ann[r]['regulation']) for r in regulated),
            'stages': len(self.D['stages']),
            'pathways': len([p for p in self.D['meta']['pathways'] if self.by_pathway.get(p['id'])]),
            'hubs': len(self.hubs()),
            'signals_shared': len([n for n, by in self.signals().items() if len(by) >= 2]),
            'matrix_signals': len(shown),
            'matrix_enzymes': len(self.matrix_columns(shown)),
            'unbalanced': self.stats['reactions'] - self.stats['balanced'],
        })
        out = [GENERATED,
               r'\newcommand{\stat}[1]{\csname stat:#1\endcsname}',
               r'\newcommand{\member}[2]{\csname member:#1:#2\endcsname}']
        for key, value in sorted(s.items()):
            out.append(f'\\expandafter\\def\\csname stat:{key}\\endcsname{{{tex(value)}}}')
        handles = ['siyuanj', 'gjt', 'quanshengjie604-beep', 'ChristAmour8']
        for h in handles:
            for field in ('name', 'id'):
                value = (self.members.get(h) or {}).get(field)
                if not value:
                    self.missing.append(f'{h}.{field}')
                    value = f'[{h} {field}]'
                out.append(f'\\expandafter\\def\\csname member:{h}:{field}\\endcsname{{{tex(value)}}}')
        for p in self.D['meta']['pathways']:
            out.append(f"\\definecolor{{pw-{p['id']}}}{{HTML}}{{{hexcolor(p['color'])}}}")
        return '\n'.join(out) + '\n'

    # ---------- gen/legend.tex ----------
    def gen_legend(self):
        """Pathway color key in the order of the legend of the page, with the reactions of each pathway as a bar."""
        rows = [(p['id'], self.n_pathway[p['id']]) for p in self.D['meta']['pathways']]
        rows = [(pid, n) for pid, n in rows if n]
        most = max(n for _, n in rows)
        pitch, x0, bar_max = 0.405, 3.45, 0.95
        out = [GENERATED, r'\begin{tikzpicture}[font=\figsmall, x=1cm, y=1cm]']
        for i, (pid, n) in enumerate(rows):
            y = -i * pitch
            x1 = x0 + bar_max * n / most
            out.append(f'\\fill[pw-{pid}] (0.08,{y:.3f}) circle (0.075);')
            out.append(f'\\node[anchor=west, inner sep=0pt] at (0.26,{y:.3f}) {{{tex(PW_SHORT[pid])}}};')
            out.append(f'\\fill[pw-{pid}, rounded corners=0.8pt] ({x0:.3f},{y - 0.08:.3f}) rectangle ({x1:.3f},{y + 0.08:.3f});')
            out.append(f'\\node[anchor=west, inner sep=2pt, text=mute] at ({x1:.3f},{y:.3f}) {{{n}}};')
        out.append(r'\end{tikzpicture}')
        return '\n'.join(out) + '\n'

    # ---------- gen/growth.tex ----------
    def gen_growth(self):
        """One row per growth step: what was on the map before (grey) and what the step adds (colored)."""
        stages = self.D['stages']
        counts = [self.n_stage[st['id']] for st in stages]
        total = sum(counts)
        x0, width, pitch, bh = 2.95, 2.45, 0.48, 0.2
        colors = {'catabolism': 'growA', 'anabolism': 'growB'}
        acts = [('catabolism', 'Breaking down'), ('anabolism', 'Building up')]
        out = [GENERATED, r'\begin{tikzpicture}[font=\figsmall, x=1cm, y=1cm]']
        running = 0
        for i, (st, n) in enumerate(zip(stages, counts)):
            y = -i * pitch
            color = colors.get(st.get('act'), 'growS')
            xa = x0 + width * running / total
            running += n
            xb = x0 + width * running / total
            out.append(f'\\node[anchor=east, inner sep=0pt, font=\\figsmall\\bfseries, text={color}] at (0.22,{y:.3f}) {{{st["id"]}}};')
            out.append(f'\\node[anchor=west, inner sep=0pt] at (0.34,{y:.3f}) {{{tex(STAGE_SHORT.get(st["id"], ""))}}};')
            out.append(f'\\fill[black!6] ({x0:.3f},{y - bh / 2:.3f}) rectangle ({x0 + width:.3f},{y + bh / 2:.3f});')
            if xa > x0:
                out.append(f'\\fill[black!17] ({x0:.3f},{y - bh / 2:.3f}) rectangle ({xa:.3f},{y + bh / 2:.3f});')
            if n:
                out.append(f'\\fill[{color}] ({xa:.3f},{y - bh / 2:.3f}) rectangle ({xb:.3f},{y + bh / 2:.3f});')
            out.append(f'\\node[anchor=west, inner sep=2.5pt, text={color}, font=\\figsmall\\bfseries] at ({x0 + width:.3f},{y:.3f}) {{{"+" + str(n) if n else "0"}}};')
        y = -(len(stages) - 0.25) * pitch
        out.append(f'\\draw[black!35, line width=0.4pt] ({x0:.3f},{y:.3f}) -- ({x0 + width:.3f},{y:.3f});')
        for value in (0, total):
            x = x0 + width * value / total
            out.append(f'\\node[anchor=north, inner sep=2pt, text=mute] at ({x:.3f},{y:.3f}) {{{value}}};')
        out.append(f'\\node[anchor=north, inner sep=2pt, text=mute] at ({x0 + width / 2:.3f},{y:.3f}) {{reactions}};')
        # Key: which steps break down and which build.
        y -= 0.52
        x = 0.0
        for act, name in acts:
            ids = [st['id'] for st in stages if st.get('act') == act]
            label = f'{name} (steps {ids[0]}--{ids[-1]})'
            out.append(f'\\fill[{colors[act]}] ({x:.3f},{y - 0.07:.3f}) rectangle ({x + 0.22:.3f},{y + 0.07:.3f});')
            out.append(f'\\node[anchor=west, inner sep=2pt] (k) at ({x + 0.24:.3f},{y:.3f}) {{{label}}};')
            x += 3.05
        out.append(r'\end{tikzpicture}')
        return '\n'.join(out) + '\n'

    # ---------- gen/regmatrix.tex ----------
    def matrix_rows(self):
        """[(signal, {rid: effects})] in the order of SIGNAL_CLASSES, for signals that coordinate several enzymes."""
        hits = self.signals()
        keep = {n: by for n, by in hits.items()
                if n not in SIGNAL_SKIP and (len(by) >= 2 or n in SIGNAL_ALWAYS)}
        listed = [n for _, names in SIGNAL_CLASSES for n in names]
        rows = [(n, keep[n]) for n in listed if n in keep]
        rows += sorted(((n, by) for n, by in keep.items() if n not in listed), key=lambda x: (-len(x[1]), x[0]))
        return rows

    def matrix_columns(self, rows):
        """[(first reaction, all reactions)] per enzyme name, sorted by side of metabolism, pathway and step."""
        side_rank = {s[0]: i for i, s in enumerate(SIDES)}
        rids = sorted({rid for _, by in rows for rid in by},
                      key=lambda r: (side_rank[self.side(r)], self.order.get(self.ann[r].get('pathway'), 99),
                                     self.stage_order.get(self.ann[r].get('stage'), 99), self.enzyme(r)))
        groups = {}
        for rid in rids:
            groups.setdefault(self.enzyme(rid), []).append(rid)
        return [(group[0], group) for group in groups.values()]

    def gen_regmatrix(self):
        rows = self.matrix_rows()
        listed = {n: title for title, names in SIGNAL_CLASSES for n in names}
        cols = self.matrix_columns(rows)
        ch, left = 0.31, 3.3
        cw = min(0.36, (MATRIX_WIDTH - left) / len(cols))
        # Rows with a heading line before each class of signal.
        lines = []
        last = None
        for name, by in rows:
            title = listed.get(name, 'Other')
            if title != last:
                lines.append(('head', title, None))
                last = title
            lines.append(('row', name, by))
        n_lines = len(lines)
        top = n_lines * ch
        out = [GENERATED, r'\begin{tikzpicture}[font=\sffamily\tiny, x=1cm, y=1cm]']
        # Column bands by side of metabolism, with the side's name under the matrix.
        start = 0
        for sid, title, color in SIDES:
            n = sum(1 for r, _ in cols if self.side(r) == sid)
            if not n:
                continue
            x0, x1 = left + start * cw, left + (start + n) * cw
            out.append(f'\\fill[{color}] ({x0:.3f},0) rectangle ({x1:.3f},{top:.3f});')
            out.append(f'\\fill[{color}dark] ({x0 + 0.02:.3f},-0.10) rectangle ({x1 - 0.02:.3f},-0.04);')
            anchor = 'north' if n > 3 else 'north west'
            xt = (x0 + x1) / 2 if n > 3 else x0 - 0.1
            out.append(f'\\node[anchor={anchor}, inner sep=1.5pt, font=\\sffamily\\scriptsize\\bfseries, text={color}dark] '
                       f'at ({xt:.3f},-0.12) {{{title}}};')
            start += n
        # Column heads: enzyme names, a dot in the pathway's color under each.
        for j, (rid, _) in enumerate(cols):
            x = left + (j + 0.5) * cw
            pid = self.ann[rid].get('pathway')
            out.append(f'\\fill[pw-{pid}] ({x:.3f},{top + 0.09:.3f}) circle (0.045);')
            out.append(f'\\node[anchor=south west, rotate=52, inner sep=0.6pt] at ({x - 0.03:.3f},{top + 0.14:.3f}) '
                       f'{{{tex(self.enzyme(rid))}}};')
        # Rows.
        for i, (kind, name, by) in enumerate(lines):
            y = top - (i + 0.5) * ch
            if kind == 'head':
                out.append(f'\\node[anchor=west, inner sep=0pt, font=\\sffamily\\tiny\\bfseries\\itshape, text=black!60] '
                           f'at (0,{y - 0.03:.3f}) {{{tex(name)}}};')
                out.append(f'\\fill[white] ({left:.3f},{y - ch / 2:.3f}) rectangle ({left + len(cols) * cw:.3f},{y + ch / 2:.3f});')
                continue
            out.append(f'\\draw[white, line width=0.5pt] ({left:.3f},{y - ch / 2:.3f}) -- ({left + len(cols) * cw:.3f},{y - ch / 2:.3f});')
            label = tex(SIGNAL_LABEL.get(name, name))
            out.append(f'\\node[anchor=east, inner sep=0pt, font=\\sffamily\\scriptsize] at ({left - 0.12:.3f},{y:.3f}) {{{label}}};')
            for j, (_, rids) in enumerate(cols):
                effects = set().union(*(by.get(r, set()) for r in rids))
                if not effects:
                    continue
                x = left + (j + 0.5) * cw
                marks = sorted(effects, reverse=True)
                for k, e in enumerate(marks):
                    xx = x if len(marks) == 1 else x + (k - 0.5) * 0.17
                    style = 'actmark' if e == '+' else 'inhmark'
                    sign = '+' if e == '+' else r'$-$'
                    out.append(f'\\node[{style}] at ({xx:.3f},{y:.3f}) {{{sign}}};')
        out.append(r'\end{tikzpicture}')
        return '\n'.join(out) + '\n'

    # ---------- gen/hubs.tex ----------
    def gen_hubs_figure(self):
        hubs = self.hubs()
        used = set().union(*(p for _, p in hubs)) if hubs else set()
        cols = [p['id'] for p in self.D['meta']['pathways'] if p['id'] in used]
        cw, ch, left = 0.36, 0.34, 1.55
        top = len(hubs) * ch
        bar_max = 1.15
        most = max(self.n_pathway[c] for c in cols)
        out = [GENERATED, r'\begin{tikzpicture}[font=\sffamily\tiny, x=1cm, y=1cm]']
        for i in range(len(hubs)):
            if i % 2 == 0:
                y = top - (i + 0.5) * ch
                out.append(f'\\fill[black!4] ({left:.3f},{y - ch / 2:.3f}) rectangle ({left + len(cols) * cw:.3f},{y + ch / 2:.3f});')
        # Bars on top: reactions in each pathway.
        for j, pid in enumerate(cols):
            x = left + (j + 0.5) * cw
            n = self.n_pathway[pid]
            h = bar_max * n / most
            out.append(f'\\fill[pw-{pid}] ({x - cw * 0.3:.3f},{top + 0.08:.3f}) rectangle ({x + cw * 0.3:.3f},{top + 0.08 + h:.3f});')
            out.append(f'\\node[anchor=south, inner sep=1pt, text=black!75] at ({x:.3f},{top + 0.08 + h:.3f}) {{{n}}};')
            out.append(f'\\node[anchor=north east, rotate=50, inner sep=1pt] at ({x + 0.07:.3f},-0.06) {{{tex(PW_SHORT[pid])}}};')
        out.append(f'\\node[anchor=south east, inner sep=1pt, text=black!55, align=right] at ({left - 0.1:.3f},{top + 0.1:.3f}) '
                   '{reactions\\\\[-1pt]per pathway};')
        # Rows: one metabolite, a dot for each pathway it takes part in.
        for i, (uid, pids) in enumerate(hubs):
            y = top - (i + 0.5) * ch
            out.append(f'\\node[anchor=east, inner sep=0pt, font=\\sffamily\\scriptsize] at ({left - 0.1:.3f},{y:.3f}) {{{tex(self.met_name(uid))}}};')
            xs = [left + (cols.index(p) + 0.5) * cw for p in pids]
            out.append(f'\\draw[black!45, line width=0.5pt] ({min(xs):.3f},{y:.3f}) -- ({max(xs):.3f},{y:.3f});')
            for j, pid in enumerate(cols):
                x = left + (j + 0.5) * cw
                if pid in pids:
                    out.append(f'\\fill[pw-{pid}] ({x:.3f},{y:.3f}) circle (0.092);')
                else:
                    out.append(f'\\fill[black!13] ({x:.3f},{y:.3f}) circle (0.03);')
            xr = left + len(cols) * cw + 0.1
            out.append(f'\\fill[barB] ({xr:.3f},{y - 0.07:.3f}) rectangle ({xr + 0.13 * len(pids):.3f},{y + 0.07:.3f});')
            out.append(f'\\node[anchor=west, inner sep=1.5pt, text=black!75] at ({xr + 0.13 * len(pids):.3f},{y:.3f}) {{{len(pids)}}};')
        out.append(r'\end{tikzpicture}')
        return '\n'.join(out) + '\n'

    # ---------- gen/steps.tex ----------
    def gen_steps(self):
        """Rows of the table of growth steps, as one macro: what the step is for, what it adds, its key enzymes."""
        out = [GENERATED, '\\def\\steprows{%']
        for st in self.D['stages']:
            rids = self.by_stage.get(st['id'], [])
            keys = list(dict.fromkeys(self.enzyme(r) for r in self.reactions_in_order(rids) if self.ann[r].get('key')))
            title = en(st['title'])
            need, _, adds = title.partition(': ')
            if not adds:
                need, adds = title, ''
            chapters = ', '.join(c.replace('Ch', '') for c in st.get('chapters') or [])
            out.append(f"{st['id']} & {tex(need)} & {tex(adds)} & {chapters} & {self.n_stage[st['id']] or '--'} & "
                       f"{tex(', '.join(keys)) or '--'} \\\\")
        out.append('}')
        return '\n'.join(out) + '\n'


    # ---------- cards typeset from the data (instead of screenshots of the app's windows) ----------
    def gen_stepcard(self):
        """One growth step told in its five questions (Figure 3b)."""
        st = next(x for x in self.D['stages'] if x['id'] == CARD_STAGE)
        rids = self.by_stage.get(st['id'], [])
        keys = list(dict.fromkeys(self.enzyme(r) for r in self.reactions_in_order(rids) if self.ann[r].get('key')))
        out = [GENERATED, define('stepcardtitle', f"Step {st['id']}: {tex(en(st['title']))}"),
               define('stepcardcount', self.n_stage[st['id']]),
               define('stepcardkeys', ' '.join(f'\\keychip{{{tex(k)}}}' for k in keys))]
        for field in ('need', 'adds', 'connects', 'conflict', 'resolution'):
            out.append(define(f'stepcard{field}', tex(en(st[field]))))
        return '\n'.join(out) + '\n'

    def gen_enzyme(self):
        """One key enzyme with what switches it on and off (Figure 2c)."""
        a = self.ann[CARD_ENZYME]
        reg = a.get('regulation') or []
        chips = lambda macro, on: ' '.join(f'\\{macro}{{{tex(SIGNAL_SHORT.get(r["effector"], r["effector"]))}}}'
                                           for r in reg if is_activation(r) == on)
        out = [GENERATED,
               define('enzname', tex(a['enzyme'].get('en') or self.enzyme(CARD_ENZYME))),
               define('enzshort', tex(self.enzyme(CARD_ENZYME))),
               define('enzec', tex(a.get('ec') or '')),
               define('enznote', tex(en(a.get('note')))),
               define('enzact', chips('actchip', True)),
               define('enzinh', chips('inhchip', False)),
               define('enzmode', tex(', '.join(sorted({r['mode'] for r in reg if r.get('mode')})))),
               define('enzref', tex('; '.join(a.get('ref') or [])))]
        return '\n'.join(out) + '\n'

    def gen_trace(self):
        """Where the label of one tracing experiment is expected, and found, along its route (Figure 6b)."""
        preset = next(x for x in self.D['tracing']['presets'] if x['id'] == CARD_PRESET)
        steps = [(x['met'], x.get('atoms') or []) for x in preset.get('label') or []]
        steps += [(x['met'], x.get('first') or []) for x in preset.get('expect') or []]
        nodes = [f'\\tracenode{{{tex(self.met_name(split_id(m)))}}}{{{tex(self.atoms(a))}}}' for m, a in steps]
        out = [GENERATED,
               define('tracetitle', tex(en(preset['title']))),
               define('tracesource', tex(en(preset.get('source')))),
               define('tracechecks', len(preset.get('expect') or [])),
               define('tracechain', '%\n' + '\\tracearrow%\n'.join(n + '%\n' for n in nodes))]
        return '\n'.join(out) + '\n'

    def gen_ledger(self):
        """One energy ledger: the net equation and the ATP count, row by row (Figure 6c)."""
        route = next(x for x in self.D['ledgers']['routes'] if x['id'] == CARD_LEDGER)
        e = route['energy']
        num = lambda x: str(int(x)) if float(x) == int(x) else f'{x:g}'
        fixed = e['phos'] + e['nadh_m'] * ATP_PER_NADH + e['fadh2'] * ATP_PER_FADH2
        low, high = (fixed + e['nadh_c'] * k for k in ATP_PER_CYTOSOLIC_NADH)
        if (low, high) != (e['low'], e['high']):
            raise KeyError(f'ledger {CARD_LEDGER}: the rows add up to {low}-{high}, the data say {e["low"]}-{e["high"]}')
        rows = [
            ('Made directly (ATP, GTP)', e['phos'], '', num(e['phos'])),
            ('NADH in the matrix', e['nadh_m'], f'$\\times$ {ATP_PER_NADH}', num(e['nadh_m'] * ATP_PER_NADH)),
            ('NADH in the cytosol', e['nadh_c'], f'$\\times$ {ATP_PER_CYTOSOLIC_NADH[0]} or {ATP_PER_CYTOSOLIC_NADH[1]}',
             f'{num(e["nadh_c"] * ATP_PER_CYTOSOLIC_NADH[0])} or {num(e["nadh_c"] * ATP_PER_CYTOSOLIC_NADH[1])}'),
            ('FADH\\textsubscript{2}', e['fadh2'], f'$\\times$ {ATP_PER_FADH2}', num(e['fadh2'] * ATP_PER_FADH2)),
        ]
        # Net equation: one species in two compartments is added up, so what is on both sides cancels.
        net = defaultdict(float)
        for bigg, c in route['net']:
            net[split_id(bigg)] += c

        def side(sign):
            items = sorted(((u, abs(c)) for u, c in net.items() if c * sign > 1e-9),
                           key=lambda x: (bool((self.mets.get(x[0]) or {}).get('currency')), -x[1], x[0]))
            return ' + '.join((num(c) + ' ' if c != 1 else '') + self.met_name(u) for u, c in items)

        out = [GENERATED,
               define('ledgertitle', tex(en(route['title']))),
               define('ledgerleft', tex(side(-1))), define('ledgerright', tex(side(1))),
               define('ledgertotal', f"{num(e['low'])}--{num(e['high'])}" if e['low'] != e['high'] else num(e['low'])),
               define('ledgercheck', tex(en((route.get('expect') or {}).get('text')))),
               define('ledgerref', tex('; '.join((route.get('expect_atp') or {}).get('ref') or []))),
               define('ledgerrows', '%\n' + ''.join(f'{label} & {num(n)} & {factor} & {atp} \\\\%\n' for label, n, factor, atp in rows))]
        return '\n'.join(out) + '\n'

    def gen_case(self):
        """One case: which reactions run faster or slower and which metabolites pile up or run low (Figure 6d)."""
        case = next(c for c in self.D['cases'] if c['id'] == CARD_CASE)
        fx = case['effects']
        known = {'up', 'down', 'block'}
        odd = {v for v in list(fx['reactions'].values()) + list(fx['metabolites'].values())} - known
        if odd:
            raise KeyError(f'case {CARD_CASE}: effects this figure does not draw: {sorted(odd)}')
        rx = lambda effect: list(dict.fromkeys(CHIP_NAME.get(r) or self.enzyme(r) for r in self.reactions_in_order(
            [r for r, e in fx['reactions'].items() if e == effect])))
        met = lambda effect: [self.met_name(m) for m, e in fx['metabolites'].items() if e == effect]
        chips = lambda macro, names: ' '.join(f'\\{macro}{{{tex(n)}}}' for n in names)
        out = [GENERATED,
               define('casetitle', tex(en(case['title']))),
               define('casesteps', len(case['steps'])),
               define('caseref', tex('; '.join(r for r in case.get('ref') or [] if not r.startswith('Slides')))),
               define('caseup', chips('upchip', rx('up'))), define('caseupcount', len(rx('up'))),
               define('casedown', chips('downchip', rx('down'))), define('casedowncount', len(rx('down'))),
               define('caseblock', chips('blockchip', rx('block'))),
               define('casemetup', chips('upchip', met('up'))),
               define('casemetdown', chips('downchip', met('down')))]
        return '\n'.join(out) + '\n'

    def gen_paths(self):
        """The routes the path finder found, as chains of metabolites (Figure 5b, c)."""
        out = [GENERATED]
        for macro, name in PATH_ROUTES.items():
            file = SRC_DIR / 'fig' / f'{name}.json'
            if not file.is_file():
                raise KeyError(f'{file.relative_to(ROOT)} is missing (run node tools/report_figures.mjs --set paper)')
            steps = json.loads(file.read_text(encoding='utf-8'))
            lost = [st['rx'] for st in steps if st['rx'] not in self.ann]
            if lost:
                raise KeyError(f'{file.name}: reactions no longer in the network: {lost} (shoot the figures again)')

            def node(bigg):
                uid, _, comp = bigg.rpartition('_')
                where = COMPARTMENT_SHORT.get(comp)
                return f'\\pathnode{{{tex(self.met_name(uid))}}}{{{where or ""}}}'

            chain = [node(steps[0]['from'])]
            for st in steps:
                chain.append(f"\\patharrow{{pw-{self.ann[st['rx']].get('pathway')}}}")
                chain.append(node(st['to']))
            out.append(define(macro, '%\n' + ''.join(x + '%\n' for x in chain)))
            out.append(define(macro + 'steps', len(steps)))
        return '\n'.join(out) + '\n'

    def gen_pairs(self):
        """Enzymes that work against each other, each with its activators and inhibitors (Figure 4b)."""
        def chips(rid):
            reg = self.ann[rid].get('regulation') or []
            if not reg:
                raise KeyError(f'{rid} has no regulation to show in the figure of opposing enzymes')
            names = lambda on: list(dict.fromkeys(SIGNAL_SHORT.get(r['effector'], r['effector']) for r in reg if is_activation(r) == on))
            return ' '.join([f'\\actchip{{{tex(n)}}}' for n in names(True)] + [f'\\inhchip{{{tex(n)}}}' for n in names(False)])

        out = [GENERATED]
        for down, a, up, b in OPPOSING:
            out.append(f'\\pairrow{{{tex(down)}}}{{{tex(self.enzyme(a))}}}{{{chips(a)}}}{{{tex(up)}}}{{{tex(self.enzyme(b))}}}{{{chips(b)}}}')
        return '\n'.join(out) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--no-build', action='store_true', help='reuse web/data.js instead of running build.py')
    parser.add_argument('--final', action='store_true', help='fail on TODO marks or missing member details')
    args = parser.parse_args()

    if not shutil.which('tectonic'):
        print('error: tectonic is not installed (brew install tectonic)')
        return 1
    if not args.no_build:
        run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'build.py'), '--quiet'],
                             capture_output=True, text=True, cwd=ROOT)
        if run.returncode != 0 or not run.stdout.strip().endswith('OK'):
            sys.stdout.write(run.stdout + run.stderr)
            print('build.py failed; the report was not written')
            return 1
    members = json.loads(MEMBERS.read_text(encoding='utf-8')) if MEMBERS.exists() else {}
    paper = Paper(load_bundle(), members)

    sources = sorted(SRC_DIR.rglob('*.tex'))
    source = '\n'.join(f.read_text(encoding='utf-8') for f in sources)
    figures = sorted(set(re.findall(r'\{(fig/[^{}]+\.(?:png|jpg|pdf))\}', source)))
    lost = [f for f in figures if not (SRC_DIR / f).is_file()]
    if lost:
        print(f'error: panels missing from report/paper/: {", ".join(lost)} (run node tools/report_figures.mjs --set paper)')
        return 1

    generated = {
        'data': paper.gen_data(), 'legend': paper.gen_legend(), 'growth': paper.gen_growth(),
        'regmatrix': paper.gen_regmatrix(), 'hubs': paper.gen_hubs_figure(), 'steps': paper.gen_steps(),
        'stepcard': paper.gen_stepcard(), 'enzyme': paper.gen_enzyme(), 'trace': paper.gen_trace(),
        'ledger': paper.gen_ledger(), 'case': paper.gen_case(), 'paths': paper.gen_paths(), 'pairs': paper.gen_pairs(),
    }
    if BUILD.exists():
        shutil.rmtree(BUILD)
    (BUILD / 'gen').mkdir(parents=True)
    (BUILD / 'fig').mkdir()
    for f in sources:
        target = BUILD / f.relative_to(SRC_DIR)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    for f in figures:
        shutil.copyfile(SRC_DIR / f, BUILD / f)
    for name, text in generated.items():
        (BUILD / 'gen' / f'{name}.tex').write_text(text, encoding='utf-8')

    run = subprocess.run(['tectonic', '--keep-logs', 'report.tex'], capture_output=True, text=True, cwd=BUILD)
    log = (BUILD / 'report.log').read_text(encoding='utf-8', errors='replace') if (BUILD / 'report.log').exists() else ''
    if run.returncode != 0 or not (BUILD / 'report.pdf').exists():
        tail = [line for line in (run.stdout + run.stderr).splitlines() if 'Requested font' not in line and '->' not in line]
        print('\n'.join(tail[-30:]))
        print('tectonic failed; the report was not written')
        return 1
    shutil.copyfile(BUILD / 'report.pdf', OUT)

    # What LaTeX could not typeset as asked: glyphs missing from a font, boxes sticking out of the page.
    missing = sorted(set(re.findall(r'Missing character: There is no (\S+)', log)))
    overfull = [m for m in re.findall(r'Overfull \\hbox \(([\d.]+)pt too wide\)', log) if float(m) > 3]
    pages = re.search(r'Output written on report\.\w+ \((\d+) pages', log)
    prose = SRC.read_text(encoding='utf-8')
    words = len(re.sub(r'\\[A-Za-z]+(\[[^\]]*\])?|[{}$%&~]', ' ', re.sub(r'(?m)^%.*$', '', prose)).split())
    todo = [f'{f.relative_to(SRC_DIR)}:{i + 1}' for f in sources for i, line in enumerate(f.read_text(encoding='utf-8').splitlines()) if 'TODO' in line]
    print(f'wrote {OUT.relative_to(ROOT)} ({pages.group(1) if pages else "?"} pages; the text without figures is about {words} words)')
    if missing:
        print(f'  glyphs missing from a font: {" ".join(missing)}')
    if overfull:
        print(f'  lines wider than the text block: {len(overfull)} (largest {max(map(float, overfull)):.0f} pt)')
    if paper.missing:
        print(f'  member details not filled in ({MEMBERS.relative_to(ROOT)}): {", ".join(sorted(set(paper.missing)))}')
    if todo:
        print(f'  TODO marks at {", ".join(todo)}')
    if args.final and (paper.missing or todo or missing):
        print('not final')
        return 1
    print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
