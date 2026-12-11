#!/usr/bin/env node
// Screenshots for the report's figures: serves web/, opens each view in headless Chrome at
// 1440 x 900 (device scale 2, light theme, English) and writes report/fig/*.png.
// With --set slides it takes the presentation's pictures instead: 1280 x 900, into slides/fig/.
// With --set social it takes the picture for the repository's social preview card: 1200 x 800,
// into docs/media/. With --set paper it takes the panels of the PDF report's figures (several
// panels per figure, each cropped to the map or to one window), into report/paper/fig/.
// --out DIR writes somewhere else (to try a view without overwriting).
//
// Usage:
//   python3 tools/build.py            # web/data.js must be current
//   node tools/report_figures.mjs [--set report|slides|social|paper] [--only fig1,fig3b] [--out DIR] [--chrome PATH]
//
// Retake the figures after the network changes (new modules change Figure 1 and the cells).
// Needs Node 22+ (built-in WebSocket) and Google Chrome.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, existsSync, writeFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, extname, normalize, sep, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(import.meta.url), '..', '..');
const WEB = join(ROOT, 'web');
const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : dflt; };
const SET = opt('set', 'report');
if (!['report', 'slides', 'social', 'paper'].includes(SET)) { console.error(`unknown --set ${SET}`); process.exit(1); }
const OUT = resolve(opt('out', { slides: join(ROOT, 'slides', 'fig'), social: join(ROOT, 'docs', 'media'), report: join(ROOT, 'report', 'fig'), paper: join(ROOT, 'report', 'paper', 'fig') }[SET]));
const VIEW = { slides: { width: 1280, height: 900 }, social: { width: 1200, height: 800 }, report: { width: 1440, height: 900 }, paper: { width: 1440, height: 900 } }[SET];
const ONLY = opt('only', '').split(',').filter(Boolean);
const CHROME = opt('chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Removes the welcome notification, which would cover part of the picture.
const NO_TOAST = "document.querySelectorAll('.toast').forEach((t) => t.remove());";
// Each figure: the page's URL hash, and a script run once the page is ready.
const REPORT_FIGURES = [
  { name: 'fig1-atlas', hash: 'mode=atlas&lang=en', js: NO_TOAST },
  {
    // PFK-1's Details window, maximized and scrolled to the structural-formula equation and the
    // regulation.
    name: 'fig2-details', hash: 'mode=atlas&lang=en&sel=r.PFK',
    js: `(async () => {
      document.querySelector('#win-inspect .wc.max').click();
      await new Promise((r) => setTimeout(r, 900));
      const p = document.querySelector('#win-inspect .panel');
      const h = [...p.querySelectorAll('h3')].find((x) => x.textContent.startsWith('Equation in structures'));
      p.scrollTop += h.getBoundingClientRect().top - p.getBoundingClientRect().top - 14;
      ${NO_TOAST}
    })()`,
  },
  { name: 'fig3a-cell', hash: 'mode=cell&cell=hepatocyte&lang=en', js: NO_TOAST },
  {
    // The same cell zoomed to the mitochondrial matrix (the second compartment button).
    name: 'fig3b-mito', hash: 'mode=cell&cell=hepatocyte&lang=en',
    js: `document.querySelector('[data-cell-region="1"]').click(); ${NO_TOAST}`,
  },
];
// The presentation's figure slides, one per feature (slides/build_deck.mjs places them).
const SLIDE_FIGURES = [
  { name: 's2-network', hash: 'mode=atlas&lang=en', js: NO_TOAST },
  // PFK-1's Details window, maximized and scrolled to the structural-formula equation (as Figure 2).
  { name: 's3-reaction', hash: 'mode=atlas&lang=en&sel=r.PFK', js: REPORT_FIGURES.find((f) => f.name === 'fig2-details').js },
  { name: 's4-grow', hash: 'mode=build&stage=8&lang=en', js: NO_TOAST },
  { name: 's5-trace', hash: 'mode=trace&preset=glc1&tstep=99&lang=en', js: NO_TOAST },
  { name: 's6-count', hash: 'mode=atlas&tab=ledgers&ledger=glucose_oxidation&lang=en', js: NO_TOAST },
  { name: 's7-cell', hash: 'mode=cell&cell=hepatocyte&lang=en', js: NO_TOAST },
  { name: 's8-case', hash: 'mode=case&case=diabetes&lang=en', js: NO_TOAST },
];
// The picture in the repository's social preview card (docs/media/social-preview.html): growth
// step 3, where glycolysis, the pentose phosphate pathway and the citric acid cycle are large
// enough to read at card size (the whole atlas is too dense there).
const SOCIAL_FIGURES = [
  { name: 'social-shot', hash: 'mode=build&stage=3&lang=en', js: NO_TOAST },
];
// The PDF report's figures (report/paper/report.tex) are built from several panels each. A panel
// shows either the map alone (menu bar, Dock, windows and legend hidden, white background, cropped
// to what is drawn) or one window alone. These helpers run in the page before a panel's own script.
const PAPER_HELPERS = `var PRINT = '.dim{opacity:.42!important}.rxn.unfocus,.rlabel.unfocus,.rreg.unfocus,.node.unfocus,.xlink.unfocus{opacity:.42!important}'
  + '.rxn.dim.hl,.rlabel.dim.hl,.node.dim.hl,.rxn.unfocus.hl,.rlabel.unfocus.hl,.node.unfocus.hl{opacity:.9!important}'
  + '.rxn.old,.rlabel.old,.rreg.old{opacity:.8!important}.node.old{opacity:.85!important}'
  + '.cstep.dim,.cbadge.dim,.cq-met.dim{opacity:.8!important}.cstep.unfocus,.cbadge.unfocus{opacity:.6!important}'
  + '.ptitle{opacity:.95!important}.rxn path.seg.cof,.rxn polygon.arrow.cof{opacity:.85!important}';
window.__fig = {
  N: window.__network,
  wait: (ms) => new Promise((r) => setTimeout(r, ms)),
  css(text) { const s = document.createElement('style'); s.textContent = text; document.head.appendChild(s); },
  // Hides everything that floats over the map; names in keep stay ('legend', 'stepper', 'windows').
  bare(keep = []) {
    const all = { menubar: '#menubar', dock: '#dock', legend: '#legend', stepper: '#stepper', ctl: '#map-ctl', toasts: '#toasts', windows: '#windows' };
    this.css(':root{--bg:#fbfbfc!important;--wall:none!important}' + PRINT
      + Object.keys(all).filter((k) => !keep.includes(k)).map((k) => all[k] + '{visibility:hidden!important}').join(''));
  },
  // Minimizes the open windows (a scene keeps its state, unlike closing), so the map may use the full width.
  async minimize() { document.querySelectorAll('#windows .win:not([hidden]) .wc.min').forEach((b) => b.click()); await this.wait(500); },
  // The box (map coordinates) around every reaction ('all'), around what is visible (nothing), or
  // around some reactions: ids ('PFK', or 'PFK@central' for the copy in one module) or reaction objects.
  box(what) {
    const all = [...this.N.model.rxById.values()].flat();
    if (what === 'all') return this.N.boxOf(all);
    if (!what) return this.N.visibleBox();
    const rxs = what.flatMap((w) => {
      if (typeof w !== 'string') return [w];
      const [id, mod] = w.split('@');
      return all.filter((rx) => rx.id === id && (!mod || rx.module === mod));
    });
    return this.N.boxOf(rxs);
  },
  // Map only: fits the box into the viewport and remembers it for clip().
  async map(rids, keep) {
    await this.minimize();
    this.zoomed = this.box(rids);
    this.N.fitTo(this.zoomed, false);
    await this.wait(700);
    this.bare(keep);
  },
  // The remembered box on screen, with a margin (CSS pixels), kept inside the viewport.
  clip(pad = 40) {
    const v = this.N.view; const b = this.zoomed;
    const x = Math.max(0, b.x1 * v.k + v.x - pad), y = Math.max(0, b.y1 * v.k + v.y - pad);
    return { x, y, width: Math.min(innerWidth, b.x2 * v.k + v.x + pad) - x, height: Math.min(innerHeight, b.y2 * v.k + v.y + pad) - y };
  },
  // The rectangle of everything drawn, as the browser measures it (labels included).
  drawn(pad = 14) {
    const r = document.querySelector('#viewport').getBoundingClientRect();
    const x = Math.max(0, r.left - pad), y = Math.max(0, r.top - pad);
    return { x, y, width: Math.min(innerWidth, r.right + pad) - x, height: Math.min(innerHeight, r.bottom + pad) - y };
  },
  // An element's rectangle; maxH cuts a long window off below that height.
  rect(sel, pad = 0, maxH = 1e9) {
    const r = document.querySelector(sel).getBoundingClientRect();
    return { x: r.left - pad, y: r.top - pad, width: r.width + 2 * pad, height: Math.min(r.height, maxH) + 2 * pad };
  },
  // The part of one element's rectangle that lies inside another's, with a margin kept inside it.
  inside(sel, frame, pad = 0) {
    const a = document.querySelector(sel).getBoundingClientRect(), f = document.querySelector(frame).getBoundingClientRect();
    const x1 = Math.max(a.left - pad, f.left), y1 = Math.max(a.top - pad, f.top);
    return { x: x1, y: y1, width: Math.min(a.right + pad, f.right) - x1, height: Math.min(a.bottom + pad, f.bottom) - y1 };
  },
  // For a map printed very small: no text, no cofactors, no links between modules; the main lines of
  // each reaction at a fixed width on screen whatever the zoom, and the metabolites as dark dots of
  // radius r (in map units), so the picture reads as a graph.
  // links: the dotted lines between two copies of one metabolite, 'none' or an opacity.
  poster(px, r, links = 'none') {
    this.css('.xlink{' + (links === 'none' ? 'display:none' : 'opacity:' + links) + '!important}');
    this.css('#viewport text,.rxn .seg.cof,.rxn .hit,.node.secondary,.node .halo,.link{display:none!important}'
      + '.rxn .seg{vector-effect:non-scaling-stroke;stroke-width:' + px + 'px!important}'
      + '.node circle{fill:#3f4a59!important;stroke:none!important;r:' + r + 'px!important}');
  },
  // Nothing behind the drawing, so that the report can set it on a card of its own (with clear: true
  // the screenshot keeps the transparency).
  clear() { this.css(':root{--bg:transparent!important;--wall:none!important}html,body,#stage{background:transparent!important}'); },
  // The box of each titled pathway group (a pathway inside one module), as fractions of the clip. The
  // report typesets the names itself, at a size that can be read: at this zoom the page hides most.
  titles(clip) {
    const v = this.N.view;
    const at = (x, y) => [(x * v.k + v.x - clip.x) / clip.width, (y * v.k + v.y - clip.y) / clip.height];
    return this.N.model.titles.map((t) => {
      const b = this.N.boxOf(t.rxs);
      const [x1, y1] = at(b.x1, b.y1), [x2, y2] = at(b.x2, b.y2);
      return { id: t.id, module: t.rxs[0].module, n: t.rxs.length, x1, y1, x2, y2 };
    });
  },
  // A cell as a drawing only: its outline, organelles and the outlines of its membrane proteins.
  // The reactions written into it, the names and the page's card are left out; the report puts its
  // own labels on it, from the same data.
  async cellArt() {
    await this.minimize();
    this.bare(); this.clear();
    this.css('.cregion,.cabsent,.cart-label,.cb-name,.cbadge:not(.cprot){display:none!important}'
      + '.cell-card{fill:none!important;stroke:none!important}');
    document.querySelector('#view-menu [data-sys="fit"]').click();
    await this.wait(900);
  },
  // One window alone: everything else hidden, the window without its shadow, on white. With a
  // width and height the window takes that size, so its text reflows to the panel's shape.
  async window(id, w, h) {
    this.css(':root{--bg:#fff!important;--wall:none!important}#menubar,#dock,#legend,#stepper,#map-ctl,#toasts,#stage{visibility:hidden!important}'
      + '#windows .win:not(#win-' + id + '){visibility:hidden!important}#win-' + id + '{box-shadow:0 0 0 1px rgba(0,0,0,.14)!important;background:#fff!important}'
      + (w ? '#win-' + id + '{left:12px!important;top:12px!important;width:' + w + 'px!important;height:' + h + 'px!important;max-width:none!important;max-height:none!important}' : ''));
    await this.wait(500);
  },
  // Scrolls a window's panel so that the heading starting with the text is at its top.
  scrollTo(id, text) {
    const p = document.querySelector('#win-' + id + ' .panel');
    const h = [...p.querySelectorAll('h3,h4')].find((x) => x.textContent.trim().startsWith(text));
    if (h) p.scrollTop += h.getBoundingClientRect().top - p.getBoundingClientRect().top - 12;
    return !!h;
  },
}; true`;
const TALL = { width: 1440, height: 1500 };
const THUMB = { width: 760, height: 600 };
const SMALL = { width: 418, height: 330 };
const WIDE = { width: 1500, height: 820 };
// Where the two hormones act side by side: the fructose 2,6-bisphosphate switch and glycogen.
const SIGNAL_ZOOM = `['PFK26','FBP26','FBP','GLYS','GLYP']`;
// The route the path finder found, step by step: reaction, and the metabolite before and after it.
const PATH_STEPS = `__fig.N.state.path.res.steps.map((st) => ({ rx: st.rx.id, from: st.fromBigg, to: st.toBigg, rev: !!st.rev }))`;
const stagePanel = (n) => ({
  // Growth step n with the framing of the whole network, so the snapshots line up. Names are left
  // out: at the size of a snapshot they could not be read.
  name: `f3-stage${String(n).padStart(2, '0')}`, hash: `mode=build&stage=${n}&lang=en`, clear: true,
  js: `(async () => { await __fig.map('all'); __fig.clear(); __fig.poster(7, 64); })()`, clip: '__fig.clip(46)',
});
// whole: the full frame of the cell view, so that the cell's coordinates in the data can be used to
  // place labels on the picture; otherwise the picture is cut to what is drawn.
const cellPanel = (name, cell, whole) => ({ name, hash: `mode=cell&cell=${cell}&lang=en`, clear: true, js: `__fig.cellArt()`,
  clip: whole ? `__fig.rect('.cell-card', 0)` : `__fig.inside('.cell-art', '.cell-card', 4)` });
// The pictures of the report are drawings cut out of the page, on a transparent background: the
// report sets them on its own cards and typesets every name, number and note next to them from the
// project data (tools/report_pdf.py). No panel is a screenshot of the page as a whole.
const PAPER_FIGURES = [
  // Figure 1b: the map behind the drawn desktop (growth step 3, the central pathways).
  { name: 'f1-grow', hash: 'mode=build&stage=3&lang=en', view: SMALL, clear: true,
    js: `(async () => { await __fig.map(['HEX1','PFK','PYK','PDHm','CSm','AKGDm','MDHm','G6PDH2r'].map((r) => r + '@central')); __fig.clear(); __fig.poster(3.5, 13); })()` },
  // Figure 2a: the whole network as lines and dots; the places of the pathway titles go to a file.
  { name: 'f2a-atlas', hash: 'mode=atlas&lang=en', clear: true,
    js: `(async () => { await __fig.map('all'); __fig.saved = __fig.titles(__fig.clip(40)); __fig.clear(); __fig.poster(2.6, 26, 0.5); })()`,
    clip: '__fig.clip(40)', dump: '__fig.saved' },
  {
    // Figure 2c: only the equation drawn in structures, cut out of PFK-1's Details window.
    name: 'f2c-structures', hash: 'mode=atlas&lang=en&sel=r.PFK', view: TALL,
    js: `(async () => { await __fig.wait(600); await __fig.window('inspect', 660, 700); __fig.css('#win-inspect .seq{border:0!important;box-shadow:none!important;background:#fff!important}'); document.querySelector('#win-inspect .seq').scrollIntoView({ block: 'center' }); await __fig.wait(500); })()`,
    clip: `__fig.rect('#win-inspect .seq', 0)`,
  },
  // Figure 3a: growth steps.
  ...[1, 3, 5, 6, 8, 11].map(stagePanel),
  // Figure 5b, c: two routes of the path finder. Only the result is saved; the report draws the route.
  { name: 'f5b-ala-glc', hash: 'mode=atlas&path=ala__L>glc__D&animalOnly=1&lang=en', view: WIDE, js: 'true', dump: PATH_STEPS, dataOnly: true },
  { name: 'f5c-glc-palm', hash: 'mode=atlas&path=glc__D>hdca&animalOnly=1&lang=en', view: WIDE, js: 'true', dump: PATH_STEPS, dataOnly: true },
  // Figure 7: cells, as drawings.
  cellPanel('f7-hepatocyte', 'hepatocyte', true), cellPanel('f7-myocyte', 'myocyte'),
  cellPanel('f7-erythrocyte', 'erythrocyte'), cellPanel('f7-plant', 'plant'),
];
const FIGURES = ({ slides: SLIDE_FIGURES, social: SOCIAL_FIGURES, report: REPORT_FIGURES, paper: PAPER_FIGURES }[SET])
  .filter((f) => !ONLY.length || ONLY.some((w) => f.name.startsWith(w)));

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png' };
function serve() {
  const srv = createServer((req, res) => {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '');
    const file = join(WEB, path || 'index.html');
    if (!file.startsWith(WEB + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(readFileSync(file));
  });
  return new Promise((r) => srv.listen(0, '127.0.0.1', () => r(srv)));
}

if (!existsSync(join(WEB, 'data.js'))) {
  console.error('web/data.js is missing: run python3 tools/build.py first');
  process.exit(1);
}
const srv = await serve();
const base = `http://127.0.0.1:${srv.address().port}/index.html`;
const dir = mkdtempSync(join(tmpdir(), 'figs-chrome-'));
const proc = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`,
  '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
try {
  const portFile = join(dir, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const [port, wsPath] = readFileSync(portFile, 'utf8').trim().split('\n');
  const ws = new WebSocket(`ws://127.0.0.1:${port}${wsPath}`);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const pending = new Map();
  ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
  const send = (method, params = {}, sessionId) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });
  const { result: { targetId } } = await send('Target.createTarget', { url: 'about:blank' });
  const { result: { sessionId } } = await send('Target.attachToTarget', { targetId, flatten: true });
  const cdp = (m, p) => send(m, p, sessionId);
  const evaluate = async (expr) => {
    const r = await cdp('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.error) throw new Error(JSON.stringify(r.error));
    if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
    return r.result.result.value;
  };
  await cdp('Page.enable');
  await cdp('Runtime.enable');
  const setView = (view) => cdp('Emulation.setDeviceMetricsOverride', { ...view, deviceScaleFactor: 2, mobile: false });
  await setView(VIEW);
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }, { name: 'prefers-reduced-motion', value: 'reduce' }] });
  mkdirSync(OUT, { recursive: true });
  for (const fig of FIGURES) {
    // A fresh load for each figure: changing only the hash would keep the previous view.
    await cdp('Page.navigate', { url: 'about:blank' });
    await setView(fig.view || VIEW);
    await sleep(200);
    await cdp('Page.navigate', { url: `${base}#${fig.hash}` });
    await sleep(500);
    let ready = false;
    for (let i = 0; i < 150 && !ready; i++) {
      ready = await evaluate("!!window.__network && document.getElementById('boot').hidden");
      if (!ready) await sleep(100);
    }
    if (!ready) throw new Error(`${fig.name}: the page did not finish loading`);
    await sleep(1500);
    if (SET === 'paper') await evaluate(PAPER_HELPERS);
    await evaluate(fig.js);
    await sleep(1200);
    // A panel may be cropped: fig.clip is an expression giving { x, y, width, height } in CSS pixels.
    const clip = fig.clip ? { ...(await evaluate(fig.clip)), scale: 1 } : undefined;
    if (!fig.dataOnly) {
      // clear: the page's background is left out, so the PNG is transparent where nothing is drawn.
      if (fig.clear) await cdp('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
      const shot = await cdp('Page.captureScreenshot', { format: 'png', ...(clip ? { clip } : {}) });
      if (fig.clear) await cdp('Emulation.setDefaultBackgroundColorOverride', {});
      const file = join(OUT, fig.name + '.png');
      writeFileSync(file, Buffer.from(shot.result.data, 'base64'));
      console.log(`wrote ${relative(ROOT, file)}`);
    }
    // A panel may also save what the page computed for it (fig.dump, an expression), next to the
    // picture, so the report can typeset the same result instead of only showing it.
    if (fig.dump) {
      const data = join(OUT, fig.name + '.json');
      writeFileSync(data, JSON.stringify(await evaluate(fig.dump), null, 1) + '\n');
      console.log(`wrote ${relative(ROOT, data)}`);
    }
  }
  ws.close();
} finally {
  proc.kill();
  srv.close();
  await sleep(500);
  try { rmSync(dir, { recursive: true, force: true }); } catch { /* Chrome may still hold files */ }
}
