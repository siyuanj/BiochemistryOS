#!/usr/bin/env python3
"""Bring the hand-edited presentation up to date and add four figures of the report to it.

The deck was generated once (build_deck.mjs) and then edited by hand, so it is not generated
again: this script changes only what it names below and leaves everything else as it was found.

- counts in the text and the speaker notes, read from the project (../tools/facts.mjs)
- the seven screenshots (fig/s2..s8), the QR code and the web address
- the film on the video slide, and the length of its play command
- four new slides with figures of the report (../tools/slide_figures.py)
- a plain white background in place of the layouts' gradient pictures

Usage (Python with python-pptx):
  node tools/report_figures.mjs --set slides && python3 tools/slide_figures.py
  python slides/update_deck.py IN.pptx OUT.pptx --film FILM.mp4

Every text it replaces must be in the deck exactly once; otherwise it stops and writes nothing.
"""
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / 'slides' / 'fig'
REPORT_FIG = ROOT / 'dist' / 'slides' / 'report-fig'
OLD_SITE = 'https://siyuanj.github.io/biochem-metabolic-network/'
SITE = 'https://siyuanj.github.io/BiochemistryOS/'

# Slides are found by the start of their title.
NETWORK, REACTION, GROW, TRACE = 'One network', 'Every reaction explained', 'The network grows', 'Following a labeled atom'
COUNT, CELL, CASE = 'The network computes', 'Reactions placed', 'Testing the network'
VIDEO, TEAM, RELATED, CLOSE = 'A short video', 'Built by a team', 'Related work', 'Try it online'
SCREENSHOTS = {NETWORK: 's2-network', REACTION: 's3-reaction', GROW: 's4-grow', TRACE: 's5-trace',
               COUNT: 's6-count', CELL: 's7-cell', CASE: 's8-case'}


def edits(n: dict) -> list[tuple[str, str, str, str]]:
    """(slide, 'text' or 'notes', old, new)"""
    return [
        (NETWORK, 'text', '15 modules', f'{n["modules"]} modules'),
        (NETWORK, 'text', '189 reactions, 152 metabolites', f'{n["reactions"]} reactions, {n["metabolites"]} metabolites'),
        (NETWORK, 'notes', '15 modules, 189 reactions and 152 metabolites',
         f'{n["modules"]} modules, {n["reactions"]} reactions and {n["metabolites"]} metabolites'),
        (REACTION, 'text', 'Elements balanced for 180 reactions', f'Elements balanced for {n["balanced"]} reactions'),
        (TRACE, 'text', '15 textbook problems', f'{n["presets"]} textbook problems'),
        (TRACE, 'text', '53 expected results', f'{n["expectations"]} expected results'),
        (TRACE, 'notes', 'There are 15 presets', f'There are {n["presets"]} presets'),
        (COUNT, 'text', '11 routes', f'{n["ledgers"]} routes'),
        (COUNT, 'notes', 'All 11 routes', f'All {n["ledgers"]} routes'),
        (CELL, 'text', '8 membrane proteins', f'{n["proteins"]} membrane proteins'),
        (RELATED, 'text', OLD_SITE, SITE),
        (CLOSE, 'text', OLD_SITE, SITE),
    ]


# The new slides. Lines are lists of (tone, text): key = blue bold, alt = green bold, text = plain.
# Pictures are columns of files: see arrange().
# The numbers and signs are those of the figures; the hormone line was checked against
# web/data.js: insulin has nine entries, and glucagon acts on the same nine with the other sign.
LEFT, TOP, FULL = 548640, 1175004, 11094415  # EMU; the edges of the title and of the screenshots
TALL, GAP = 5394960, 107600
TEXT_BESIDE = 7282688  # width left for pictures when the text column stands at the right
NEW = [
    dict(after=NETWORK, title='Pathways meet at 24 shared metabolites',
         pictures=[['fig5a'], ['fig5b', 'fig5c']], width=TEXT_BESIDE,
         alt=['Metabolites shared by three or more pathways', 'Route from alanine to glucose', 'Route from glucose to palmitate'],
         lines=[[('key', '24 metabolites'), ('text', ' belong to three or more pathways')],
                [('key', 'Pyruvate joins 6'), ('text', ', glucose 6\u2011phosphate 5')],
                [('text', 'Alanine → glucose: '), ('key', '12 steps, 6 pathways')],
                [('text', 'Glucose → palmitate: '), ('key', '14 steps, 6 pathways')]],
         notes='Where do the pathways meet? Twenty-four metabolites belong to three or more pathways. Pyruvate '
               'joins six of them and glucose 6-phosphate five. The network also finds the shortest route between two '
               'metabolites along the carbon skeleton: alanine to glucose takes 12 steps through six pathways, and '
               'glucose to palmitate takes 14.'),
    dict(after=GROW, title='Shared signals coordinate breakdown and synthesis',
         pictures=[['fig4a']], width=TEXT_BESIDE,
         alt=['Matrix of 19 signals and the 35 enzymes they activate or inhibit'],
         lines=[[('key', '19 signals'), ('text', ' acting on '), ('key', '35 enzymes')],
                [('text', 'Insulin and glucagon: '), ('key', 'opposite effects on nine shared enzymes')],
                [('text', 'ATP, NADH '), ('key', 'slow breakdown'), ('text', '; ADP, AMP '), ('alt', 'speed it up')],
                [('text', 'Citrate '), ('key', 'inhibits PFK-1'), ('text', ', '), ('alt', 'activates ACC')]],
         notes='This matrix puts the regulation of the whole network on one page. Rows are signals, columns are '
               'enzymes: breakdown on the left, synthesis on the right; green activates, red inhibits. Insulin and '
               'glucagon act on nine of the same enzymes, always with opposite effects. ATP and NADH slow breakdown, ADP '
               'and AMP speed it up. Citrate inhibits PFK-1 and activates acetyl-CoA carboxylase, so surplus carbon '
               'goes to fat.'),
    dict(after=CASE, title='Uncontrolled diabetes, step by step',
         pictures=[['fig6c']], width=FULL,
         alt=['Six steps of uncontrolled diabetes with the enzymes and metabolites that rise or fall'],
         box=(LEFT, 5650000, FULL, 640080),
         lines=[[('text', 'No insulin → '), ('key', 'malonyl-CoA falls'), ('text', ' → '), ('key', 'β oxidation speeds up'),
                 ('text', ' → '), ('key', 'ketone bodies accumulate')]],
         notes='The same case as a chain of causes. Without insulin, glucose stays in the blood and the liver makes '
               'more. Malonyl-CoA falls, so fatty acids enter the mitochondria and beta-oxidation speeds up. Acetyl-CoA '
               'cannot all enter the citric acid cycle, because oxaloacetate is drawn off to gluconeogenesis, so it '
               'becomes ketone bodies, and the blood turns acidic.'),
    dict(after=TEAM, title='AI drafts, scripts check, the authors review',
         pictures=[['fig8a'], ['fig8b', 'fig8c']], width=FULL,
         alt=['Workflow: the authors decide, the AI drafts, scripts check, the authors review',
              'What scripts and authors each checked', 'Four errors found before publication and the check that found each'],
         box=None, lines=[],
         notes='This is how we worked with AI. We decide, the AI drafts, scripts check, and we review against the '
               'textbook. On the right are four errors in AI drafts and the check that caught each. Content added after '
               'our manual review has been checked by script; its review by us is still pending.'),
]


def title(slide) -> str:
    for shape in slide.placeholders:
        if shape.placeholder_format.type is not None and 'TITLE' in str(shape.placeholder_format.type):
            return shape.text_frame.text
    return ''


def find(prs, start: str):
    hits = [s for s in prs.slides if title(s).startswith(start)]
    if len(hits) != 1:
        sys.exit(f'error: {len(hits)} slides have a title starting with "{start}"')
    return hits[0]


def runs(root):
    return [t for t in root.iter(qn('a:t')) if t.text]


def picture_part(slide):
    pics = [s for s in slide.shapes if s.shape_type is not None and s._element.tag == qn('p:pic')]
    if len(pics) != 1:
        sys.exit(f'error: "{title(slide)}" has {len(pics)} pictures, expected 1')
    return slide.part.related_part(pics[0]._element.find('.//' + qn('a:blip')).get(qn('r:embed')))


def set_lines(body, lines, tones) -> None:
    """Rewrite a copied text box: one paragraph per line, in the deck's own run formats."""
    tx = body.find(qn('p:txBody'))
    model = tx.findall(qn('a:p'))[0]
    for p in tx.findall(qn('a:p')):
        tx.remove(p)
    for line in lines:
        p = copy.deepcopy(model)
        for child in list(p):
            if child.tag != qn('a:pPr'):
                p.remove(child)
        for tone, text in line:
            r = copy.deepcopy(tones[tone])
            r.find(qn('a:t')).text = text
            p.append(r)
        tx.append(p)


def arrange(columns: list[list[str]], width: int) -> list[tuple[str, int, int, int]]:
    """(file, x, y, width) of pictures in columns of equal height, as large as width and TALL allow."""
    ratio = {}
    for name in sum(columns, []):
        with Image.open(REPORT_FIG / f'{name}.png') as im:
            ratio[name] = im.height / im.width
    slope = [sum(ratio[n] for n in col) for col in columns]  # column height per unit of width, without gaps
    gaps = [GAP * (len(col) - 1) for col in columns]
    room = width - GAP * (len(columns) - 1)
    height = min(TALL, (room + sum(g / k for g, k in zip(gaps, slope))) / sum(1 / k for k in slope))
    placed, x = [], LEFT
    for col, k, g in zip(columns, slope, gaps):
        w, y = (height - g) / k, TOP
        for name in col:
            placed.append((name, round(x), round(y), round(w)))
            y += w * ratio[name] + GAP
        x += w + GAP
    return placed


def add_slide(prs, spec, source, tones) -> None:
    slide = prs.slides.add_slide(source.slide_layout)
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)
    tree = slide.shapes._spTree
    head, body = (copy.deepcopy(e) for e in tree_parts(source))
    tree.append(head)
    texts = runs(head)
    texts[0].text = spec['title']
    for t in texts[1:]:
        t.getparent().getparent().remove(t.getparent())
    for (name, x, y, w), alt in zip(arrange(spec['pictures'], spec['width']), spec['alt'], strict=True):
        pic = slide.shapes.add_picture(str(REPORT_FIG / f'{name}.png'), Emu(x), Emu(y), width=Emu(w))
        pic.name = f'Report figure {name[3:]}'
        pic._element.nvPicPr.cNvPr.set('descr', alt)
    if spec['lines']:
        tree.append(body)
        set_lines(body, spec['lines'], tones)
        if spec.get('box'):
            xfrm = body.find('.//' + qn('a:xfrm'))
            for tag, (a, b), values in (('a:off', ('x', 'y'), spec['box'][:2]), ('a:ext', ('cx', 'cy'), spec['box'][2:])):
                xfrm.find(qn(tag)).set(a, str(values[0]))
                xfrm.find(qn(tag)).set(b, str(values[1]))
    # Copied shapes bring their old ids: number them afresh.
    for i, el in enumerate(tree.iter(qn('p:cNvPr')), start=1):
        el.set('id', str(i))
    set_notes(slide, source, spec['notes'])
    ids = prs.slides._sldIdLst
    new = ids[-1]
    ids.remove(new)
    where = [s.slide_id for s in prs.slides].index(find(prs, spec['after']).slide_id)
    ids.insert(where + 1, new)


def set_notes(slide, source, text: str) -> None:
    """The notes master of this deck is empty, so the notes page is copied from another slide."""
    tree = slide.notes_slide.shapes._spTree
    for shape in source.notes_slide.shapes:
        tree.append(copy.deepcopy(shape._element))
    paragraphs = slide.notes_slide.notes_text_frame.paragraphs
    for p in paragraphs[1:]:
        p._p.getparent().remove(p._p)
    first, *rest = paragraphs[0].runs
    first.text = text
    for r in rest:
        r._r.getparent().remove(r._r)


def tree_parts(slide):
    """The title and the text column of a figure slide."""
    shapes = {s.placeholder_format.idx: s._element for s in slide.placeholders}
    return shapes[100], shapes[101]


def whiten(prs) -> int:
    """Give every layout with a picture background a white one; the slides have none of their own."""
    changed = 0
    for layout in prs.slide_layouts:
        blip = layout._element.find(f"{qn('p:cSld')}/{qn('p:bg')}//{qn('a:blip')}")
        if blip is None:
            continue
        old = layout._element.cSld.find(qn('p:bg'))
        old.addprevious(parse_xml(
            f'<p:bg {nsdecls("p", "a")}><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'))
        old.getparent().remove(old)
        layout.part.drop_rel(blip.get(qn('r:embed')))
        changed += 1
    own = [i for i, s in enumerate(prs.slides, 1) if s._element.cSld.find(qn('p:bg')) is not None]
    if not changed or own:
        sys.exit(f'error: {changed} layouts made white, slides with a background of their own: {own}')
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--film', type=Path, required=True, help='MP4 for the video slide')
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        sys.exit('error: write to a new file, not over the source')
    js = "import('./tools/facts.mjs').then(m => console.log(JSON.stringify(m.buildStats())))"
    counts = json.loads(subprocess.run(['node', '-e', js], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    prs = Presentation(str(args.source))

    for start, where, old, new in edits(counts):
        slide = find(prs, start)
        root = slide.notes_slide._element if where == 'notes' else slide._element
        hits = [t for t in runs(root) if old in t.text]
        if len(hits) != 1:
            sys.exit(f'error: "{old}" is in {len(hits)} places in the {where} of "{start}", expected 1')
        hits[0].text = hits[0].text.replace(old, new)
    links = [r.hyperlink for shape in find(prs, RELATED).shapes if shape.has_text_frame
             for p in shape.text_frame.paragraphs for r in p.runs if r.hyperlink.address == OLD_SITE]
    if len(links) != 1:
        sys.exit(f'error: {len(links)} links to the old address, expected 1')
    links[0].address = SITE

    for start, name in SCREENSHOTS.items():
        picture_part(find(prs, start))._blob = (FIG / f'{name}.png').read_bytes()
    picture_part(find(prs, CLOSE))._blob = (FIG / 'qr.png').read_bytes()

    video = find(prs, VIDEO)
    films = {id(r.target_part): r.target_part for r in video.part.rels.values()
             if not r.is_external and str(r.target_part.partname).endswith('.mp4')}
    if len(films) != 1:
        sys.exit(f'error: {len(films)} films on the video slide, expected 1')
    next(iter(films.values()))._blob = args.film.read_bytes()
    probe = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(args.film)]
    length = round(1000 * float(subprocess.run(probe, capture_output=True, text=True, check=True).stdout))
    for cmd in video._element.iter(qn('p:cmd')):
        if cmd.get('cmd', '').startswith('playFrom'):
            cmd.find('.//' + qn('p:cTn')).set('dur', str(length))

    source = find(prs, NETWORK)
    def tone(slide, color):
        for r in tree_parts(slide)[1].iter(qn('a:r')):
            if r.find('.//' + qn('a:srgbClr')).get('val') == color:
                return r
        sys.exit(f'error: no text in color {color} on "{title(slide)}"')
    tones = {'key': tone(source, '0071E3'), 'text': tone(source, '424245'), 'alt': tone(find(prs, REACTION), '248A3D')}
    for spec in NEW:
        add_slide(prs, spec, source, tones)
    whiten(prs)

    args.target.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(args.target))
    print(f'wrote {args.target} ({len(prs.slides)} slides, {args.target.stat().st_size / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
