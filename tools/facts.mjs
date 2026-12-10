// Facts the presentation and the opening film show, read from the project instead of typed in:
// the counts from `python3 tools/build.py --check`, the members' names from
// report/members.local.json (not in Git), and the need each growth step answers.
// Used by slides/build_deck.mjs and video/render.mjs.
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(fileURLToPath(import.meta.url), '..', '..');

// Counts from the build check. Throws when the check fails or when the data no longer support
// what the slides and the film say (every reaction annotated, every case ready, every ledger checked).
export function buildStats() {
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
  const steps = stages().length;
  return { modules, reactions, metabolites, balanced, cases, presets, expectations, ledgers, cellTypes, proteins, steps };
}

const stages = () => {
  const s = JSON.parse(readFileSync(join(ROOT, 'data', 'stages.json'), 'utf8'));
  return Array.isArray(s) ? s : s.stages;
};

// The need behind each growth step: the part of its English title before the colon
// ("Making glucose when fasting: gluconeogenesis" -> "Making glucose when fasting").
export const stageNeeds = () => stages().map((s) => String(s.title.en).split(':')[0].trim());

// GitHub user name -> the name to show, in the order of the cover. Without the local file the
// GitHub user names are shown and the caller is told.
export function memberNames() {
  const handles = ['siyuanj', 'gjt', 'quanshengjie604-beep', 'ChristAmour8'];
  const file = join(ROOT, 'report', 'members.local.json');
  const local = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
  const missing = handles.filter((h) => !(local[h] && String(local[h].name || '').trim()));
  if (missing.length) console.warn(`names not in report/members.local.json, GitHub user names used: ${missing.join(', ')}`);
  return Object.fromEntries(handles.map((h) => [h, (local[h] && String(local[h].name || '').trim()) || h]));
}
