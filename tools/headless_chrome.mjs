// One private Chrome per run. On macOS a separate profile alone still shares
// LaunchServices' URL handler with the user's interactive Google Chrome.
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync } from 'node:fs';
import { constants, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';

export function chromePath(explicit) {
  if (process.platform !== 'darwin') return explicit || 'chromium';
  const arch = process.arch === 'arm64' ? 'arm64' : 'x64';
  const app = 'Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing';
  const here = dirname(fileURLToPath(import.meta.url));
  const path = explicit || [resolve(here, '../.cache/chrome-mac-' + arch, app), join('/Applications', app)].find(existsSync);
  if (!path) throw new Error('Install Chrome for Testing in .cache or supply --chrome PATH (see README.md).');
  const binary = realpathSync(path);
  const plist = resolve(dirname(binary), '../Info.plist');
  const id = execFileSync('/usr/bin/plutil', ['-extract', 'CFBundleIdentifier', 'raw', '-o', '-', plist], { encoding: 'utf8' }).trim();
  if (id.toLowerCase() !== 'com.google.chrome.for.testing') {
    throw new Error('Use Chrome for Testing on macOS. Regular Chrome can intercept external links.');
  }
  return binary;
}

async function connect(dir, page, signal) {
  const file = join(dir, 'DevToolsActivePort');
  while (!existsSync(file)) await sleep(50, undefined, { signal });
  const [port, path] = readFileSync(file, 'utf8').trim().split('\n');
  let url = `ws://127.0.0.1:${port}${path}`;
  if (page) {
    const res = await fetch(`http://127.0.0.1:${port}/json/list`, { signal });
    const target = (await res.json()).find(t => t.type === 'page');
    if (!target) throw new Error('Chrome started without a page');
    url = target.webSocketDebuggerUrl;
  }
  const ws = new WebSocket(url);
  await Promise.race([
    once(ws, 'open', { signal }),
    once(ws, 'error', { signal }).then(() => { throw new Error('Chrome WebSocket failed to open'); }),
  ]);
  return ws;
}

export async function withChrome({ chrome, flags = [], page = false }, work) {
  const binary = chromePath(chrome);
  const dir = mkdtempSync(join(tmpdir(), 'biochem-cft-'));
  const controller = new AbortController();
  const hooks = new Map();
  let child, stopped, ws, closing, interrupt;
  async function cleanup() {
    controller.abort();
    ws?.close();
    if (child?.pid && child.exitCode === null && child.signalCode === null) {
      child.kill('SIGTERM');
      const limit = setTimeout(() => child.kill('SIGKILL'), 3000);
      try { await stopped; } finally { clearTimeout(limit); }
    }
    rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  }
  function close() { return closing ??= cleanup(); }
  try {
    // Keep a pipe open as a lifeline even though the tools use WebSockets.
    // Chrome sees EOF on fd 3 if Node dies without running its finally block.
    child = spawn(binary, [
      '--headless=new', '--remote-debugging-pipe', '--remote-debugging-port=0',
      `--user-data-dir=${dir}`, '--no-first-run', '--no-default-browser-check', ...flags, 'about:blank',
    ], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
    stopped = new Promise(resolve => child.once('exit', (code, signal) => resolve(signal || code)));
    const failed = new Promise((_, reject) => {
      child.once('error', reject);
      stopped.then(status => reject(new Error(`Chrome exited unexpectedly (${status})`)));
    });
    for (const signal of ['SIGHUP', 'SIGINT', 'SIGTERM']) {
      const handler = () => {
        if (interrupt) return;
        interrupt = 128 + constants.signals[signal];
        close().finally(() => process.exit(interrupt));
      };
      hooks.set(signal, handler);
      process.on(signal, handler);
    }
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]);
    ws = await Promise.race([connect(dir, page, signal), failed]);
    const disconnected = new Promise((_, reject) => {
      const fail = () => reject(new Error('Chrome WebSocket disconnected during the task'));
      ws.addEventListener('close', fail, { once: true });
      ws.addEventListener('error', fail, { once: true });
    });
    return await Promise.race([Promise.resolve().then(() => work(ws)), failed, disconnected]);
  } finally {
    try { await close(); }
    finally { for (const [signal, handler] of hooks) process.off(signal, handler); }
  }
}
