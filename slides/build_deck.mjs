#!/usr/bin/env node
// Builds the class presentation in two looks from one set of words and pictures:
//
//   dist/slides/BiochemistryOS.pptx          in the style of the course slides (Biochemistry II,
//       Prof. Li): white background, Times New Roman bold throughout, titles in blue 3333FF,
//       body text black, key words red FF0000, a second highlight green 00B050. The course
//       decks' three slide types: a chapter cover, a text slide (centered blue title,
//       left-aligned bullets) and a figure slide (picture filling the slide, a blue caption
//       centered below, short red notes beside it). The only change is 16:9 instead of 4:3:
//       the slide keeps the course decks' 7.5 in height, so every font size stays the same.
//   dist/slides/BiochemistryOS-keynote.pptx  a product-launch look in Apple's light style:
//       white background with a faint blue light from above, near-black Arial headlines, dark
//       gray text, key words in blue 0071E3 and the second highlight in green 248A3D,
//       screenshots with a hairline edge and a soft shadow, the team as cards.
//
// The text is written once (slides(), below) with tones instead of colors: title, key (red in
// the course look), alt (green) and text (black); each look maps the tones to its colors.
//
// Usage:
//   python3 tools/build.py                                # web/data.js must be current
//   node tools/report_figures.mjs --set slides            # retake slides/fig/s*.png
//   (cd slides && npm install && node build_deck.mjs [--look course|keynote])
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
import { deflateSync, crc32 } from 'node:zlib';

const HERE = resolve(fileURLToPath(import.meta.url), '..');
const ROOT = resolve(HERE, '..');
const FIG = join(HERE, 'fig');
const OUT_DIR = join(ROOT, 'dist', 'slides');
const SITE = 'https://siyuanj.github.io/biochem-metabolic-network/';
const W = 13.333; // 16:9 at the course decks' 7.5 in height
const H = 7.5;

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

// ---- The words, once. A run is { text, tone, sub?, sup?, zh? }; a line is an array of runs ----
const t = (text, tone = 'text') => ({ text, tone });
const zh = (text, tone) => ({ text, tone, zh: true });
// Subscripts and superscripts as real formatting: "CO_{2}", "^{14}C".
const chem = (text, tone = 'text') => text.split(/(_\{[^}]*\}|\^\{[^}]*\})/).filter(Boolean).map((s) =>
  s[0] === '_' ? { text: s.slice(2, -1), tone, sub: true }
    : s[0] === '^' ? { text: s.slice(2, -1), tone, sup: true } : { text: s, tone });

function slides(stats, names) {
  return [
    {
      kind: 'cover',
      title: 'BiochemistryOS',
      subtitle: 'A Metabolic Reaction Network of Carbohydrates, Lipids, Amino Acids and Nucleotides',
      key: 'Part II metabolism as one network you can explore',
      alt: 'Comprehensive Homework, Biochemistry II',
      team: Object.values(names),
      notes: 'BiochemistryOS is our metabolic network: the metabolism of Part II of the textbook, built as one network that can be explored in several ways. In the next few minutes we show what it can do.',
    },
    {
      kind: 'figure', image: 's2-network.png', alt: 'The whole metabolic network, with the Atlas overview window',
      caption: 'One network: carbohydrates, lipids, amino acids, nucleotides',
      points: [
        [t(`${stats.modules} modules`, 'key')],
        [t(`${stats.reactions} reactions, ${stats.metabolites} metabolites`, 'key')],
        [t('Every reaction: '), t('enzyme, EC number, textbook source', 'key')],
        [t('Click a metabolite: only its direct neighbors stay', 'key')],
      ],
      notes: `This is the whole network: ${stats.modules} modules, ${stats.reactions} reactions and ${stats.metabolites} metabolites, from glycolysis to nucleotide synthesis and the plant pathways. Every reaction carries its enzyme, EC number and a textbook page. Clicking any metabolite keeps only the reactions directly connected to it, which shows how pathways meet.`,
    },
    {
      kind: 'figure', image: 's3-reaction.png', alt: 'Details window of phosphofructokinase-1: structural equation and regulation',
      caption: 'Every reaction explained: phosphofructokinase-1',
      points: [
        [t('Equation in structures: '), t('changed atoms marked', 'key')],
        [t(`Elements balanced for ${stats.balanced} reactions`, 'key')],
        [t('Inhibited by '), t('ATP, citrate', 'key')],
        [t('Activated by '), t('AMP, ADP, fructose 2,6-bisphosphate', 'alt')],
        [t('Word roots: '), t('phospho + fructo + kin + ase', 'key')],
      ],
      notes: 'Each reaction opens a details page. For PFK-1 it draws the reaction in structural formulas and marks the atoms that change, checks that the elements balance, and lists the regulation from the textbook: ATP and citrate inhibit, AMP, ADP and fructose 2,6-bisphosphate activate. The English enzyme name is split into word roots, which helps with the terminology.',
    },
    {
      kind: 'figure', image: 's4-grow.png', alt: 'Grow mode at step 8, gluconeogenesis, with need, conflict and regulation',
      caption: 'The network grows step by step, driven by metabolic needs',
      points: [
        [t(`${stats.steps} steps`, 'key'), t(', each: '), t('need → pathway → conflict → regulation', 'key')],
        [t('Step 8: gluconeogenesis (', 'key'), zh('糖异生', 'key'), t(') + glycolysis = futile cycle', 'key')],
        [t('F-2,6-BP '), t('activates PFK-1', 'alt'), t(', '), t('inhibits FBPase-1', 'key')],
      ],
      notes: `In Grow mode the network starts empty and grows in ${stats.steps} steps; each step adds a pathway because of a need. Step 8: during fasting the brain still needs glucose, so gluconeogenesis is added. If it ran together with glycolysis it would only waste ATP, a futile cycle. Fructose 2,6-bisphosphate solves this: it activates PFK-1 and inhibits FBPase-1, so the two pathways are regulated reciprocally.`,
    },
    {
      kind: 'figure', image: 's5-trace.png', alt: 'Trace mode: the label from carbon 1 of glucose spread over the network',
      caption: 'Following a labeled atom: [1-^{14}C]glucose',
      points: [
        [t('Labels move by the atom mapping of each reaction', 'key')],
        [t('Trace forward, or back to where an atom came from', 'key')],
        [t(`${stats.presets} textbook problems and classic experiments`, 'key')],
        [t(`${stats.expectations} expected results checked against the textbook by script`)],
      ],
      notes: `Tracing follows a labeled atom. Here carbon 1 of glucose is labeled, as in Chapter 16, Problem 18, and we see where it ends up step by step. It can also run backward: where did this atom come from. There are ${stats.presets} presets from textbook problems and classic experiments, and a script checks each against the textbook answer.`,
    },
    {
      kind: 'figure', image: 's6-count.png', alt: 'Energy ledger: the complete oxidation of glucose summed from the network',
      caption: 'The network computes overall equations and ATP yields',
      points: [
        chem('Glucose → 6 CO_{2}:'),
        chem('10 NADH, 2 FADH_{2},', 'key'),
        [t('2 ATP, 2 GTP', 'key')],
        [t('= 30–32 ATP, as in Table 16\u20111', 'key')], // non-breaking hyphen: no break inside 16-1
        [t(`${stats.ledgers} routes, each checked against the textbook`, 'key')],
        [t('Substrate cycles: '), t('PFK-1 and FBPase-1 together cost ATP', 'key')],
      ],
      notes: `The network adds up a route by itself. For the complete oxidation of glucose it finds 10 NADH, 2 FADH2, 2 ATP and 2 GTP, that is 30 to 32 ATP, the same as Table 16-1. All ${stats.ledgers} routes are checked against the textbook. It also shows what a substrate cycle costs.`,
    },
    {
      kind: 'figure', image: 's7-cell.png', alt: 'Cell view of the hepatocyte with its compartments',
      caption: 'Reactions placed where they occur: the hepatocyte',
      points: [
        [t(`${stats.cellTypes} cell types, from hepatocyte to leaf cell`, 'key')],
        [t('Cytosol, mitochondrion, membranes, ER', 'key')],
        [t('Each tissue: main jobs and missing reactions, with textbook reasons', 'key')],
        [t(`${stats.proteins} membrane proteins drawn from PDB structures, to scale`)],
      ],
      notes: `The cell view writes every reaction where it happens: cytosol, mitochondrial matrix, inner membrane, ER. There are ${stats.cellTypes} cell types; for each tissue it marks what the cell mainly does and what it lacks, with the textbook reason. The membrane proteins of the respiratory chain and the transporters are drawn from real PDB structures, to scale.`,
    },
    {
      kind: 'figure', image: 's8-case.png', alt: 'Case mode: uncontrolled diabetes, reactions marked faster or slower',
      caption: 'Testing the network: uncontrolled diabetes',
      points: [
        [t(`${stats.cases} diseases and drugs`, 'key')],
        [t('↑ ', 'key'), t('gluconeogenesis, fatty acid oxidation, ketone bodies', 'key')],
        [t('↓ ', 'alt'), t('glucose uptake, glycolysis, fatty acid synthesis', 'alt')],
        [t('Every step with its textbook pages')],
      ],
      notes: `Finally we test the network. Choosing a disease or a drug shows which reactions speed up, slow down or stop. In uncontrolled diabetes, glucose uptake, glycolysis and fatty acid synthesis go down; gluconeogenesis, beta-oxidation and ketone body formation go up, which leads to ketoacidosis. There are ${stats.cases} such cases, each explained step by step with textbook pages.`,
    },
    {
      kind: 'team',
      title: 'Built by a team of four, with AI as a tool',
      members: [
        { label: names.siyuanj, body: [t('the network, the web app and the report')] },
        { label: names['quanshengjie604-beep'], body: [t('photosynthesis, glyoxylate cycle, photorespiration; checked word roots and tracing')] },
        { label: names.ChristAmour8, body: [t('five disease and drug cases, fructose module; checked EC numbers and regulation')] },
        { label: names.gjt, body: [t('brainstorming, blood glucose model, course pathway tables')] },
      ],
      ai: { label: 'AI', body: [t('drafted data and text; '), t('scripts', 'alt'), t(' checked mass balance and EC numbers; '), t('we', 'alt'), t(' checked the content against Lehninger')] },
      example: [t('e.g. a draft called CAT I the first step of the carnitine shuttle; the textbook (p. 671) says the '), t('second', 'key')],
      notes: 'Four of us built it. AI tools drafted data and text; scripts checked mass balance, formulas and EC numbers; and we checked the content against Lehninger. One example: a draft called carnitine acyltransferase I the first step of the carnitine shuttle, while the textbook, page 671, calls it the second.',
    },
    {
      kind: 'closing', title: 'Try it online', image: 'qr.png', alt: 'QR code for the web address', url: SITE,
      notes: 'The network is online at this address; scan the code to open it on your phone.',
    },
  ];
}

// ---- Shared rendering helpers ----
// Runs in a look's colors and fonts. Paragraph options (bullet, spacing) go on every run:
// pptxgenjs reads them from more than the first run of a paragraph.
function runs(line, look, base = {}, last = true, para = {}) {
  return line.map((r, i) => ({
    text: r.text,
    options: {
      color: look.colors[r.tone], bold: look.bold, fontFace: r.zh ? look.zhFont : look.font,
      ...(r.sub ? { subscript: true } : {}), ...(r.sup ? { superscript: true } : {}),
      ...base, ...para, ...(i === line.length - 1 && !last ? { breakLine: true } : {}),
    },
  }));
}
const lines = (ls, look, base, para) => ls.flatMap((l, i) => runs(l, look, base, i === ls.length - 1, para));
const ph = (name, type, x, y, w, h, o) => ({ placeholder: { options: { name, type, x, y, w, h, margin: 0, ...o }, text: '' } });

// Screenshots are 1280 x 900 at device scale 2.
const SHOT = 1280 / 900;

// ---- Look 1: the course slides ----
const COURSE = {
  name: 'course', file: 'BiochemistryOS.pptx', font: 'Times New Roman', zhFont: 'KaiTi', bold: true,
  colors: { title: '3333FF', key: 'FF0000', alt: '00B050', text: '000000' },
  theme: { dk1: '000000', lt1: 'FFFFFF', dk2: '3333FF', lt2: 'FFFFFF', accent1: '3333FF', accent2: 'FF0000', accent3: '00B050', accent4: '00CC00', accent5: 'CC0000', accent6: '0000CC', hlink: '0000FF', folHlink: '800080' },
  render(pres, deck) {
    const C = this.colors;
    const f = { fontFace: this.font, bold: true };
    // Chapter cover (as "Chapter 16 / The Citric Acid Cycle").
    pres.defineSlideMaster({
      title: 'Cover', background: { color: 'FFFFFF' },
      objects: [
        ph('title', 'title', 0.6, 0.45, W - 1.2, 1.25, { align: 'center', valign: 'middle', fontSize: 66, color: C.title, ...f }),
        ph('subtitle', 'body', 0.9, 1.75, W - 1.8, 2.05, { align: 'center', valign: 'middle', fontSize: 40, color: C.text, ...f }),
        ph('red', 'body', 0.9, 4.0, W - 1.8, 0.6, { align: 'center', valign: 'middle', fontSize: 28, color: C.key, ...f }),
        ph('green', 'body', 0.9, 4.6, W - 1.8, 0.6, { align: 'center', valign: 'middle', fontSize: 28, color: C.alt, ...f }),
        ph('team', 'body', 0.9, 5.75, W - 1.8, 1.1, { align: 'center', valign: 'middle', fontSize: 24, color: C.text, ...f }),
      ],
    });
    // Text slide (as "2. Pyruvate is oxidized to acetyl-CoA ...").
    pres.defineSlideMaster({
      title: 'Text', background: { color: 'FFFFFF' },
      objects: [
        ph('title', 'title', 0.5, 0.25, W - 1.0, 1.3, { align: 'center', valign: 'middle', fontSize: 40, color: C.title, ...f }),
        ph('body', 'body', 0.6, 1.75, W - 1.2, 5.4, { align: 'left', valign: 'top', fontSize: 28, color: C.text, ...f }),
      ],
    });
    // Figure slide (as "Reactions of the citric acid cycle").
    pres.defineSlideMaster({
      title: 'Figure', background: { color: 'FFFFFF' },
      objects: [
        ph('caption', 'body', 0.35, 6.48, W - 0.7, 0.8, { align: 'center', valign: 'middle', fontSize: 28, color: C.title, ...f }),
        ph('notes', 'body', 9.3, 0.35, 3.7, 5.95, { align: 'left', valign: 'middle', fontSize: 24, color: C.key, ...f }),
      ],
    });
    const PIC = { x: 0.35, y: 0.3, h: 6.05, w: 6.05 * SHOT };
    for (const s of deck) {
      if (s.kind === 'cover' || s.kind === 'closing') {
        const sl = pres.addSlide({ masterName: 'Cover' });
        sl.addText(s.title, { placeholder: 'title' });
        if (s.kind === 'cover') {
          sl.addText(s.subtitle, { placeholder: 'subtitle' });
          sl.addText(s.key, { placeholder: 'red' });
          sl.addText(s.alt, { placeholder: 'green' });
          sl.addText(s.team.join('      '), { placeholder: 'team' });
        } else {
          sl.addImage({ path: join(FIG, s.image), x: (W - 3.1) / 2, y: 2.15, w: 3.1, h: 3.1, altText: s.alt });
          sl.addText(s.url, { placeholder: 'team', fontSize: 28 });
        }
        sl.addNotes(s.notes);
      } else if (s.kind === 'figure') {
        const sl = pres.addSlide({ masterName: 'Figure' });
        sl.addImage({ path: join(FIG, s.image), ...PIC, altText: s.alt });
        sl.addText(runs(chem(s.caption, 'title'), this), { placeholder: 'caption' });
        sl.addText(lines(s.points, this, {}, { paraSpaceAfter: 14 }), { placeholder: 'notes' });
        sl.addNotes(s.notes);
      } else if (s.kind === 'team') {
        // Labels red, text black (as "Stage I  All the fuel molecules ...").
        const sl = pres.addSlide({ masterName: 'Text' });
        sl.addText(s.title, { placeholder: 'title' });
        const items = [...s.members, s.ai].map((m) => [t(`${m.label}  `, 'key'), ...m.body]).concat([s.example]);
        sl.addText(lines(items, this, {}, { bullet: { indent: 24 }, paraSpaceAfter: 8 }), { placeholder: 'body', fontSize: 24 });
        sl.addNotes(s.notes);
      }
    }
  },
};

// ---- Look 2: a product launch ----
// A soft light from above, blended from `base` toward `glow` (RGB arrays), as a PNG made here:
// pptxgenjs has no gradient fills.
function glowPng(base, glow, strength) {
  const w = 960, h = 540;
  const raw = Buffer.alloc((w * 3 + 1) * h);
  let seed = 7;
  const noise = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff - 0.5; };
  for (let y = 0; y < h; y++) {
    raw[y * (w * 3 + 1)] = 0;
    for (let x = 0; x < w; x++) {
      const d = Math.hypot((x - w * 0.5) / w, (y + h * 0.35) / w) / 0.95;
      const g = Math.max(0, 1 - d) ** 2.2 * strength;
      const rgb = base.map((b, k) => Math.max(0, Math.min(255, Math.round(b + (glow[k] - b) * g + noise()))));
      raw.set(rgb, y * (w * 3 + 1) + 1 + x * 3);
    }
  }
  const chunk = (type, data) => {
    const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const td = Buffer.concat([Buffer.from(type), data]);
    const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td) >>> 0);
    return Buffer.concat([len, td, crc]);
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  const png = Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr),
    chunk('IDAT', deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
  return 'image/png;base64,' + png.toString('base64');
}

const KEYNOTE = {
  name: 'keynote', file: 'BiochemistryOS-keynote.pptx', font: 'Arial', zhFont: 'Microsoft YaHei', bold: false,
  colors: { title: '1D1D1F', key: '0071E3', alt: '248A3D', text: '424245' },
  muted: '86868B', card: 'F5F5F7', frame: 'D2D2D7',
  theme: { dk1: '1D1D1F', lt1: 'FFFFFF', dk2: '424245', lt2: 'F5F5F7', accent1: '0071E3', accent2: '248A3D', accent3: '86868B', accent4: 'D2D2D7', accent5: 'BF4800', accent6: '8944AB', hlink: '0066CC', folHlink: '8944AB' },
  render(pres, deck) {
    const C = this.colors;
    const WHITE = [255, 255, 255], SKY = [222, 234, 255];
    const strong = glowPng(WHITE, SKY, 1.0), soft = glowPng(WHITE, SKY, 0.45);
    // A soft shadow under light shapes on a light page (a fresh object each time: pptxgenjs
    // changes option objects in place).
    const shadow = () => ({ type: 'outer', blur: 14, offset: 3, angle: 90, color: '000000', opacity: 0.12 });
    const head = { fontFace: this.font, bold: true, color: C.title };
    const TITLE = { x: 0.6, y: 0.42, w: W - 1.2, h: 0.62 };
    pres.defineSlideMaster({
      title: 'Launch cover', background: { data: strong },
      objects: [
        ph('title', 'title', 0.6, 1.5, W - 1.2, 1.45, { align: 'center', valign: 'middle', fontSize: 88, ...head }),
        ph('subtitle', 'body', 1.4, 3.05, W - 2.8, 1.0, { align: 'center', valign: 'top', fontSize: 26, fontFace: this.font, color: C.text }),
        ph('key', 'body', 0.9, 4.3, W - 1.8, 0.5, { align: 'center', valign: 'middle', fontSize: 22, fontFace: this.font, bold: true, color: C.key }),
        ph('alt', 'body', 0.9, 4.85, W - 1.8, 0.45, { align: 'center', valign: 'middle', fontSize: 16, fontFace: this.font, color: this.muted }),
        ph('team', 'body', 0.9, 6.25, W - 1.8, 0.5, { align: 'center', valign: 'middle', fontSize: 16, fontFace: this.font, color: this.muted }),
      ],
    });
    pres.defineSlideMaster({
      title: 'Launch figure', background: { data: soft },
      objects: [
        ph('title', 'title', TITLE.x, TITLE.y, TITLE.w, TITLE.h, { align: 'left', valign: 'middle', fontSize: 28, ...head }),
        ph('points', 'body', 9.0, 1.3, W - 9.0 - 0.6, 5.6, { align: 'left', valign: 'middle', fontSize: 20, fontFace: this.font, color: C.text }),
      ],
    });
    pres.defineSlideMaster({
      title: 'Launch title only', background: { data: soft },
      objects: [ph('title', 'title', TITLE.x, TITLE.y, TITLE.w, TITLE.h, { align: 'left', valign: 'middle', fontSize: 28, ...head })],
    });
    pres.defineSlideMaster({
      title: 'Launch closing', background: { data: strong },
      objects: [
        ph('title', 'title', 0.6, 0.75, W - 1.2, 1.2, { align: 'center', valign: 'middle', fontSize: 60, ...head }),
        ph('url', 'body', 0.9, 5.95, W - 1.8, 0.5, { align: 'center', valign: 'middle', fontSize: 20, fontFace: this.font, color: this.muted }),
      ],
    });
    const PIC = { x: 0.6, y: 1.3, h: 5.6, w: 5.6 * SHOT };
    for (const s of deck) {
      if (s.kind === 'cover') {
        const sl = pres.addSlide({ masterName: 'Launch cover' });
        sl.addText(s.title, { placeholder: 'title' });
        sl.addText(s.subtitle, { placeholder: 'subtitle' });
        sl.addText(s.key, { placeholder: 'key' });
        sl.addText(s.alt, { placeholder: 'alt' });
        sl.addText(s.team.join('   ·   '), { placeholder: 'team' });
        sl.addNotes(s.notes);
      } else if (s.kind === 'figure') {
        const sl = pres.addSlide({ masterName: 'Launch figure' });
        sl.addText(runs(chem(s.caption, 'title'), { ...this, bold: true }), { placeholder: 'title' });
        // A hairline edge and a soft shadow: the screenshots are light, like the page.
        sl.addShape(pres.shapes.RECTANGLE, { x: PIC.x - 0.015, y: PIC.y - 0.015, w: PIC.w + 0.03, h: PIC.h + 0.03, fill: { color: this.frame }, line: { color: this.frame, width: 0 }, shadow: shadow(), objectName: 'Screenshot frame' });
        sl.addImage({ path: join(FIG, s.image), ...PIC, altText: s.alt, objectName: 'Screenshot' });
        // Highlighted words in semibold, as on a keynote slide.
        sl.addText(s.points.flatMap((l, i) => runs(l, this, {}, i === s.points.length - 1, { paraSpaceAfter: 16 })
          .map((r, j) => (l[j].tone === 'key' || l[j].tone === 'alt' ? { ...r, options: { ...r.options, bold: true } } : r))),
        { placeholder: 'points' });
        sl.addNotes(s.notes);
      } else if (s.kind === 'team') {
        const sl = pres.addSlide({ masterName: 'Launch title only' });
        sl.addText(s.title, { placeholder: 'title' });
        const cw = (W - 1.2 - 0.25) / 2, ch = 1.45;
        s.members.forEach((m, i) => {
          const x = 0.6 + (i % 2) * (cw + 0.25), y = 1.4 + Math.floor(i / 2) * (ch + 0.22);
          sl.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: ch, rectRadius: 0.12, fill: { color: this.card }, line: { color: this.card, width: 0 }, objectName: `Card ${m.label}` });
          sl.addText([...runs([t(m.label, 'key')], { ...this, bold: true }, { fontSize: 20 }, false, { paraSpaceAfter: 6 }), ...runs(m.body, this, { fontSize: 16 })],
            { x: x + 0.28, y: y + 0.18, w: cw - 0.56, h: ch - 0.36, valign: 'middle', margin: 0, isTextBox: true, objectName: `Card text ${m.label}` });
        });
        const y = 1.4 + 2 * (ch + 0.22), h = H - 0.5 - y;
        sl.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: W - 1.2, h, rectRadius: 0.12, fill: { color: this.card }, line: { color: this.card, width: 0 }, objectName: 'Card AI' });
        sl.addText([
          ...runs([t(s.ai.label, 'key')], { ...this, bold: true }, { fontSize: 20 }, false, { paraSpaceAfter: 6 }),
          ...runs(s.ai.body, this, { fontSize: 18 }, false, { paraSpaceAfter: 10 }),
          // The example in muted gray, its highlighted word kept.
          ...runs(s.example, this, { fontSize: 16 })
            .map((r, j) => (s.example[j].tone === 'text' ? { ...r, options: { ...r.options, color: this.muted } } : r)),
        ], { x: 0.88, y: y + 0.2, w: W - 1.76, h: h - 0.4, valign: 'middle', margin: 0, isTextBox: true, objectName: 'Card text AI' });
        sl.addNotes(s.notes);
      } else if (s.kind === 'closing') {
        const sl = pres.addSlide({ masterName: 'Launch closing' });
        sl.addText(s.title, { placeholder: 'title' });
        const q = 3.2;
        sl.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: (W - q) / 2, y: 2.25, w: q, h: q, rectRadius: 0.18, fill: { color: 'FFFFFF' }, line: { color: this.frame, width: 0.75 }, shadow: shadow(), objectName: 'QR card' });
        sl.addImage({ path: join(FIG, s.image), x: (W - q) / 2 + 0.2, y: 2.45, w: q - 0.4, h: q - 0.4, altText: s.alt, objectName: 'QR code' });
        sl.addText(s.url, { placeholder: 'url' });
        sl.addNotes(s.notes);
      }
    }
  },
};

// pptxgenjs writes Office's palette into the theme; give PowerPoint the look's colors so they
// come up first in the color picker. Also drops ZIP folder entries, which are not parts and
// which cloud services fail to open.
async function finish(file, colors, name) {
  const zip = await JSZip.loadAsync(readFileSync(file));
  const part = 'ppt/theme/theme1.xml';
  const scheme = `<a:clrScheme name="${name}">` + Object.entries(colors).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join('') + '</a:clrScheme>';
  const xml = await zip.file(part).async('string');
  const out = xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme);
  if (!out.includes(scheme)) throw new Error('no color scheme in the theme to replace');
  zip.file(part, out);
  const clean = new JSZip();
  for (const [n, entry] of Object.entries(zip.files)) {
    if (!entry.dir) clean.file(n, await entry.async('uint8array'), { createFolders: false });
  }
  writeFileSync(file, await clean.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
}

const args = process.argv.slice(2);
const only = args.includes('--look') ? args[args.indexOf('--look') + 1] : null;
const LOOKS = [COURSE, KEYNOTE].filter((l) => !only || l.name === only);
if (!LOOKS.length) throw new Error(`unknown --look ${only}; use course or keynote`);
for (const f of ['s2-network', 's3-reaction', 's4-grow', 's5-trace', 's6-count', 's7-cell', 's8-case', 'qr']) {
  if (!existsSync(join(FIG, f + '.png'))) throw new Error(`slides/fig/${f}.png is missing: run node tools/report_figures.mjs --set slides`);
}
const deck = slides(buildStats(), memberNames());
mkdirSync(OUT_DIR, { recursive: true });
for (const look of LOOKS) {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE';
  pres.title = 'BiochemistryOS';
  pres.subject = 'A metabolic reaction network: comprehensive homework, Biochemistry II';
  pres.theme = { headFontFace: look.font, bodyFontFace: look.font };
  look.render(pres, deck);
  const out = join(OUT_DIR, look.file);
  await pres.writeFile({ fileName: out });
  await finish(out, look.theme, look.name === 'course' ? 'Biochemistry II' : 'BiochemistryOS launch');
  console.log(`wrote ${out.slice(ROOT.length + 1)}`);
}
