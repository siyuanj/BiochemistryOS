import type React from "react";

// A gold armoured glove, right hand, back of the hand towards us, fingers up: our own drawing
// for the closing scene (scenes/Gauntlet.tsx). Drawn on a 600 x 820 box; the cuff runs off the
// bottom. It has six sockets: one on the thumb and one on each finger for the five apps, and a
// larger one in the back of the hand for the kernel.
//
// `fold` (0..1) folds the middle finger down towards the palm (the snap), `thumb` turns the
// thumb by that many degrees towards the fingers, `aura` (0..1) lights the gold glow behind it.
export const GLOVE_W = 600;
export const GLOVE_H = 820;

type Finger = { readonly cx: number; readonly w: number; readonly top: number; readonly knuckle: number };
// Index, middle, ring, little: where each finger's tip is and where it meets the hand.
const FINGERS: readonly Finger[] = [
  { cx: 196, w: 74, top: 118, knuckle: 340 },
  { cx: 276, w: 78, top: 78, knuckle: 334 },
  { cx: 356, w: 74, top: 106, knuckle: 340 },
  { cx: 432, w: 64, top: 180, knuckle: 358 },
];
const joints = (f: Finger) => [f.top + 0.36 * (f.knuckle - f.top), f.top + 0.66 * (f.knuckle - f.top)];
// The thumb turns about its root; at rest it leans 36 degrees out to the left.
const THUMB = { x: 182, y: 600, lean: -36, length: 250, w: 80, socket: 130, joint: 188 };
const KERNEL_SOCKET = { x: 310, y: 502, rx: 46, ry: 55 };
const SOCKET = { rx: 30, ry: 36 };

const rotate = (x: number, y: number, deg: number, ox: number, oy: number) => {
  const a = (deg * Math.PI) / 180;
  const dx = x - ox;
  const dy = y - oy;
  return [ox + dx * Math.cos(a) - dy * Math.sin(a), oy + dx * Math.sin(a) + dy * Math.cos(a)] as const;
};
const foldScale = (fold: number) => 1 - 0.5 * fold;

// Where socket i is (0 thumb, 1..4 the fingers; "kernel" the back of the hand) for a pose:
// its centre on the 600 x 820 box, its turn in degrees and how much it is squashed vertically.
export const socketAt = (
  i: number | "kernel",
  fold = 0,
  thumb = 0,
): { x: number; y: number; rot: number; sy: number } => {
  if (i === "kernel") return { x: KERNEL_SOCKET.x, y: KERNEL_SOCKET.y, rot: 0, sy: 1 };
  if (i === 0) {
    const [x, y] = rotate(THUMB.x, THUMB.y - THUMB.socket, THUMB.lean + thumb, THUMB.x, THUMB.y);
    return { x, y, rot: THUMB.lean + thumb, sy: 1 };
  }
  const f = FINGERS[i - 1];
  const [, j2] = joints(f);
  const y0 = (j2 + f.knuckle) / 2 + 2;
  const s = i === 2 ? foldScale(fold) : 1;
  return { x: f.cx, y: f.knuckle - (f.knuckle - y0) * s, rot: 0, sy: s };
};
// The socket sizes, for fitting a gem into them.
export const SOCKET_RX = SOCKET.rx;
export const KERNEL_RX = KERNEL_SOCKET.rx;

const GOLD = "url(#glove-gold)";
const EDGE = "#7a5110";

const FingerShape: React.FC<{ readonly f: Finger; readonly i: number }> = ({ f, i }) => {
  const [j1, j2] = joints(f);
  const s = socketAt(i + 1);
  return (
    <>
      <rect x={f.cx - f.w / 2} y={f.top} width={f.w} height={f.knuckle + 60 - f.top} rx={f.w / 2} fill={GOLD} stroke={EDGE} strokeWidth={3} />
      <rect x={f.cx - f.w / 2 + 9} y={f.top + 16} width={f.w * 0.2} height={f.knuckle - f.top - 40} rx={f.w * 0.1} fill="#ffffff" fillOpacity={0.32} />
      {[j1, j2].map((j) => (
        <path
          key={j}
          d={`M${f.cx - f.w / 2 + 5} ${j}Q${f.cx} ${j + 8} ${f.cx + f.w / 2 - 5} ${j}`}
          fill="none"
          stroke="#8a5d14"
          strokeWidth={3}
          strokeLinecap="round"
          strokeOpacity={0.85}
        />
      ))}
      <ellipse cx={s.x} cy={s.y} rx={SOCKET.rx} ry={SOCKET.ry} fill="#3a2606" stroke="#ffe39a" strokeWidth={3.5} />
    </>
  );
};

export const Glove: React.FC<{
  readonly fold?: number;
  readonly thumb?: number;
  readonly aura?: number;
  readonly width: number;
}> = ({ fold = 0, thumb = 0, aura = 0, width }) => {
  const middle = FINGERS[1];
  const t = socketAt(0, fold, thumb);
  return (
    <svg viewBox={`0 0 ${GLOVE_W} ${GLOVE_H}`} width={width} height={(width * GLOVE_H) / GLOVE_W} style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id="glove-gold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#fff3c4" />
          <stop offset="28%" stopColor="#f5c955" />
          <stop offset="56%" stopColor="#d9a13a" />
          <stop offset="84%" stopColor="#a8731c" />
          <stop offset="100%" stopColor="#7d5310" />
        </linearGradient>
        <linearGradient id="glove-cuff" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#e6b347" />
          <stop offset="100%" stopColor="#8f6016" />
        </linearGradient>
        <radialGradient id="glove-aura" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ffd75e" stopOpacity={0.75} />
          <stop offset="55%" stopColor="#ffb300" stopOpacity={0.25} />
          <stop offset="100%" stopColor="#ffb300" stopOpacity={0} />
        </radialGradient>
      </defs>
      <ellipse cx={300} cy={400} rx={430} ry={470} fill="url(#glove-aura)" opacity={aura} />
      {/* The thumb, behind the hand. */}
      <g transform={`rotate(${THUMB.lean + thumb} ${THUMB.x} ${THUMB.y})`}>
        <rect x={THUMB.x - THUMB.w / 2} y={THUMB.y - THUMB.length} width={THUMB.w} height={THUMB.length + 30} rx={THUMB.w / 2} fill={GOLD} stroke={EDGE} strokeWidth={3} />
        <rect x={THUMB.x - THUMB.w / 2 + 10} y={THUMB.y - THUMB.length + 18} width={16} height={THUMB.length - 70} rx={8} fill="#ffffff" fillOpacity={0.3} />
        <path
          d={`M${THUMB.x - THUMB.w / 2 + 5} ${THUMB.y - THUMB.joint}Q${THUMB.x} ${THUMB.y - THUMB.joint + 8} ${THUMB.x + THUMB.w / 2 - 5} ${THUMB.y - THUMB.joint}`}
          fill="none"
          stroke="#8a5d14"
          strokeWidth={3}
          strokeLinecap="round"
        />
      </g>
      <ellipse cx={t.x} cy={t.y} rx={SOCKET.rx} ry={SOCKET.ry} fill="#3a2606" stroke="#ffe39a" strokeWidth={3.5} transform={`rotate(${t.rot} ${t.x} ${t.y})`} />
      {/* The fingers; the middle one folds about its knuckle for the snap. */}
      {FINGERS.map((f, i) =>
        i === 1 ? (
          <g
            key={i}
            transform={`translate(0 ${middle.knuckle}) scale(1 ${foldScale(fold)}) translate(0 ${-middle.knuckle})`}
          >
            <FingerShape f={f} i={i} />
          </g>
        ) : (
          <FingerShape key={i} f={f} i={i} />
        ),
      )}
      {/* The back of the hand, over the roots of the fingers: its top edge is the knuckles. */}
      <path
        d="M150 374C150 348 168 336 196 336L276 330L356 336C420 340 470 350 470 388L458 560C452 628 432 664 404 668L208 668C178 664 160 630 158 580Z"
        fill={GOLD}
        stroke={EDGE}
        strokeWidth={3}
      />
      <path d="M176 352C240 344 380 344 448 360" fill="none" stroke="#ffffff" strokeOpacity={0.45} strokeWidth={5} strokeLinecap="round" />
      {/* The kernel's socket, set in a raised plate. */}
      <ellipse cx={KERNEL_SOCKET.x} cy={KERNEL_SOCKET.y} rx={KERNEL_SOCKET.rx + 18} ry={KERNEL_SOCKET.ry + 18} fill="#c98f2a" stroke={EDGE} strokeWidth={3} />
      <ellipse cx={KERNEL_SOCKET.x} cy={KERNEL_SOCKET.y} rx={KERNEL_SOCKET.rx} ry={KERNEL_SOCKET.ry} fill="#3a2606" stroke="#ffe39a" strokeWidth={4} />
      {/* The cuff. */}
      <path d="M176 652L424 652L478 840L122 840Z" fill="url(#glove-cuff)" stroke={EDGE} strokeWidth={3} />
      <rect x={168} y={636} width={264} height={46} rx={16} fill={GOLD} stroke={EDGE} strokeWidth={3} />
      <path d="M150 742L450 742M138 800L462 800" stroke="#6e4a0e" strokeWidth={3} strokeOpacity={0.7} />
      <path d="M300 692L318 716L300 740L282 716Z" fill="#ffe39a" stroke={EDGE} strokeWidth={2} />
    </svg>
  );
};
