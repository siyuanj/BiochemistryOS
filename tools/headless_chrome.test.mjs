// Run with node --test tools/headless_chrome.test.mjs on a Mac with Chrome for Testing.
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { setTimeout as sleep } from 'node:timers/promises';
import { chromePath } from './headless_chrome.mjs';

const mac = { skip: process.platform !== 'darwin', timeout: 30000 };
test('a regular Chrome override is refused before spawning', mac, () => {
  assert.throws(() => chromePath('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
    /Regular Chrome|ENOENT/);
});

// Exercise the real launcher in an expendable Node process. Only signal our own child.
for (const mode of ['throw', 'disconnect', 'SIGTERM', 'SIGKILL']) {
  test(`test browser exits on ${mode}`, mac, async t => {
    const dir = mkdtempSync(join(tmpdir(), 'biochem-exit-test-'));
    const script = `
      import { withChrome } from ${JSON.stringify(new URL('./headless_chrome.mjs', import.meta.url).href)};
      await withChrome({ page: true }, async ws => {
        process.send('ready');
        await new Promise(resolve => process.once('message', resolve));
        if (process.argv[1] === 'throw') throw new Error('intentional exception');
        ws.close();
        await new Promise(() => {});
      });
    `;
    const worker = spawn(process.execPath, ['--input-type=module', '-e', script, mode], {
      env: { ...process.env, TMPDIR: dir }, stdio: ['ignore', 'ignore', 'pipe', 'ipc'],
    });
    t.after(() => {
      if (worker.exitCode === null && worker.signalCode === null) worker.kill();
      rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
    });
    let errors = '';
    worker.stderr.on('data', buf => { errors += buf; });
    const exit = once(worker, 'exit');
    const ready = await Promise.race([once(worker, 'message'), exit]);
    assert.equal(ready[0], 'ready', errors);
    const pid = Number(execFileSync('/usr/bin/pgrep', ['-P', String(worker.pid)], { encoding: 'utf8' }).trim());
    assert.ok(Number.isInteger(pid) && pid > 1);
    if (mode.startsWith('SIG')) worker.kill(mode);
    else worker.send('continue');
    const [code, signal] = await exit;
    if (mode === 'SIGKILL') assert.equal(signal, mode);
    if (mode === 'SIGTERM') assert.equal(code, 143);
    if (mode === 'throw') assert.match(errors, /intentional exception/);
    if (mode === 'disconnect') assert.match(errors, /WebSocket disconnected/);
    const alive = () => {
      try { process.kill(pid, 0); return true; }
      catch (err) { if (err.code === 'ESRCH') return false; throw err; }
    };
    for (let i = 0; i < 100 && alive(); i++) await sleep(50);
    assert.equal(alive(), false, `orphaned test browser ${pid}`);
    if (mode !== 'SIGKILL') assert.deepEqual(readdirSync(dir).filter(f => f.startsWith('biochem-cft-')), []);
  });
}
