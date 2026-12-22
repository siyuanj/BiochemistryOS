#!/usr/bin/env python3
"""The report's figures as pictures for the slides: each figure whole (without its caption) and
each of its panels on its own, tightly cropped, as PNG files in dist/slides/report-fig/.

They are typeset from the report's own build (dist/report/paper/, written by
tools/report_pdf.py), so they are the very figures of the PDF: the same numbers, fonts and
drawings. Each figure is set once more with the LaTeX preview package, which puts every figure
(or every panel) on a page of its own size; pdftoppm then turns the pages into pictures.

Usage:
  python3 tools/report_pdf.py --final      # if dist/report/paper/ is missing or old
  python3 tools/slide_figures.py [--dpi 300]

Writes fig1.png ... fig8.png and fig1a.png ... fig8c.png. Needs tectonic and pdftoppm (Poppler).
The figures hold no member names (they are only in the report's title block and last section).
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / 'dist' / 'report' / 'paper'
OUT = ROOT / 'dist' / 'slides' / 'report-fig'
FIGURES = [f'fig{i}' for i in range(1, 9)]

# What goes after the report's own preamble: the figures no longer float and lose their
# captions (the caption package defines \caption at \begin{document}, so it is replaced then),
# and the preview package cuts one page per figure or per panel.
BODY = r"""
\usepackage[active,tightpage]{preview}
\setlength\PreviewBorder{4pt}
\renewenvironment{figure}[1][]{\begin{minipage}{\textwidth}}{\end{minipage}}
\AtBeginDocument{\renewcommand{\caption}[2][]{}}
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
    for i, name in enumerate(names, start=1):
        stem = OUT / name
        subprocess.run(['pdftoppm', '-png', '-r', str(dpi), '-f', str(i), '-l', str(i), '-singlefile', str(pdf), str(stem)],
                       check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dpi', type=int, default=300, help='resolution of the pictures (default 300)')
    args = parser.parse_args()
    for tool in ('tectonic', 'pdftoppm', 'pdfinfo'):
        if not shutil.which(tool):
            sys.exit(f'error: {tool} is not installed')
    if not (PAPER / 'report.tex').exists():
        sys.exit('error: dist/report/paper/ is missing: run python3 tools/report_pdf.py --final first')
    panels = [f + p for f in FIGURES for p in panel_letters((PAPER / 'figures' / f'{f}.tex').read_text())]
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='slide-figures-') as tmp:
        build = Path(tmp) / 'paper'
        shutil.copytree(PAPER, build, ignore=shutil.ignore_patterns('report.pdf', 'report.log', '*.aux'))
        rasterize(typeset(build, 'figures', 'figure'), FIGURES, args.dpi)
        rasterize(typeset(build, 'panels', 'panel'), panels, args.dpi)
    print(f'wrote {len(FIGURES)} figures and {len(panels)} panels to {OUT.relative_to(ROOT)}/')
    print('OK')


if __name__ == '__main__':
    main()
