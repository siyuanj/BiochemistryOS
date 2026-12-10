#!/usr/bin/env node
// Builds the class presentation, dist/slides/BiochemistryOS.pptx, in the style of the course
// slides (Biochemistry II, Prof. Li): white background, Times New Roman bold throughout, titles
// in blue 3333FF, body text black, key words red FF0000, a second highlight in green 00B050.
// Three slide types copied from the course decks: a chapter cover, a text slide (centered blue
// title, left-aligned bullets) and a figure slide (picture filling the slide, a blue caption
// centered below it, short red notes beside it). The only change is 16:9 instead of 4:3: the
// slide keeps the course decks' 7.5 in height, so every font size stays the same.
//
// Usage:
//   python3 tools/build.py                                # web/data.js must be current
//   node tools/report_figures.mjs --set slides            # retake slides/fig/s*.png
//   (cd slides && npm install && node build_deck.mjs)
//
// The counts on the slides come from `python3 tools/build.py --check` at build time, so they
// follow the data. Names come from report/members.local.json (not in Git, as for the report);
// without it the slides show GitHub user names and the script says so.
import pptxgen from 'pptxgenjs';
import JSZip from 'jszip';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = resolve(fileURLToPath(import.meta.url), '..');
const ROOT = resolve(HERE, '..');
const FIG = join(HERE, 'fig');
const OUT_DIR = join(ROOT, 'dist', 'slides');
const OUT = join(OUT_DIR, 'BiochemistryOS.pptx');
const SITE = 'https://siyuanj.github.io/biochem-metabolic-network/';

// ---- Colors and type, read from the course decks' XML (Ch16, Ch23, Introduction (Part II)) ----
const BLUE = '3333FF';
const RED = 'FF0000';
const GREEN = '00B050';
const BLACK = '000000';
const FONT = 'Times New Roman';
const ZH_FONT = 'KaiTi'; // the course decks gloss Chinese terms in 楷体

// ---- Counts from the build check ----
function buildStats() {
  const out = execFileSync('python3', ['tools/build.py', '--check', '--require-complete', 'all'],
    { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  const lines = out.trim().split('\n');
  if (lines[lines.length - 1].trim() !== 'OK') throw new Error('tools/build.py --check did not end in OK');
  const grab = (re, what) => {
    const m = out.match(re);
    if (!m) throw new Error(`could not read ${what} from the build summary`);
    return m.slice(1).map(Number);
  };
  const [modules, reactions, annotated, metabolites] =
    grab(/modules (\d+), reactions (\d+) \((\d+) fully annotated\), metabolites (\d+)/, 'modules');
  const [balanced] = grab(/mass balance verified for (\d+) reactions/, 'mass balance');
  const [casesReady, cases] = grab(/cases ready (\d+)\/(\d+)/, 'cases');
  const [presets, expectations] = grab(/(\d+) presets \((\d+) expectations checked\)/, 'tracing presets');
  const [ledgers, ledgersChecked] = grab(/energy ledgers: (\d+) routes .*?; (\d+) checked/, 'ledgers');
  const [cellTypes] = grab(/cell view: (\d+) cell types/, 'cell types');
  const [proteins] = grab(/membrane proteins outlined from PDB structures: (\d+)/, 'PDB outlines');
  if (annotated !== reactions || casesReady !== cases || ledgersChecked !== ledgers) {
    throw new Error('the slides say every reaction is annotated, every case ready and every ledger checked; the data no longer agree');
  }
  const stages = JSON.parse(readFileSync(join(ROOT, 'data', 'stages.json'), 'utf8'));
  const steps = (Array.isArray(stages) ? stages : stages.stages).length;
  return { modules, reactions, metabolites, balanced, cases, presets, expectations, ledgers, cellTypes, proteins, steps };
}

function memberNames() {
  const handles = ['siyuanj', 'quanshengjie604-beep', 'ChristAmour8', 'gjt'];
  const file = join(ROOT, 'report', 'members.local.json');
  const local = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
  const missing = handles.filter((h) => !(local[h] && String(local[h].name || '').trim()));
  if (missing.length) console.warn(`names not in report/members.local.json, GitHub user names used: ${missing.join(', ')}`);
  return Object.fromEntries(handles.map((h) => [h, (local[h] && String(local[h].name || '').trim()) || h]));
}

// ---- Text helpers: every run bold Times New Roman; color per run ----
const run = (text, color = BLACK, extra = {}) => ({ text, options: { color, bold: true, fontFace: FONT, ...extra } });
const zh = (text, color) => run(text, color, { fontFace: ZH_FONT });
// Subscripts and superscripts as real formatting, as in the course decks: "CO_{2}", "^{14}C".
const chem = (text, color = BLACK) => text.split(/(_\{[^}]*\}|\^\{[^}]*\})/).filter(Boolean).map((t) =>
  t[0] === '_' ? run(t.slice(2, -1), color, { subscript: true })
    : t[0] === '^' ? run(t.slice(2, -1), color, { superscript: true }) : run(t, color));
// A paragraph from runs; `last` leaves off the line break. Paragraph options (bullet, spacing)
// go on every run: pptxgenjs reads them from more than the first run of a paragraph.
const para = (runs, last, extra = {}) => runs.map((r, i) => ({
  text: r.text,
  options: { ...r.options, ...extra, ...(i === runs.length - 1 && !last ? { breakLine: true } : {}) },
}));

const W = 13.333; // 16:9 at the course decks' 7.5 in height
const H = 7.5;

function build(stats, names) {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE';
  pres.title = 'BiochemistryOS';
  pres.subject = 'A metabolic reaction network: comprehensive homework, Biochemistry II';
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

  // Chapter cover (as "Chapter 16 / The Citric Acid Cycle"): blue name, black title, a red
  // and a green one-line description.
  pres.defineSlideMaster({
    title: 'Cover',
    background: { color: 'FFFFFF' },
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.45, w: W - 1.2, h: 1.25, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 66, bold: true, color: BLUE, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'subtitle', type: 'body', x: 0.9, y: 1.75, w: W - 1.8, h: 2.05, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 40, bold: true, color: BLACK, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'red', type: 'body', x: 0.9, y: 4.0, w: W - 1.8, h: 0.6, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 28, bold: true, color: RED, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'green', type: 'body', x: 0.9, y: 4.6, w: W - 1.8, h: 0.6, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 28, bold: true, color: GREEN, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'team', type: 'body', x: 0.9, y: 5.75, w: W - 1.8, h: 1.1, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 24, bold: true, color: BLACK, margin: 0 }, text: '' } },
    ],
  });
  // Text slide (as "2. Pyruvate is oxidized to acetyl-CoA ..."): centered blue title, bullets.
  pres.defineSlideMaster({
    title: 'Text',
    background: { color: 'FFFFFF' },
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.25, w: W - 1.0, h: 1.3, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 40, bold: true, color: BLUE, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'body', type: 'body', x: 0.6, y: 1.75, w: W - 1.2, h: 5.4, align: 'left', valign: 'top', fontFace: FONT, fontSize: 28, bold: true, color: BLACK, margin: 0 }, text: '' } },
    ],
  });
  // Figure slide (as "Reactions of the citric acid cycle"): picture, blue caption centered
  // below, red notes beside it.
  pres.defineSlideMaster({
    title: 'Figure',
    background: { color: 'FFFFFF' },
    objects: [
      { placeholder: { options: { name: 'caption', type: 'body', x: 0.35, y: 6.48, w: W - 0.7, h: 0.8, align: 'center', valign: 'middle', fontFace: FONT, fontSize: 28, bold: true, color: BLUE, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'notes', type: 'body', x: 9.3, y: 0.35, w: 3.7, h: 5.95, align: 'left', valign: 'middle', fontFace: FONT, fontSize: 24, bold: true, color: RED, margin: 0 }, text: '' } },
    ],
  });

  // Screenshots are 1280 x 900 at device scale 2; this keeps their shape.
  const PIC = { x: 0.35, y: 0.3, h: 6.05 };
  PIC.w = PIC.h * 1280 / 900;
  const figure = (file, caption, notes, speaker, alt) => {
    const s = pres.addSlide({ masterName: 'Figure' });
    s.addImage({ path: join(FIG, file), ...PIC, altText: alt });
    s.addText(chem(caption, BLUE), { placeholder: 'caption' });
    s.addText(notes.flatMap((n, i) => para(n, i === notes.length - 1, { paraSpaceAfter: 14 })), { placeholder: 'notes' });
    s.addNotes(speaker);
    return s;
  };

  // 1. Cover
  {
    const s = pres.addSlide({ masterName: 'Cover' });
    s.addText('BiochemistryOS', { placeholder: 'title' });
    s.addText('A Metabolic Reaction Network of Carbohydrates, Lipids, Amino Acids and Nucleotides', { placeholder: 'subtitle' });
    s.addText('Part II metabolism as one network you can explore', { placeholder: 'red' });
    s.addText('Comprehensive Homework, Biochemistry II', { placeholder: 'green' });
    s.addText(Object.values(names).join('      '), { placeholder: 'team' });
    s.addNotes('BiochemistryOS is our metabolic network: the metabolism of Part II of the textbook, built as one network that can be explored in several ways. In the next few minutes we show what it can do.');
  }

  // 2. The whole network
  figure('s2-network.png',
    'One network: carbohydrates, lipids, amino acids, nucleotides',
    [
      [run(`${stats.modules} modules`, RED)],
      [run(`${stats.reactions} reactions, ${stats.metabolites} metabolites`, RED)],
      [run('Every reaction: ', BLACK), run('enzyme, EC number, textbook source', RED)],
      [run('Click a metabolite: only its direct neighbors stay', RED)],
    ],
    `This is the whole network: ${stats.modules} modules, ${stats.reactions} reactions and ${stats.metabolites} metabolites, from glycolysis to nucleotide synthesis and the plant pathways. Every reaction carries its enzyme, EC number and a textbook page. Clicking any metabolite keeps only the reactions directly connected to it, which shows how pathways meet.`,
    'The whole metabolic network, with the Atlas overview window');

  // 3. One reaction in detail
  figure('s3-reaction.png',
    'Every reaction explained: phosphofructokinase-1',
    [
      [run('Equation in structures: ', BLACK), run('changed atoms marked', RED)],
      [run(`Elements balanced for ${stats.balanced} reactions`, RED)],
      [run('Inhibited by ', BLACK), run('ATP, citrate', RED)],
      [run('Activated by ', BLACK), run('AMP, ADP, fructose 2,6-bisphosphate', GREEN)],
      [run('Word roots: ', BLACK), run('phospho + fructo + kin + ase', RED)],
    ],
    'Each reaction opens a details page. For PFK-1 it draws the reaction in structural formulas and marks the atoms that change, checks that the elements balance, and lists the regulation from the textbook: ATP and citrate inhibit, AMP, ADP and fructose 2,6-bisphosphate activate. The English enzyme name is split into word roots, which helps with the terminology.',
    'Details window of phosphofructokinase-1: structural equation and regulation');

  // 4. Growth
  figure('s4-grow.png',
    'The network grows step by step, driven by metabolic needs',
    [
      [run(`${stats.steps} steps`, RED), run(', each: ', BLACK), run('need → pathway → conflict → regulation', RED)],
      [run('Step 8: gluconeogenesis (', RED), zh('糖异生', RED), run(') + glycolysis = futile cycle', RED)],
      [run('F-2,6-BP ', BLACK), run('activates PFK-1', GREEN), run(', ', BLACK), run('inhibits FBPase-1', RED)],
    ],
    `In Grow mode the network starts empty and grows in ${stats.steps} steps; each step adds a pathway because of a need. Step 8: during fasting the brain still needs glucose, so gluconeogenesis is added. If it ran together with glycolysis it would only waste ATP, a futile cycle. Fructose 2,6-bisphosphate solves this: it activates PFK-1 and inhibits FBPase-1, so the two pathways are regulated reciprocally.`,
    'Grow mode at step 8, gluconeogenesis, with need, conflict and regulation');

  // 5. Tracing
  figure('s5-trace.png',
    'Following a labeled atom: [1-^{14}C]glucose',
    [
      [run('Labels move by the atom mapping of each reaction', RED)],
      [run('Trace forward, or back to where an atom came from', RED)],
      [run(`${stats.presets} textbook problems and classic experiments`, RED)],
      [run(`${stats.expectations} expected results checked against the textbook by script`, BLACK)],
    ],
    `Tracing follows a labeled atom. Here carbon 1 of glucose is labeled, as in Chapter 16, Problem 18, and we see where it ends up step by step. It can also run backward: where did this atom come from. There are ${stats.presets} presets from textbook problems and classic experiments, and a script checks each against the textbook answer.`,
    'Trace mode: the label from carbon 1 of glucose spread over the network');

  // 6. Energy ledger
  figure('s6-count.png',
    'The network computes overall equations and ATP yields',
    [
      [...chem('Glucose → 6 CO_{2}:', BLACK)],
      [...chem('10 NADH, 2 FADH_{2},', RED)],
      [run('2 ATP, 2 GTP', RED)],
      [run('= 30–32 ATP, as in Table 16-1', RED)],
      [run(`${stats.ledgers} routes, each checked against the textbook`, RED)],
      [run('Substrate cycles: ', BLACK), run('PFK-1 and FBPase-1 together cost ATP', RED)],
    ],
    `The network adds up a route by itself. For the complete oxidation of glucose it finds 10 NADH, 2 FADH2, 2 ATP and 2 GTP, that is 30 to 32 ATP, the same as Table 16-1. All ${stats.ledgers} routes are checked against the textbook. It also shows what a substrate cycle costs.`,
    'Energy ledger: the complete oxidation of glucose summed from the network');

  // 7. Cell view
  figure('s7-cell.png',
    'Reactions placed where they occur: the hepatocyte',
    [
      [run(`${stats.cellTypes} cell types, from hepatocyte to leaf cell`, RED)],
      [run('Cytosol, mitochondrion, membranes, ER', RED)],
      [run('Each tissue: main jobs and missing reactions, with textbook reasons', RED)],
      [run(`${stats.proteins} membrane proteins drawn from PDB structures, to scale`, BLACK)],
    ],
    `The cell view writes every reaction where it happens: cytosol, mitochondrial matrix, inner membrane, ER. There are ${stats.cellTypes} cell types; for each tissue it marks what the cell mainly does and what it lacks, with the textbook reason. The membrane proteins of the respiratory chain and the transporters are drawn from real PDB structures, to scale.`,
    'Cell view of the hepatocyte with its compartments');

  // 8. Cases
  figure('s8-case.png',
    'Testing the network: uncontrolled diabetes',
    [
      [run(`${stats.cases} diseases and drugs`, RED)],
      [run('↑ ', RED), run('gluconeogenesis, fatty acid oxidation, ketone bodies', RED)],
      [run('↓ ', GREEN), run('glucose uptake, glycolysis, fatty acid synthesis', GREEN)],
      [run('Every step with its textbook pages', BLACK)],
    ],
    `Finally we test the network. Choosing a disease or a drug shows which reactions speed up, slow down or stop. In uncontrolled diabetes, glucose uptake, glycolysis and fatty acid synthesis go down; gluconeogenesis, beta-oxidation and ketone body formation go up, which leads to ketoacidosis. There are ${stats.cases} such cases, each explained step by step with textbook pages.`,
    'Case mode: uncontrolled diabetes, reactions marked faster or slower');

  // 9. Team and AI
  {
    const s = pres.addSlide({ masterName: 'Text' });
    s.addText('Built by a team of four, with AI as a tool', { placeholder: 'title' });
    const items = [
      [run(`${names.siyuanj}  `, RED), run('the network, the web app and the report')],
      [run(`${names['quanshengjie604-beep']}  `, RED), run('photosynthesis, glyoxylate cycle, photorespiration; checked word roots and tracing')],
      [run(`${names.ChristAmour8}  `, RED), run('five disease and drug cases, fructose module; checked EC numbers and regulation')],
      [run(`${names.gjt}  `, RED), run('brainstorming, blood glucose model, course pathway tables')],
      [run('AI  ', RED), run('drafted data and text; '), run('scripts', GREEN), run(' checked mass balance and EC numbers; '), run('we', GREEN), run(' checked the content against Lehninger')],
      [run('e.g. a draft called CAT I the first step of the carnitine shuttle; the textbook (p. 671) says the '), run('second', RED)],
    ];
    s.addText(items.flatMap((r, i) => para(r, i === items.length - 1, { bullet: { indent: 24 }, paraSpaceAfter: 8 })),
      { placeholder: 'body', fontSize: 24 });
    s.addNotes('Four of us built it. AI tools drafted data and text; scripts checked mass balance, formulas and EC numbers; and we checked the content against Lehninger. One example: a draft called carnitine acyltransferase I the first step of the carnitine shuttle, while the textbook, page 671, calls it the second.');
  }

  // 10. Try it
  {
    const s = pres.addSlide({ masterName: 'Cover' });
    s.addText('Try it online', { placeholder: 'title' });
    s.addImage({ path: join(FIG, 'qr.png'), x: (W - 3.1) / 2, y: 2.15, w: 3.1, h: 3.1, altText: 'QR code for the web address' });
    s.addText(SITE, { placeholder: 'team', fontSize: 28 });
    s.addNotes('The network is online at this address; scan the code to open it on your phone.');
  }
  return pres;
}

// pptxgenjs writes Office's palette into the theme; give PowerPoint the course decks' colors so
// they come up first in the color picker (text 2 is the title blue, as in the course decks).
async function setThemeColors(file) {
  const zip = await JSZip.loadAsync(readFileSync(file));
  const part = 'ppt/theme/theme1.xml';
  const slots = { dk1: BLACK, lt1: 'FFFFFF', dk2: BLUE, lt2: 'FFFFFF', accent1: BLUE, accent2: RED, accent3: GREEN, accent4: '00CC00', accent5: 'CC0000', accent6: '0000CC', hlink: '0000FF', folHlink: '800080' };
  const scheme = '<a:clrScheme name="Biochemistry II">' + Object.entries(slots).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join('') + '</a:clrScheme>';
  const xml = await zip.file(part).async('string');
  const out = xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme);
  if (!out.includes(scheme)) throw new Error('no color scheme in the theme to replace');
  zip.file(part, out);
  // Copy only the parts: folder entries are not parts, and cloud services fail to open decks
  // that carry them (JSZip's remove() on a folder would take its files too).
  const clean = new JSZip();
  for (const [name, entry] of Object.entries(zip.files)) {
    if (!entry.dir) clean.file(name, await entry.async('uint8array'), { createFolders: false });
  }
  writeFileSync(file, await clean.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
}

const stats = buildStats();
const names = memberNames();
for (const f of ['s2-network', 's3-reaction', 's4-grow', 's5-trace', 's6-count', 's7-cell', 's8-case', 'qr']) {
  if (!existsSync(join(FIG, f + '.png'))) throw new Error(`slides/fig/${f}.png is missing: run node tools/report_figures.mjs --set slides`);
}
mkdirSync(OUT_DIR, { recursive: true });
await build(stats, names).writeFile({ fileName: OUT });
await setThemeColors(OUT);
console.log(`wrote ${OUT.slice(ROOT.length + 1)}`);
