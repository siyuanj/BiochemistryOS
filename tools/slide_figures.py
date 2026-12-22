#!/usr/bin/env python3
"""The report's figures as pictures for the slides: each figure whole (without its caption) and
each of its panels on its own, tightly cropped, as PNG files in dist/slides/report-fig/.

They are typeset from the report's own build (dist/report/paper/, written by
tools/report_pdf.py), so they are the figures of the PDF: the same numbers, fonts and
drawings. Only what points to other parts of the report is left out (SLIDE_EDITS: the panel
letters, "as in Figure 2" and the like). Each figure is set once more with the LaTeX preview package, which puts every figure
(or every panel) on a page of its own size; pdftocairo then turns the pages into pictures with a
transparent background.

Usage:
  python3 tools/report_pdf.py --final      # if dist/report/paper/ is missing or old
  python3 tools/slide_figures.py [--dpi 300]

Writes fig1.png ... fig8.png and fig1a.png ... fig8c.png. Needs tectonic and pdftocairo (Poppler).
The figures hold no member names (they are only in the report's title block and last section).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / 'dist' / 'report' / 'paper'
OUT = ROOT / 'dist' / 'slides' / 'report-fig'
FIGURES = [f'fig{i}' for i in range(1, 9)]

# What means nothing outside the report: (file, text, replacement). Each text must be there exactly
# once, so a change in the report stops this script instead of slipping through.
SLIDE_EDITS = [
    ('style.tex', r'\bfseries\color{ink}#3}\hspace{0.5em}%', r'\bfseries\color{ink}}%'),
    ('figures/fig1.tex', ' (Figure 8)}', '}'),
    ('figures/fig1.tex', 'This report}}', 'Report}}'),
    ('figures/fig4.tex', "color of the enzyme's pathway, as in Figure 2", "color of the enzyme's pathway"),
]

# What goes after the report's own preamble: the figures no longer float and lose their
# captions (the caption package defines \caption at \begin{document}, so it is replaced then),
# and the preview package cuts one page per figure or per panel.
BODY = r"""
\usepackage[active,tightpage]{preview}
\setlength\PreviewBorder{0.5pt}
\renewenvironment{figure}[1][]{\begin{minipage}{\textwidth}}{\end{minipage}}
\AtBeginDocument{\renewcommand{\caption}[2][]{}\renewcommand{\figtag}[1]{}}
\PreviewEnvironment{%(env)s}
\begin{document}
%(inputs)s
\end{document}
"""


def panel_letters(tex: str) -> list[str]:
    """The letters of a figure's panels, in the order they are typeset."""
    return re.findall(r'\\begin\{panel\}(?:\[[^\]]*\])?\{[^}]*\}\{([a-z])\}', tex)


def typeset(build: Path, name: str, env: str) -> Path:
    preamble = (build / 'report.tex').read_text().split(r'\begin{document}')[0]
    inputs = '\n'.join(rf'\input{{figures/{f}}}' for f in FIGURES)
    (build / f'{name}.tex').write_text(preamble + BODY % {'env': env, 'inputs': inputs})
    run = subprocess.run(['tectonic', '--keep-logs', f'{name}.tex'], cwd=build, capture_output=True, text=True)
    if run.returncode != 0:
        sys.exit(f'tectonic failed on {name}.tex:\n{run.stderr[-2000:]}')
    return build / f'{name}.pdf'


def pages(pdf: Path) -> int:
    info = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))


def rasterize(pdf: Path, names: list[str], dpi: int) -> None:
    if pages(pdf) != len(names):
        sys.exit(f'{pdf.name} has {pages(pdf)} pages, expected {len(names)} ({", ".join(names)})')

    def one(page: int, name: str) -> None:
        subprocess.run(['pdftocairo', '-png', '-transp', '-r', str(dpi), '-f', str(page), '-l', str(page), '-singlefile',
                        str(pdf), str(OUT / name)], check=True)
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        list(pool.map(one, range(1, len(names) + 1), names))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dpi', type=int, default=300, help='resolution of the pictures (default 300)')
    args = parser.parse_args()
    for tool in ('tectonic', 'pdftocairo', 'pdfinfo'):
        if not shutil.which(tool):
            sys.exit(f'error: {tool} is not installed')
    if not (PAPER / 'report.tex').exists():
        sys.exit('error: dist/report/paper/ is missing: run python3 tools/report_pdf.py --final first')
    panels = [f + p for f in FIGURES for p in panel_letters((PAPER / 'figures' / f'{f}.tex').read_text())]
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='slide-figures-') as tmp:
        build = Path(tmp) / 'paper'
        shutil.copytree(PAPER, build, ignore=shutil.ignore_patterns('report.pdf', 'report.log', '*.aux'))
        for file, old, new in SLIDE_EDITS:
            text = (build / file).read_text()
            if text.count(old) != 1:
                sys.exit(f'error: {file} no longer has {old!r} exactly once: update SLIDE_EDITS')
            (build / file).write_text(text.replace(old, new))
        # Two separate jobs in one folder: their output names differ.
        with ThreadPoolExecutor(max_workers=2) as pool:
            figures = pool.submit(typeset, build, 'figures', 'figure')
            cut = pool.submit(typeset, build, 'panels', 'panel')
            rasterize(figures.result(), FIGURES, args.dpi)
            rasterize(cut.result(), panels, args.dpi)
    print(f'wrote {len(FIGURES)} figures and {len(panels)} panels to {OUT.relative_to(ROOT)}/')
    print('OK')


if __name__ == '__main__':
    main()
