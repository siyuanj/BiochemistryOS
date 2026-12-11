#!/usr/bin/env node
// Screenshots for the report's figures: serves web/, opens each view in headless Chrome at
// 1440 x 900 (device scale 2, light theme, English) and writes report/fig/*.png.
// With --set slides it takes the presentation's pictures instead: 1280 x 900, into slides/fig/.
// With --set social it takes the picture for the repository's social preview card: 1200 x 800,
// into docs/media/. --out DIR writes somewhere else (to try a view without overwriting).
//
// Usage:
//   python3 tools/build.py            # web/data.js must be current
//   node tools/report_figures.mjs [--set report|slides|social] [--only fig1,fig3b] [--out DIR] [--chrome PATH]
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
if (!['report', 'slides', 'social'].includes(SET)) { console.error(`unknown --set ${SET}`); process.exit(1); }
const OUT = resolve(opt('out', { slides: join(ROOT, 'slides', 'fig'), social: join(ROOT, 'docs', 'media'), report: join(ROOT, 'report', 'fig') }[SET]));
const VIEW = { slides: { width: 1280, height: 900 }, social: { width: 1200, height: 800 }, report: { width: 1440, height: 900 } }[SET];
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
const FIGURES = ({ slides: SLIDE_FIGURES, social: SOCIAL_FIGURES, report: REPORT_FIGURES }[SET])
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
    if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
    return r.result.result.value;
  };
  await cdp('Page.enable');
  await cdp('Runtime.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { ...VIEW, deviceScaleFactor: 2, mobile: false });
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }, { name: 'prefers-reduced-motion', value: 'reduce' }] });
  mkdirSync(OUT, { recursive: true });
  for (const fig of FIGURES) {
    // A fresh load for each figure: changing only the hash would keep the previous view.
    await cdp('Page.navigate', { url: 'about:blank' });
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
    await evaluate(fig.js);
    await sleep(1200);
    const shot = await cdp('Page.captureScreenshot', { format: 'png' });
    const file = join(OUT, fig.name + '.png');
    writeFileSync(file, Buffer.from(shot.result.data, 'base64'));
    console.log(`wrote ${relative(ROOT, file)}`);
  }
  ws.close();
} finally {
  proc.kill();
  srv.close();
  await sleep(500);
  try { rmSync(dir, { recursive: true, force: true }); } catch { /* Chrome may still hold files */ }
}
