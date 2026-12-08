#!/usr/bin/env node
// Rendering benchmark for the web app: serves web/, drives headless Chrome over the DevTools
// protocol, and reports frame times, main-thread work and memory for a fixed set of gestures.
//
// Usage:
//   node tools/perf.mjs [--runs 3] [--throttle 4] [--out perf.json] [--trace pan|zoom|window|select|idle] [--theme light|dark]
//                       [--web DIR] [--chrome PATH]
//
// --throttle N slows the page's CPU N times (DevTools CPU throttling), to see where a slower laptop
// would drop frames. Memory is the footprint of the page's renderer and of the GPU process.
// --trace records that one gesture again with tracing on and lists where the time went, by thread
// and event (CrGpuMain · Scheduler::RunTask is the GPU process's busy time, DrawAndSwap the frames drawn).
//
// Needs Node 22+ (built-in WebSocket) and Google Chrome. Numbers from headless Chrome are for
// comparing two versions on the same machine, not absolute frame rates on a user's device.
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, rmSync, existsSync, writeFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, extname, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(import.meta.url), '..', '..');
const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : dflt; };
// --web DIR: benchmark another copy of web/ (e.g. an older commit exported with git archive).
const WEB = resolve(opt('web', join(ROOT, 'web')));
const RUNS = Number(opt('runs', 3));
const OUT = opt('out', null);
const TRACE = opt('trace', null);
const THEME = opt('theme', 'light');
const THROTTLE = Number(opt('throttle', 1));
// --only pan,zoom: run just the gestures whose names start with these words.
const ONLY = opt('only', '').split(',').filter(Boolean);
const wanted = (name) => !ONLY.length || ONLY.some((w) => name.startsWith(w));
const CHROME = opt('chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const W = 1440;
const H = 900;
const DPR = 2;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- static server for web/ (read-only, stays inside web/)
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

// ---- DevTools protocol over the browser's WebSocket (flattened sessions)
async function launch() {
  const dir = mkdtempSync(join(tmpdir(), 'perf-chrome-'));
  const proc = spawn(CHROME, [
    '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, `--window-size=${W},${H}`,
    `--force-device-scale-factor=${DPR}`, '--no-first-run', '--no-default-browser-check', '--hide-scrollbars',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-extensions', 'about:blank',
  ], { stdio: 'ignore' });
  const portFile = join(dir, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const [port, path] = readFileSync(portFile, 'utf8').trim().split('\n');
  const ws = new WebSocket(`ws://127.0.0.1:${port}${path}`);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const pending = new Map();
  const handlers = new Set();
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id);
      pending.delete(m.id);
      if (m.error) p.rej(new Error(`${p.method}: ${m.error.message}`)); else p.res(m.result);
    } else handlers.forEach((h) => h(m));
  };
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => {
    const i = ++id;
    pending.set(i, { res, rej, method });
    ws.send(JSON.stringify({ id: i, method, params, sessionId }));
  });
  const close = () => { try { ws.close(); } catch (e) { /* closed */ } proc.kill(); setTimeout(() => rmSync(dir, { recursive: true, force: true }), 500); };
  return { send, handlers, close };
}

async function openPage(cdp, url) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  const s = (method, params) => cdp.send(method, params, sessionId);
  const on = (method) => new Promise((r) => {
    const h = (m) => { if (m.sessionId === sessionId && m.method === method) { cdp.handlers.delete(h); r(m.params); } };
    cdp.handlers.add(h);
  });
  await s('Page.enable');
  await s('Runtime.enable');
  await s('Performance.enable', { timeDomain: 'timeTicks' });
  const loaded = on('Page.loadEventFired');
  await s('Page.navigate', { url });
  await loaded;
  const ev = async (expr) => {
    const r = await s('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception ? r.exceptionDetails.exception.description : r.exceptionDetails.text);
    return r.result.value;
  };
  const ready = "!!window.__network && !(document.getElementById('boot') && !document.getElementById('boot').hidden)";
  for (let i = 0; i < 100 && !(await ev(ready)); i++) await sleep(100);
  await sleep(1500);
  return { s, ev, on, sessionId };
}

const metrics = async (p) => Object.fromEntries((await p.s('Performance.getMetrics')).metrics.map((m) => [m.name, m.value]));

// In-page recorder: every animation frame and every long animation frame (script + style + layout + paint).
const REC_START = `(() => {
  const P = window.__perf = { frames: [], loaf: [], on: true };
  const loop = (t) => { if (!P.on) return; P.frames.push(t); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
  try { P.obs = new PerformanceObserver((l) => l.getEntries().forEach((e) => P.loaf.push([e.duration, e.blockingDuration || 0])));
    P.obs.observe({ type: 'long-animation-frame' }); } catch (e) { /* not supported */ }
  return true; })()`;
const REC_STOP = `(() => { const P = window.__perf; P.on = false; if (P.obs) P.obs.disconnect();
  const d = []; for (let i = 1; i < P.frames.length; i++) d.push(P.frames[i] - P.frames[i - 1]);
  return { d, loaf: P.loaf }; })()`;

const q = (arr, f) => { if (!arr.length) return 0; const a = [...arr].sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(f * a.length))]; };
const r1 = (x) => Math.round(x * 10) / 10;

async function measure(p, name, gesture) {
  if (!wanted(name)) return { name };
  const m0 = await metrics(p);
  await p.ev(REC_START);
  await sleep(50);
  const t0 = Date.now();
  await gesture();
  await sleep(250);
  const wall = Date.now() - t0;
  const rec = await p.ev(REC_STOP);
  const m1 = await metrics(p);
  const dm = (k) => r1(((m1[k] || 0) - (m0[k] || 0)) * 1000);
  return {
    name, wall,
    frames: rec.d.length,
    p50: r1(q(rec.d, 0.5)), p95: r1(q(rec.d, 0.95)), max: r1(Math.max(0, ...rec.d)),
    janky: rec.d.filter((x) => x > 25).length,
    loafBlock: r1(rec.loaf.reduce((s, x) => s + x[1], 0)),
    script: dm('ScriptDuration'), style: dm('RecalcStyleDuration'), layout: dm('LayoutDuration'), task: dm('TaskDuration'),
  };
}

// ---- gestures (60 Hz input, as from a mouse or trackpad)
const mouse = (p, type, x, y, extra = {}) => p.s('Input.dispatchMouseEvent', { type, x, y, ...extra });
async function drag(p, from, path) {
  await mouse(p, 'mouseMoved', from[0], from[1]);
  await mouse(p, 'mousePressed', from[0], from[1], { button: 'left', buttons: 1, clickCount: 1 });
  let last = from;
  for (const pt of path) { await mouse(p, 'mouseMoved', pt[0], pt[1], { button: 'left', buttons: 1 }); last = pt; await sleep(16); }
  await mouse(p, 'mouseReleased', last[0], last[1], { button: 'left', buttons: 0, clickCount: 1 });
}
const circle = (c, r, n, turns = 1) => Array.from({ length: n }, (_, i) => {
  const a = (i / n) * Math.PI * 2 * turns;
  return [Math.round(c[0] + r * Math.sin(a)), Math.round(c[1] - r + r * Math.cos(a))];
});

// A point on the bare map (not under a window, the Dock or a control) near the given one.
const MAP_POINT = (x, y) => `(() => { for (let r = 0; r < 400; r += 20) for (let a = 0; a < 6.3; a += 0.5) {
  const px = Math.round(${x} + r * Math.cos(a)); const py = Math.round(${y} + r * Math.sin(a));
  const el = document.elementFromPoint(px, py); if (el && el.closest('#canvas') && !el.closest('[data-met],[data-rxn]')) return [px, py]; }
  return [${x}, ${y}]; })()`;
// Screen centres of visible primary metabolites that are not covered by anything.
const NODE_POINTS = `(() => window.__network.model.nodes.filter((n) => n.primary && !n.el.classList.contains('hidden')).map((n) => {
  const b = n.el.querySelector('circle:not(.halo)').getBoundingClientRect(); return [Math.round(b.x + b.width / 2), Math.round(b.y + b.height / 2), n.uid]; })
  .filter(([x, y]) => { const el = document.elementFromPoint(x, y); return el && el.closest('[data-met]'); }))()`;

// Memory of the renderer and GPU processes: the footprint Activity Monitor shows (top, macOS),
// or the resident size (ps) elsewhere.
const toMB = (txt) => { const m = /([\d.]+)([KMG])/.exec(txt) || []; return m[1] ? Number(m[1]) * { K: 1 / 1024, M: 1, G: 1024 }[m[2]] : 0; };
function memOf(pid) {
  try {
    if (process.platform === 'darwin') {
      const line = execFileSync('top', ['-l', '1', '-stats', 'pid,mem', '-pid', String(pid)], { encoding: 'utf8' }).trim().split('\n').pop();
      return toMB(line.trim().split(/\s+/)[1]);
    }
    return Number(execFileSync('ps', ['-o', 'rss=', '-p', String(pid)], { encoding: 'utf8' }).trim()) / 1024 || 0;
  } catch (e) { return 0; }
}
async function procMem(cdp) {
  const { processInfo } = await cdp.send('SystemInfo.getProcessInfo');
  const byType = {};
  processInfo.forEach((pr) => { byType[pr.type] = (byType[pr.type] || 0) + memOf(pr.id); });
  return { rendererMB: r1(byType.renderer || 0), gpuMB: r1(byType.GPU || byType.gpu || 0) };
}

const LEAF = new Set(['FunctionCall', 'EventDispatch', 'TimerFire', 'FireAnimationFrame', 'UpdateLayoutTree', 'Layout', 'PrePaint',
  'Paint', 'Layerize', 'Commit', 'HitTest', 'RasterTask', 'ImageDecodeTask', 'ProxyMain::BeginMainFrame', 'Display::DrawAndSwap',
  'RendererRasterWorker', 'SkiaOutputSurfaceImplOnGpu::SwapBuffers', 'LayerTreeHostImpl::PrepareToDraw', 'Scheduler::RunTask',
  'SkiaOutputSurfaceImplOnGpu::FinishPaintRenderPass', 'SkiaRenderer::DrawRenderPass']);
async function traceOf(p, gesture) {
  const chunks = [];
  const h = (m) => { if (m.sessionId === p.sessionId && m.method === 'Tracing.dataCollected') chunks.push(...m.params.value); };
  p.cdpHandlers.add(h);
  const done = p.on('Tracing.tracingComplete');
  await p.s('Tracing.start', { categories: 'devtools.timeline,disabled-by-default-devtools.timeline,cc,viz,gpu', transferMode: 'ReportEvents' });
  await gesture();
  await p.s('Tracing.end');
  await done;
  p.cdpHandlers.delete(h);
  const threads = new Map();
  chunks.forEach((e) => { if (e.ph === 'M' && e.name === 'thread_name') threads.set(e.pid + ':' + e.tid, e.args.name); });
  const sum = new Map();
  const count = new Map();
  chunks.forEach((e) => {
    if (e.ph !== 'X' || !e.dur) return;
    const th = threads.get(e.pid + ':' + e.tid) || '?';
    if (!/CrRendererMain|Compositor|Raster|VizCompositor|CrGpuMain/.test(th) || !LEAF.has(e.name)) return;
    const k = th.replace(/\d+$/, '') + ' · ' + e.name;
    sum.set(k, (sum.get(k) || 0) + e.dur / 1000);
    count.set(k, (count.get(k) || 0) + 1);
  });
  return [...sum.entries()].sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, v]) => [k, r1(v), count.get(k)]);
}

async function run(srvPort, cdp) {
  const mem = () => procMem(cdp);
  const url = `http://127.0.0.1:${srvPort}/index.html#mode=atlas&lang=zh`;
  const p = await openPage(cdp, url);
  p.cdpHandlers = cdp.handlers;
  p.cdp = cdp;
  if (THEME === 'dark') await p.ev(`window.__network.setPref('theme', 'dark'), true`);
  await sleep(500);
  const load = await metrics(p);
  const out = {
    load: {
      heapMB: r1(load.JSHeapUsedSize / 1048576), nodes: load.Nodes, layoutObjects: load.LayoutObjects,
      scriptMs: r1(load.ScriptDuration * 1000), taskMs: r1(load.TaskDuration * 1000), ...(await mem()),
    },
    gestures: [],
  };
  const g = out.gestures;
  const pan = await p.ev(MAP_POINT(420, 520));
  const pts = await p.ev(NODE_POINTS);
  out.load.points = pts.length;
  if (THROTTLE > 1) await p.s('Emulation.setCPUThrottlingRate', { rate: THROTTLE });

  g.push(await measure(p, 'idle 2s', () => sleep(2000)));
  g.push(await measure(p, 'pan', () => drag(p, pan, circle(pan, 140, 120))));
  g.push(await measure(p, 'wheel zoom', async () => {
    await mouse(p, 'mouseMoved', pan[0], pan[1]);
    for (let i = 0; i < 80; i++) { await mouse(p, 'mouseWheel', pan[0], pan[1], { deltaX: 0, deltaY: i < 40 ? -40 : 40 }); await sleep(16); }
  }));
  g.push(await measure(p, 'hover', async () => {
    for (let i = 0; i < Math.min(60, pts.length); i++) { await mouse(p, 'mouseMoved', pts[i][0], pts[i][1]); await sleep(40); }
    await mouse(p, 'mouseMoved', pan[0], pan[1]);
  }));
  // Selecting runs update(): classes on every element, labels, windows. Timed in the page, with style and layout.
  const sel = !wanted('select') ? [0] : await p.ev(`(() => { const N = window.__network; const ids = ${JSON.stringify(pts.slice(0, 12).map((x) => x[2]))};
    const t = []; ids.forEach((id) => { const t0 = performance.now(); N.select({ type: 'met', id }); document.body.offsetHeight; t.push(performance.now() - t0); });
    N.select(null); return t; })()`);
  g.push({ name: 'select ×12 (ms each)', p50: r1(q(sel, 0.5)), max: r1(Math.max(...sel)) });
  await sleep(600);
  const bar = await p.ev(`(() => { const b = [...document.querySelectorAll('.win:not([hidden]) .win-bar')].map((e) => e.getBoundingClientRect())[0];
    return b ? [Math.round(b.x + b.width / 2), Math.round(b.y + b.height / 2)] : null; })()`);
  if (bar) g.push(await measure(p, 'window drag', () => drag(p, bar, circle(bar, 120, 90).map(([x, y]) => [x - 200, y + 60]))));
  await p.ev(`window.__network.openApp('library'), window.__network.openApp('settings'), true`);
  await sleep(600);
  const pan2 = await p.ev(MAP_POINT(420, 520));
  g.push(await measure(p, 'pan under windows', () => drag(p, pan2, circle(pan2, 140, 120))));

  // Tracing mode with a step shown: the current step's reactions are animated (marching dashes).
  if (wanted('trace idle')) {
    await p.ev(`(() => { const N = window.__network; const pr = window.NETWORK_DATA.tracing.presets[0]; N.startPreset(pr.id); return true; })()`);
    await sleep(2500);
    await p.ev(`(() => { const N = window.__network; N.setTraceStep(Math.max(1, Math.min(2, N.state.trace.result.steps))); return document.querySelectorAll('.rxn.t-now').length; })()`);
    await sleep(800);
  }
  g.push(await measure(p, 'trace idle 2s', () => sleep(2000)));

  if (TRACE === 'pan') out.trace = await traceOf(p, () => drag(p, pan, circle(pan, 140, 60)));
  if (TRACE === 'select') {
    out.trace = await traceOf(p, () => p.ev(`(() => { const N = window.__network; const ids = ${JSON.stringify(pts.slice(0, 12).map((x) => x[2]))};
      ids.forEach((id) => { N.select({ type: 'met', id }); document.body.offsetHeight; }); N.select(null); return true; })()`));
  }
  if (TRACE === 'window' && bar) out.trace = await traceOf(p, () => drag(p, bar, circle(bar, 120, 90).map(([x, y]) => [x - 200, y + 60])));
  // After 'trace idle 2s' the page is still in tracing mode with a step shown.
  if (TRACE === 'idle') out.trace = await traceOf(p, () => sleep(2000));
  if (TRACE === 'zoom') out.trace = await traceOf(p, async () => { for (let i = 0; i < 40; i++) { await mouse(p, 'mouseWheel', pan[0], pan[1], { deltaX: 0, deltaY: i < 20 ? -40 : 40 }); await sleep(16); } });

  await p.s('HeapProfiler.collectGarbage');
  const after = await metrics(p);
  if (THROTTLE > 1) await p.s('Emulation.setCPUThrottlingRate', { rate: 1 });
  out.end = { heapMB: r1(after.JSHeapUsedSize / 1048576), nodes: after.Nodes, ...(await mem()) };
  return out;
}

const median = (xs) => { const a = xs.filter((x) => typeof x === 'number').sort((x, y) => x - y); return a.length ? a[Math.floor(a.length / 2)] : null; };
function combine(results) {
  const pick = (get) => median(results.map(get));
  const keys = (o) => Object.keys(o).filter((k) => typeof o[k] === 'number');
  const r = results[0];
  return {
    load: Object.fromEntries(keys(r.load).map((k) => [k, pick((x) => x.load[k])])),
    end: Object.fromEntries(keys(r.end).map((k) => [k, pick((x) => x.end[k])])),
    gestures: r.gestures.map((g, i) => ({ name: g.name, ...Object.fromEntries(keys(g).map((k) => [k, pick((x) => x.gestures[i] && x.gestures[i][k])])) })),
    trace: r.trace,
  };
}

const srv = await serve();
const results = [];
try {
  for (let i = 0; i < RUNS; i++) {
    const cdp = await launch();
    try {
      if (i === 0) {
        const info = await cdp.send('SystemInfo.getInfo');
        const fs = info.gpu.featureStatus || {};
        console.error(`gpu_compositing=${fs.gpu_compositing} rasterization=${fs.rasterization}`);
      }
      results.push(await run(srv.address().port, cdp));
      console.error(`run ${i + 1}/${RUNS} done`);
    } finally { cdp.close(); }
  }
} finally { srv.close(); }
const summary = combine(results);
const text = JSON.stringify(summary, null, 1);
if (OUT) writeFileSync(OUT, text);
console.log(text);
