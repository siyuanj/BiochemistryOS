// Build a longer arrangement from the original project score without touching its WAV.
// The score is pinned because the timing edits below are intentionally narrow.
import {createHash} from 'node:crypto';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const src = readFileSync(new URL('../make_bgm.mjs', import.meta.url), 'utf8');
if (createHash('sha256').update(src).digest('hex') !==
    '44ba69d14db57d46fdbe9bb15ae7df0bad7b701a0bf25885e5fc25d03d5ee1ab') {
  throw new Error('Restore the 6fe2029 score before building the extended arrangement.');
}
const out = resolve(process.argv[2], 'arrangement.mjs');
mkdirSync(resolve(process.argv[2]), {recursive:true});
const fx = `
// Five quiet, panned clicks beneath the bells. A servo glide as the wrist turns,
// then a short silence in the treble before the dry attack at frame 342.
for (let j = 0; j < 5; j++) {
  const start = Math.round(at(117 + 9*j) * SR);
  for (let i=0; i<SR*0.117; i++) {
    const t=i/SR;
    const v=0.053 * Math.exp(-65*t) * (Math.sin(TAU*(440+55*j)*t) + 0.72*(rnd()*2-1));
    L[start+i]+=v*(1.2-0.1*j); R[start+i]+=v*(0.8+0.1*j);
  }
}
for (const [frame,len,amp,pan] of [[63,34,0.034,-0.1],[203,40,0.056,-0.32],[266,47,0.021,0.2]]) {
  const start=Math.round(at(frame)*SR);
  let low=0, high=0, phase=0;
  for(let i=0; i<len*SR/30; i++) {
    const t=i*30/(len*SR), env=Math.sin(t*Math.PI)**2;
    phase += TAU*(115+115*t*t)/SR;
    low+=.12*(rnd()*2-1-low);
    high+=.021*(low-high);
    const v=env*amp*(low-high+0.26*Math.sin(phase));
    L[start+i]+=v*(1-pan); R[start+i]+=v*(1+pan);
  }
}
for (const [offset,amp,tone] of [[0,.19,980],[.0024,.15,1470],[.017,.026,1960],[.063,.011,1310]]) {
  let start=Math.round((at(342)+offset)*SR);
  for(let i=0;i<SR*.12;i++) {
    const t=i/SR;
    const v=amp*(Math.sin(TAU*t*tone)*Math.exp(-170*t)+.46*(rnd()*2-1)*Math.exp(-270*t));
    L[start+i]+=v; R[start+i]+=.94*v;
  }
}
for (const [f,m] of [[343,84],[345,88],[348,91],[352,96]])
  note(at(f),1.45,hz(m),.023,(f-347)*.13,bellShape,bellEnv,.8);
`;
const extended = src
  .replace('FILM_BARS = 27; // 64.8 s', 'FILM_BARS = 29; // 69.6 s')
  .replace('20, 22, 25]', '20, 22, 27]')
  .replace('[25, 2, 3], [26, 0, 2], [26, 2, 1]', '[27, 2, 3], [28, 0, 2], [28, 2, 1]')
  .replaceAll('bar < 25;', 'bar < 26;')
  .replace('>= 24.5', '>= 25.5')
  .replace('bar < 24)', 'bar < 25)')
  .replace('Math.floor(at(171) * SR)', 'Math.floor(at(296) * SR)')
  .replaceAll('at(198)', 'at(342)')
  .replace('const revL =', fx + '\nconst revL =');
if (!extended.includes(fx) || !extended.includes('at(342) * SR')) throw new Error('Missing timing cue');
// Keep the instruments and pitch intact. The armor edit has one fewer bar before credits.
const closeup = process.argv[3] === 'closeup'; // same length and snap as the armor cut
const armor = closeup || process.argv[3] === 'armor';
let music = armor ? extended
  .replace('FILM_BARS = 29; // 69.6 s', 'FILM_BARS = 28; // 67.2 s')
  .replace('20, 22, 27]', '20, 22, 26]')
  .replace('[27, 2, 3], [28, 0, 2], [28, 2, 1]', '[26, 2, 3], [27, 0, 2], [27, 2, 1]')
  .replace('at(117 + 9 * i)', 'at(90 + 9 * i)')
  .replace('at(117 + 9*j)', 'at(90 + 9*j)')
  .replaceAll('at(171)', 'at(144)')
  .replace('at(296)', 'at(236)')
  .replaceAll('at(342)', 'at(270)')
  .replace('note(at(f),1.45', 'note(at(f-72),1.45')
  .replace('[63,34,', '[51,25,').replace('[203,40,', '[169,29,').replace('[266,47,','[216,32,')
  : extended;
if (armor && (!music.includes('at(270) * SR') || !music.includes('FILM_BARS = 28;') ||
    /at\((117|171|342)/.test(music))) throw new Error('Incomplete armor cue map');
if (closeup) {
  // Gems land every 6 frames from 72, the kernel at 108. The arpeggio stops at 216 and leaves
  // three heartbeats on the beat, then the scrape of the slipping finger, up to the snap at 270.
  const cues = [['at(90 + 9 * i)', 'at(72 + 6 * i)'], ['at(90 + 9*j)', 'at(72 + 6*j)'], ['at(144)', 'at(108)'],
    ['at(236)', 'at(214)'], ['[51,25,', '[46,22,'], ['[169,29,', '[122,26,'], ['[216,32,', '[174,28,'], ['>= 25.5', '>= 25']];
  for (const [from, to] of cues) {
    if (!music.includes(from)) throw new Error('Missing cue ' + from);
    music = music.replaceAll(from, to);
  }
  music = music.replace('const revL =', `
for (const [frame, amp] of [[216,.075],[234,.10],[252,.125]]) for (const [lag, g] of [[0,1],[.17,.6]]) {
  const start=Math.round((at(frame)+lag)*SR);
  let ph=0;
  for(let i=0;i<SR*.3;i++) {
    const t=i/SR;
    ph+=TAU*(43+34*Math.exp(-t/.03))/SR;
    const v=amp*g*Math.sin(ph)*Math.min(1,t/.004)*Math.exp(-t/.085);
    L[start+i]+=v; R[start+i]+=v;
  }
}
{
  const start=Math.round(at(253)*SR), len=Math.round(17*SR/30);
  let lo=0, hi=0;
  for(let i=0;i<len;i++) {
    const u=i/len, x=rnd()*2-1;
    lo+=.42*(x-lo); hi+=.12*(lo-hi);
    const v=.045*u*u*(lo-hi)*(.65+.35*Math.sin(TAU*(38+30*u)*i/SR));
    L[start+i]+=.8*v; R[start+i]+=1.15*v;
  }
}
const revL =`);
}
writeFileSync(out,music);
await import(pathToFileURL(out));
