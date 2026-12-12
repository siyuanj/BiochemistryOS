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
    python3 tools/report_pdf.py --layout     # also list, page by page, where headings and floats fall

Needs tectonic (https://tectonic-typesetting.github.io); it downloads the LaTeX packages it needs.
"""

import argparse
import json
import struct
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
DESK_STAGE = 3                    # the step open in the drawn desktop of Figure 1b
CARD_ENZYME = 'PFK'               # PFK-1
CARD_PRESET = 'glc1'              # [1-14C]glucose, Chapter 16 Problem 18
CARD_LEDGER = 'glucose_oxidation'
CARD_CASE = 'diabetes'
# A reaction whose short label on the map says nothing without its neighbors.
CHIP_NAME = {'FAOXC140': 'β oxidation (six more rounds)'}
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
# Figure 2a: the names typeset on the map. A titled group is a pathway inside one module of the map;
# where the pathway's name would mislead (the fructose module is drawn in the color of glycolysis)
# or is too long, the group gets a name of its own here.
MAP_WIDTH = 9.3  # cm
MAP_LABEL = {
    ('glycolysis', 'fructose'): 'Fructose', ('glycolysis', 'galactose'): 'Galactose',
    ('ppp', 'central'): 'Pentose phosphate\npathway', ('pdh_tca', 'central'): 'Citric acid\ncycle',
    ('oxphos', 'oxphos'): 'Oxidative phosphorylation',
    ('aa_catabolism', 'urea_cycle'): 'Urea cycle', ('aa_catabolism', 'aa_catabolism'): 'Amino acid\ncatabolism',
    ('beta_oxidation', 'beta_oxidation'): 'Fatty acid\noxidation', ('beta_oxidation', 'ketone_bodies'): 'Ketone bodies',
    ('lipid_synthesis', 'lipid_synthesis'): 'Fatty acids,\ncholesterol',
    ('lipid_synthesis', 'tag_synthesis'): 'Triacylglycerols',
    ('photosynthesis', 'photosynthesis'): 'Light reactions,\nCalvin cycle',
    ('photosynthesis', 'photorespiration'): 'Photorespiration', ('photosynthesis', 'plant_sugars'): 'Starch and sucrose',
    ('aa_synthesis', 'aa_synthesis'): 'N fixation,\namino acid synthesis', ('nucleotide', 'nucleotide'): 'Nucleotide synthesis',
}
# Where a name stands relative to its group's box when "above" would cover a neighbor: side, dx, dy (cm).
# "center" is for a cycle, whose name fits inside its ring.
MAP_LABEL_AT = {
    ('pdh_tca', 'central'): ('center', 0, 0.05), ('ppp', 'central'): ('right', 0.05, 0.32), ('oxphos', 'oxphos'): ('above', -0.3, 0),
    ('glycolysis', 'central'): ('above', 0.75, 0), ('photosynthesis', 'photosynthesis'): ('above', -0.1, 0),
    ('photosynthesis', 'photorespiration'): ('above', 0.1, 0), ('photosynthesis', 'plant_sugars'): ('above', 0.25, 0),
    ('glycolysis', 'fructose'): ('below', 0, 0),
}
# Figure 4c: the two hormones on the fructose 2,6-bisphosphate switch and on glycogen.
SWITCH = [('Glucagon', 'fasting', 'blood glucose is low'), ('Insulin', 'fed', 'blood glucose is high')]
SWITCH_MAKER, SWITCH_BREAKER, SWITCH_SIGNAL = 'PFK26', 'FBP26', 'Fructose 2,6-bisphosphate'
SWITCH_GLYCOLYSIS, SWITCH_GLUCONEOGENESIS = 'PFK', 'FBP'
SWITCH_BREAKDOWN, SWITCH_STORAGE = 'GLYP', 'GLYS'
SWITCH_ALSO = {'glycolysis', 'gluconeogenesis'}  # other enzymes of these pathways the hormone acts on
# Figure 5b, c: a route as a line of stops.
ROUTE_COLS, ROUTE_DX, ROUTE_DY = 5, 1.36, 1.32
ROUTE_BAND = {'m': ('mitochondrion', 'sideA'), 'r': ('endoplasmic reticulum', 'plav'), 'x': ('peroxisome', 'pgreen'),
              'e': ('blood', 'pgrey')}
# Figure 6a: carbons as dots.
TRACE_WIDTH, TRACE_PITCH, TRACE_GAP, TRACE_ROW = 7.0, 0.28, 0.55, 1.3
# The notes of the experiment shown under the drawing, by position in the preset's list. Left out
# are the note on a switch of the page that the drawing does not show, and the note on how citrate
# is numbered, which the caption of the figure gives.
TRACE_FACTS = (0, 2)
# Figure 6d: one line for each step of the case. The page tells each step in a paragraph; these are
# those paragraphs shortened to a heading, in the same order.
CASE_HEADS = {'diabetes': ['Glucose remains in the blood', 'Gluconeogenesis, as in fasting',
                           'Malonyl-CoA falls: β oxidation', 'Acetyl-CoA cannot enter the cycle',
                           'Ketone bodies accumulate: acidosis', 'Treatment']}
# Figure 7: the cell that gets labels, and the cells shown next to it.
CELL_MAIN, CELL_OTHERS = 'hepatocyte', ['myocyte', 'erythrocyte', 'plant']
CELL_WIDTH, CELL_LEFT, CELL_RIGHT = 8.25, 2.75, 4.3  # cm: the drawing, and the labels left and right of it
CELL_GAP = 0.3
CELL_SIDE = {'ce': 'left'}  # a compartment whose label goes to the side named, to keep both sides even
CELL_WAYS = 6  # pathways named in one label; the rest are counted
CELL_FEW = 5  # a compartment with at most this many reactions lists its enzymes instead of its pathways
COMPARTMENT_NAME = {'c': 'Cytosol', 'm': 'Mitochondrial matrix', 'h': 'Chloroplast stroma', 'x': 'Peroxisome'}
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


def png_size(path):
    """Width and height of a PNG in pixels, read from its header."""
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'{path} is not a PNG file')
    return struct.unpack('>II', head[16:24])


def figure_file(name):
    """A file tools/report_figures.mjs wrote for the report; a clear error when it is missing."""
    file = SRC_DIR / 'fig' / name
    if not file.is_file():
        raise KeyError(f'{file.relative_to(ROOT)} is missing (run node tools/report_figures.mjs --set paper)')
    return file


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
            for field in ('name', 'name_en', 'id'):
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
        ch, left = 0.37, 3.3  # row height in cm: Figure 4 fills a page of its own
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
        desk = next(x for x in self.D['stages'] if x['id'] == DESK_STAGE)
        out += [define('deskstep', desk['id']), define('desksteps', len(self.D['stages']) - 1),
                define('desktitle', tex(en(desk['title']))), define('deskneed', tex(en(desk['need'])))]
        return '\n'.join(out) + '\n'

    def gen_enzyme(self):
        """One key enzyme with what switches it on and off (Figure 2c)."""
        a = self.ann[CARD_ENZYME]
        reg = a.get('regulation') or []
        chips = lambda macro, on: ' '.join(f'\\{macro}{{{tex(SIGNAL_SHORT.get(r["effector"], r["effector"]))}}}'
                                           for r in reg if is_activation(r) == on)
        names = lambda on: list(dict.fromkeys(SIGNAL_SHORT.get(r['effector'], r['effector']) for r in reg if is_activation(r) == on))
        sub, arrow, prod = self.short_eq(CARD_ENZYME).partition('→')
        if not arrow:
            raise KeyError(f'{CARD_ENZYME}: the short equation has no arrow to split at')
        out = [GENERATED,
               define('enzname', tex(a['enzyme'].get('en') or self.enzyme(CARD_ENZYME))),
               define('enzshort', tex(self.enzyme(CARD_ENZYME))),
               define('enzec', tex(a.get('ec') or '')),
               define('enznote', tex(en(a.get('note')))),
               define('enzact', chips('actchip', True)),
               define('enzinh', chips('inhchip', False)),
               define('enzactnames', tex(', '.join(names(True)))),
               define('enzinhnames', tex(', '.join(names(False)))),
               define('enzsub', tex(sub.strip())), define('enzprod', tex(prod.strip())),
               define('enzmode', tex(', '.join(sorted({r['mode'] for r in reg if r.get('mode')})))),
               define('enzref', tex('; '.join(a.get('ref') or [])))]
        return '\n'.join(out) + '\n'

    def gen_trace(self):
        """One tracing experiment drawn with carbons as dots (Figure 6a): each metabolite the textbook
        asks about is a row of its carbons, C-1 at the left, and the carbons that carry the label are filled."""
        preset = next(x for x in self.D['tracing']['presets'] if x['id'] == CARD_PRESET)
        atoms = self.D['tracing']['atoms']
        steps = [(x['met'], x.get('atoms') or []) for x in preset.get('label') or []]
        steps += [(x['met'], x.get('first') or []) for x in preset.get('expect') or []]
        n_source = len(steps[0][1])
        blocks = []
        for met, labeled in steps:
            uid = split_id(met)
            carbons = atoms[uid]['C']
            lost = [c for c in labeled if c not in carbons]
            if lost:
                raise KeyError(f'{CARD_PRESET}: {uid} has no carbon {lost}')
            name = self.met_name(uid)
            # The name is set under the dots; its width is estimated, to keep neighbors apart.
            blocks.append((name, carbons, labeled, max((len(carbons) - 1) * TRACE_PITCH + 0.2, 0.125 * len(name))))
        x, row, placed = 0.0, 0, []
        for block in blocks:
            if x > 0 and x + block[3] > TRACE_WIDTH:
                x, row = 0.0, row + 1
            placed.append((block, x, row))
            x += block[3] + TRACE_GAP
        out = [r'\begin{tikzpicture}[x=1cm, y=1cm]']
        for i, ((name, carbons, labeled, width), x, row) in enumerate(placed):
            y, cx = -row * TRACE_ROW, x + width / 2
            x0 = cx - (len(carbons) - 1) * TRACE_PITCH / 2
            out.append(f'\\draw[black!35, line width=0.5pt] ({x0:.3f},{y:.3f}) -- ({x0 + (len(carbons) - 1) * TRACE_PITCH:.3f},{y:.3f});')
            for k, c in enumerate(carbons):
                xc = x0 + k * TRACE_PITCH
                if c in labeled:
                    # One labeled carbon found on several positions: the label is shared among them.
                    shade = 'label' if len(labeled) <= n_source else 'label!50'
                    out.append(f'\\fill[color={shade}] ({xc:.3f},{y:.3f}) circle (0.095);')
                    out.append(f'\\node[tracepos] at ({xc:.3f},{y + 0.11:.3f}) {{{tex(c)}}};')
                else:
                    out.append(f'\\draw[black!45, line width=0.5pt, fill=white] ({xc:.3f},{y:.3f}) circle (0.085);')
            out.append(f'\\node[tracename] at ({cx:.3f},{y - 0.16:.3f}) {{{tex(name)}}};')
            if i + 1 < len(placed):
                out.append(f'\\node[tracestep] at ({x + width + TRACE_GAP / 2:.3f},{y:.3f}) {{\\faCaretRight}};')
        out.append(r'\end{tikzpicture}')
        notes = preset.get('facts') or []
        facts = [f"\\tracefact{{{tex(en(notes[i]))}}}{{{tex(notes[i].get('ref') or '')}}}" for i in TRACE_FACTS if i < len(notes)]
        return '\n'.join([GENERATED,
                          define('tracetitle', tex(en(preset['title']))),
                          define('tracesource', tex(en(preset.get('source')))),
                          define('tracechecks', len(preset.get('expect') or [])),
                          define('tracefigure', '%\n' + '%\n'.join(out) + '%\n'),
                          define('tracefacts', '%\n' + '%\n'.join(facts) + '%\n')]) + '\n'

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
        heads = CASE_HEADS.get(CARD_CASE) or []
        if len(heads) != len(case['steps']):
            raise KeyError(f'case {CARD_CASE}: {len(case["steps"])} steps but {len(heads)} headings in CASE_HEADS')
        mark = lambda effect, name: f"\\{ {'up': 'upchip', 'down': 'downchip', 'block': 'blockchip'}.get(effect, 'chip') }{{{tex(name)}}}"
        seen, rows = set(), []
        for head, step in zip(heads, case['steps']):
            focus = step.get('focus') or {}
            rxs, mets = focus.get('reactions') or [], focus.get('metabolites') or []
            if all(x in seen for x in rxs + mets):
                # Nothing new on the map in this step: its first sentence stands for it.
                first = en(step['text']).split('. ')[0].rstrip('.') + '.'
                if first.lower().startswith(head.lower() + ':'):
                    first = first[len(head) + 1:].strip()
                    first = first[0].upper() + first[1:]
                body = tex(first)
            else:
                enzymes = list(dict.fromkeys((fx['reactions'].get(r), CHIP_NAME.get(r) or self.enzyme(r)) for r in rxs))
                body = ' '.join(mark(e, n) for e, n in enzymes)
                if mets:
                    body += r' \caseso ' + ' '.join(mark(fx['metabolites'].get(m), self.met_name(m)) for m in mets)
            seen.update(rxs + mets)
            rows.append(f"\\casestep{{{len(rows) + 1}}}{{{tex(head)}}}{{{body}}}{{{tex('; '.join(step.get('ref') or []))}}}")
        timeline = '%\n' + '\\casenext%\n'.join(r + '%\n' for r in rows)
        out = [GENERATED,
               define('casetimeline', timeline),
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
        """The routes the path finder found, each drawn as a line of stops (Figure 5b, c): the color of
        a step is its pathway, a band is a compartment other than the cytosol, a star a key enzyme."""
        out = [GENERATED]
        comp_of = lambda bigg: bigg.rpartition('_')[2]
        for macro, name in PATH_ROUTES.items():
            file = figure_file(f'{name}.json')
            steps = json.loads(file.read_text(encoding='utf-8'))
            lost = [st['rx'] for st in steps if st['rx'] not in self.ann]
            if lost:
                raise KeyError(f'{file.name}: reactions no longer in the network: {lost} (shoot the figures again)')
            stops = [steps[0]['from']] + [st['to'] for st in steps]
            at = [((i % ROUTE_COLS) * ROUTE_DX, -(i // ROUTE_COLS) * ROUTE_DY) for i in range(len(stops))]
            pic = [r'\begin{tikzpicture}[x=1cm, y=1cm]']
            i = 0
            while i < len(stops):
                j = i
                while j + 1 < len(stops) and comp_of(stops[j + 1]) == comp_of(stops[i]) and (j + 1) // ROUTE_COLS == i // ROUTE_COLS:
                    j += 1
                band = ROUTE_BAND.get(comp_of(stops[i]))
                if band:
                    (x1, y), (x2, _) = at[i], at[j]
                    pic.append(f'\\fill[{band[1]}, rounded corners=3pt] ({x1 - 0.5:.2f},{y + 0.2:.2f}) rectangle ({x2 + 0.5:.2f},{y - 0.47:.2f});')
                    pic.append(f'\\node[bandlabel] at ({x1 - 0.5:.2f},{y + 0.2:.2f}) {{{band[0]}}};')
                elif comp_of(stops[i]) != 'c':
                    raise KeyError(f'{file.name}: no band for compartment {comp_of(stops[i])!r} in ROUTE_BAND')
                i = j + 1
            for i, st in enumerate(steps):
                color = f"pw-{self.ann[st['rx']].get('pathway')}"
                (x1, y1), (x2, y2) = at[i], at[i + 1]
                if y1 == y2:
                    pic.append(f'\\draw[route, {color}] ({x1 + 0.09:.2f},{y1:.2f}) -- ({x2 - 0.09:.2f},{y2:.2f});')
                    if self.ann[st['rx']].get('key'):
                        pic.append(f'\\node[routekey, text={color}] at ({(x1 + x2) / 2:.2f},{y1 + 0.15:.2f}) {{\\faStar}};')
                else:
                    # The route goes on in the next row: out to the right, back under the row, in from the left.
                    ym = y1 - 0.66
                    pic.append(f'\\draw[route, {color}, rounded corners=3pt] ({x1 + 0.09:.2f},{y1:.2f}) -- ({x1 + 0.62:.2f},{y1:.2f}) -- '
                               f'({x1 + 0.62:.2f},{ym:.2f}) -- ({x2 - 0.62:.2f},{ym:.2f}) -- ({x2 - 0.62:.2f},{y2:.2f}) -- ({x2 - 0.09:.2f},{y2:.2f});')
            for i, bigg in enumerate(stops):
                x, y = at[i]
                kind = 'stopend' if i in (0, len(stops) - 1) else 'stop'
                pic.append(f'\\node[{kind}] at ({x:.2f},{y:.2f}) {{}};')
                label = tex(self.met_name(bigg.rpartition("_")[0]))
                pic.append(f"\\node[stoplabel] at ({x:.2f},{y - 0.12:.2f}) {{{label if kind == 'stop' else chr(92) + 'textbf{' + label + '}'}}};")
            pic.append(r'\end{tikzpicture}')
            ways = Counter(self.ann[st['rx']].get('pathway') for st in steps)
            key = ' \\hspace{3pt} '.join(f'\\pwchip{{pw-{pid}}}{{{tex(PW_SHORT[pid])}}}{{{n}}}' for pid, n in ways.items())
            out.append(define(macro, '%\n' + '%\n'.join(pic) + '%\n'))
            out.append(define(macro + 'key', key))
            out.append(define(macro + 'steps', len(steps)))
            out.append(define(macro + 'ways', len(ways)))
        return '\n'.join(out) + '\n'

    def gen_mapfig(self):
        """The whole map as lines and dots, with the name of every pathway group typeset on it (Figure 2a)."""
        width, height = png_size(figure_file('f2a-atlas.png'))
        groups = json.loads(figure_file('f2a-atlas.json').read_text(encoding='utf-8'))
        w, h = MAP_WIDTH, MAP_WIDTH * height / width
        out = [GENERATED, r'\begin{tikzpicture}[x=1cm, y=1cm]',
               f'\\node[anchor=north west, inner sep=0pt] at (0,0) {{\\includegraphics[width={w}cm]{{fig/f2a-atlas.png}}}};']
        for g in groups:
            key = (g['id'], g['module'])
            name = r' \\ '.join(tex(line) for line in (MAP_LABEL.get(key) or PW_SHORT[g['id']]).split('\n'))
            side, dx, dy = MAP_LABEL_AT.get(key, ('above', 0, 0))
            xc, top, bottom = (g['x1'] + g['x2']) / 2 * w, -g['y1'] * h, -g['y2'] * h
            x, y, anchor = {'above': (xc, top + 0.05, 'south'), 'below': (xc, bottom - 0.05, 'north'),
                            'center': (xc, (top + bottom) / 2, 'center'),
                            'left': (g['x1'] * w - 0.05, (top + bottom) / 2, 'east'),
                            'right': (g['x2'] * w + 0.05, (top + bottom) / 2, 'west')}[side]
            out.append(f"\\node[maplabel, anchor={anchor}, text=pw-{g['id']}!80!black] at ({x + dx:.3f},{y + dy:.3f}) {{{name}}};")
        out.append(r'\end{tikzpicture}')
        return '\n'.join(out) + '\n'

    def gen_switch(self):
        """What glucagon and insulin do to the fructose 2,6-bisphosphate switch and to glycogen (Figure 4c).
        Every sign is read from the regulation entries; what follows from them is worked out here, and
        the build stops if the data no longer give the textbook's picture."""
        hits = self.signals()

        def sign(signal, rid):
            found = hits.get(signal, {}).get(rid) or set()
            if len(found) != 1:
                raise KeyError(f'figure of the hormone switch: {signal} on {rid} is {sorted(found) or "missing"}')
            return 1 if '+' in found else -1

        acts = lambda rid, s: f"\\{'actchip' if s > 0 else 'inhchip'}{{{tex(self.enzyme(rid))}}}"
        runs = lambda rid, s: f"\\{'upchip' if s > 0 else 'downchip'}{{{tex(self.enzyme(rid))}}}"
        signal = tex(SIGNAL_SHORT.get(SWITCH_SIGNAL, SWITCH_SIGNAL))
        out = [GENERATED]
        for hormone, state, when in SWITCH:
            make, remove = sign(hormone, SWITCH_MAKER), sign(hormone, SWITCH_BREAKER)
            if make == remove:
                raise KeyError(f'{hormone} moves the enzyme that makes {SWITCH_SIGNAL} and the one that removes it the same way')
            glycolysis = make * sign(SWITCH_SIGNAL, SWITCH_GLYCOLYSIS)
            gluconeogenesis = make * sign(SWITCH_SIGNAL, SWITCH_GLUCONEOGENESIS)
            breakdown, storage = sign(hormone, SWITCH_BREAKDOWN), sign(hormone, SWITCH_STORAGE)
            if (glycolysis, gluconeogenesis, breakdown, storage) == (-1, 1, 1, -1):
                flux, glycogen, result = 'glycolysis slows, gluconeogenesis runs', 'glycogen is broken down', 'The liver releases glucose'
            elif (glycolysis, gluconeogenesis, breakdown, storage) == (1, -1, -1, 1):
                flux, glycogen, result = 'glycolysis runs, gluconeogenesis stops', 'glycogen is built', 'The liver stores glucose'
            else:
                raise KeyError(f'{hormone}: the signs in the data do not give one direction for the liver')
            shown = {SWITCH_MAKER, SWITCH_BREAKER, SWITCH_GLYCOLYSIS, SWITCH_GLUCONEOGENESIS}
            also = self.reactions_in_order([r for r, found in hits[hormone].items() if r not in shown and len(found) == 1
                                            and self.ann[r].get('pathway') in SWITCH_ALSO])
            body = [f'\\swhead{{{tex(hormone)}}}{{{state}: {when}}}', r'\swdown',
                    f'\\swrow{{{acts(SWITCH_MAKER, make)} {acts(SWITCH_BREAKER, remove)}}}', r'\swdown',
                    f"\\swstate{{{signal}}}{{{'rises' if make > 0 else 'falls'}}}{{{'faArrowUp' if make > 0 else 'faArrowDown'}}}", r'\swdown',
                    f'\\swrow{{{runs(SWITCH_GLYCOLYSIS, glycolysis)} {runs(SWITCH_GLUCONEOGENESIS, gluconeogenesis)}}}',
                    f'\\swnote{{{flux}}}', r'\swrule',
                    f'\\swrow{{{acts(SWITCH_BREAKDOWN, breakdown)} {acts(SWITCH_STORAGE, storage)}}}',
                    f'\\swnote{{{glycogen}}}', r'\swdown', f'\\swresult{{{result}}}']
            if also:
                body.append(f"\\swalso{{{' '.join(acts(r, sign(hormone, r)) for r in also)}}}")
            out.append(define('switch' + hormone, '%\n' + '%\n'.join(body) + '%\n'))
        return '\n'.join(out) + '\n'

    def gen_cells(self):
        """A drawn cell with its compartments labeled from the data (Figure 7a), and other cells with
        what the textbook says they do and lack (Figure 7b)."""
        cells = {c['id']: c for c in self.D['cells']['cells']}
        tissues = {t['id']: t for t in self.D['tissues']['tissues']}
        fw, fh = self.D['cells']['frame']

        def anchor(region, toward):
            """A point of the region for the line to its label: toward the side the label is on."""
            g, shape = region['geom'], region['shape']
            t = 0.5 if toward is None else (0.14 if toward == 'left' else 0.86)
            if shape == 'rects':
                x1, y1, x2, y2 = g[0]
                return x1 + (x2 - x1) * t, (y1 + y2) / 2
            if shape == 'rrect':
                return g[0] + (g[2] - g[0]) * t, g[1]
            if shape == 'line':
                return g[0][0] + (g[1][0] - g[0][0]) * t, g[0][1] + (g[1][1] - g[0][1]) * t
            raise KeyError(f'cell figure: no anchor for a region drawn as {shape!r}')

        def region_name(region):
            return en(region['label']) if region.get('label') else COMPARTMENT_NAME[region['comps'][0]]

        def contents(region):
            rids = [r for r in region['reactions'] if r in self.ann]
            if len(rids) <= CELL_FEW:
                return tex(', '.join(dict.fromkeys(self.enzyme(r) for r in self.reactions_in_order(rids))))
            ways = Counter(self.ann[r].get('pathway') for r in rids)
            order = sorted(ways, key=lambda pid: (-ways[pid], self.order.get(pid, 99)))
            chips = [f'\\pwchip{{pw-{pid}}}{{{tex(PW_SHORT[pid])}}}{{{ways[pid]}}}' for pid in order[:CELL_WAYS]]
            rest = order[CELL_WAYS:]
            if rest:
                chips.append(f"\\mbox{{\\muted{{and {len(rest)} more pathway{'s' if len(rest) != 1 else ''}\\hspace{{2.5pt}}{sum(ways[pid] for pid in rest)}}}}}")
            return ' \\hspace{2.5pt} '.join(chips)

        # --- the labeled cell
        cell = cells[CELL_MAIN]
        w, h = CELL_WIDTH, CELL_WIDTH * fh / fw
        x0 = CELL_LEFT + CELL_GAP
        to = lambda x, y: (x0 + x / fw * w, -y / fh * h)
        pic = [r'\begin{tikzpicture}[x=1cm, y=1cm]',
               f'\\node[anchor=north west, inner sep=0pt] at ({x0:.2f},0) {{\\includegraphics[width={w}cm]{{fig/f7-{CELL_MAIN}.png}}}};']
        for item in cell['art']:
            if not item.get('label'):
                continue
            if item.get('ellipse'):
                ax, ay = item['ellipse'][0], item['ellipse'][1]
            elif item.get('box'):
                ax, ay = (item['box'][0] + item['box'][2]) / 2, item['box'][1] - 18
            else:
                continue
            x, y = to(ax, ay)
            pic.append(f"\\node[artlabel] at ({x:.2f},{y:.2f}) {{{tex(en(item['label']))}}};")
        sides = {'left': [], 'right': []}
        for region in cell['regions']:
            if not [r for r in region['reactions'] if r in self.ann]:
                continue
            side = CELL_SIDE.get(region['comps'][0]) or ('left' if anchor(region, None)[0] < 0.4 * fw else 'right')
            ax, ay = anchor(region, side)
            sides[side].append((ay, ax, region))
        for side, regions in sides.items():
            previous = None
            for k, (ay, ax, region) in enumerate(sorted(regions, key=lambda t: t[0])):
                n = len([r for r in region['reactions'] if r in self.ann])
                text = (f"{{\\bfseries {tex(region_name(region))}}}\\hfill{{\\bfseries\\color{{barA}}{n}}}"
                        f"\\par\\vspace{{1.5pt}}{{\\figsmall\\raggedright\\setlength{{\\baselineskip}}{{8.6pt}}{contents(region)}\\par}}")
                node, width = f'{side[0]}{k}', (CELL_LEFT if side == 'left' else CELL_RIGHT) - 0.32
                if previous is None:
                    x = 0 if side == 'left' else x0 + w + CELL_GAP
                    y = 0
                    pic.append(f'\\node[callout, text width={width:.2f}cm, anchor=north west] ({node}) at ({x:.2f},{y:.2f}) {{{text}}};')
                else:
                    pic.append(f'\\node[callout, text width={width:.2f}cm, anchor=north west] ({node}) at ([yshift=-4pt]{previous}.south west) {{{text}}};')
                previous = node
                x, y = to(ax, ay)
                pic.append(f"\\draw[leader] ({x:.2f},{y:.2f}) -- ({node}.{'east' if side == 'left' else 'west'});")
                pic.append(f'\\fill[ink] ({x:.2f},{y:.2f}) circle (1.3pt);')
        pic.append(r'\end{tikzpicture}')
        placed = len({r for region in cell['regions'] for r in region['reactions'] if r in self.ann})
        out = [GENERATED, define('cellmain', '%\n' + '%\n'.join(pic) + '%\n'),
               define('cellmaintitle', tex(en(cell['title']))), define('cellmainrole', tex(en(cell['role']))),
               define('cellmaincount', placed)]

        # --- the other cells
        cols = []
        for cid in CELL_OTHERS:
            c = cells[cid]
            figure_file(f'f7-{cid}.png')
            lines = []
            if c.get('tissue'):
                for g in tissues[c['tissue']]['groups']:
                    lines.append(f"\\cellmark{{{'ok' if g['state'] == 'on' else 'bad'}}}{{{tex(en(g['title']))}}}")
                said = {en(g['title']) for g in tissues[c['tissue']]['groups']}
                for gone in c.get('absent') or []:
                    if en(gone['title']) not in said:
                        lines.append(f"\\cellmark{{bad}}{{{tex(en(gone['title']))}}}")
            else:
                parts = {}
                for region in c['regions']:
                    name = re.sub(r'\s*\(.*\)$', '', region_name(region))
                    parts.setdefault(name, set()).update(r for r in region['reactions'] if r in self.ann)
                for name, rids in parts.items():
                    if rids:
                        lines.append(f"\\cellpart{{{tex(name)}}}{{{len(rids)}}}")
            cols.append(f"\\cellcol{{fig/f7-{cid}.png}}{{{tex(en(c['title']))}}}{{{tex(en(c['role']))}}}{{%\n" + '%\n'.join(lines) + '%\n}')
        out.append(define('cellothers', '%\n' + '\\hfill%\n'.join(cols) + '%\n'))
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


def page_layout(pdf, sources):
    """One line per page: the headings, figures and tables on it and the blank space at its foot.

    Heights are fractions of the text block, measured from its top; a figure or table is located by
    the first line of its caption. Read with pdftotext (poppler); the margins come from style.tex.
    """
    if not shutil.which('pdftotext'):
        return ['  (pages not listed: pdftotext is not installed)']
    prose = '\n'.join(f.read_text(encoding='utf-8') for f in sources)
    margins = re.search(r'\\geometry\{[^}]*top=([\d.]+)cm[^}]*bottom=([\d.]+)cm', prose)
    top, bottom = [float(v) * 72 / 2.54 for v in (margins.groups() if margins else (2.2, 2.3))]
    titles = set(re.findall(r'\\(?:sub)?section\*?\{([^{}]*)\}', prose))
    xml = subprocess.run(['pdftotext', '-bbox-layout', str(pdf), '-'], capture_output=True, text=True).stdout
    rows = []
    for number, page in enumerate(xml.split('<page ')[1:], 1):
        height = float(re.search(r'height="([\d.]+)"', page).group(1))
        foot, block = height - bottom, height - top - bottom
        marks, last = [], top
        for y0, y1, words in re.findall(r'<line xMin="[\d.]+" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</line>', page, re.S):
            y0, y1 = float(y0), float(y1)
            if y1 > foot + 4:  # the page number
                continue
            last = max(last, y1)
            text = ' '.join(re.findall(r'<word[^>]*>(.*?)</word>', words)).replace('&amp;', '&')
            float_ = re.match(r'(Figure|Table) \d+(?=:)', text)
            if float_:
                marks.append((y0, float_.group(0)))
            elif re.sub(r'^\d+(\.\d+)? ', '', text) in titles:
                marks.append((y0, text if len(text) < 34 else text[:32] + '…'))
        where = ' | '.join(f'{name} {max(0, 100 * (y - top) / block):.0f}%' for y, name in sorted(marks))
        rows.append(f'  p{number:<3} blank {max(0, 100 * (foot - last) / block):4.1f}%   {where}')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--no-build', action='store_true', help='reuse web/data.js instead of running build.py')
    parser.add_argument('--final', action='store_true', help='fail on TODO marks or missing member details')
    parser.add_argument('--layout', action='store_true', help='list where headings, figures and tables fall on the pages')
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
    generated = {
        'data': paper.gen_data(), 'legend': paper.gen_legend(), 'growth': paper.gen_growth(),
        'regmatrix': paper.gen_regmatrix(), 'hubs': paper.gen_hubs_figure(), 'steps': paper.gen_steps(),
        'stepcard': paper.gen_stepcard(), 'enzyme': paper.gen_enzyme(), 'trace': paper.gen_trace(),
        'ledger': paper.gen_ledger(), 'case': paper.gen_case(), 'paths': paper.gen_paths(), 'pairs': paper.gen_pairs(),
        'mapfig': paper.gen_mapfig(), 'switch': paper.gen_switch(), 'cells': paper.gen_cells(),
    }
    # Pictures are named in the sources and in the generated parts.
    source = '\n'.join([f.read_text(encoding='utf-8') for f in sources] + list(generated.values()))
    figures = sorted(set(re.findall(r'\{(fig/[^{}]+\.(?:png|jpg|pdf))\}', source)))
    lost = [f for f in figures if not (SRC_DIR / f).is_file()]
    if lost:
        print(f'error: panels missing from report/paper/: {", ".join(lost)} (run node tools/report_figures.mjs --set paper)')
        return 1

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
    if args.layout:
        print('\n'.join(page_layout(OUT, sources)))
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
