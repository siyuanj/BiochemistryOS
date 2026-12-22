import type React from "react";
import type { Gem as GemSpec } from "./gems";

// A cut oval gem with the app's icon inside it, drawn on a 100 x 120 box centred on (0, 0).
// `glint` (0..1) moves a band of light across the face; `glow` is the radius in px of the
// coloured light around it; `icon` fades the white icon.
export const GEM_W = 100;
export const GEM_H = 120;
const RX = 44;
const RY = 54;
const FACETS = 8;

const ring = (k: number) =>
  Array.from({ length: FACETS }, (_, i) => {
    const a = (i / FACETS) * 2 * Math.PI - Math.PI / 2;
    return [RX * k * Math.cos(a), RY * k * Math.sin(a)] as const;
  });
const INNER = ring(0.58);
const OUTER = ring(1);

export const Gem: React.FC<{
  readonly gem: GemSpec;
  readonly width: number;
  readonly glint?: number;
  readonly glow?: number;
  readonly icon?: number;
  readonly style?: React.CSSProperties;
}> = ({ gem, width, glint = -1, glow = 0, icon = 1, style }) => {
  const id = `gem-${gem.key}`;
  const glintX = -70 + 140 * glint;
  return (
    <svg
      viewBox={`${-GEM_W / 2} ${-GEM_H / 2} ${GEM_W} ${GEM_H}`}
      width={width}
      height={(width * GEM_H) / GEM_W}
      style={{
        overflow: "visible",
        filter: glow > 0 ? `drop-shadow(0 0 ${glow}px ${gem.base}) drop-shadow(0 0 ${glow * 0.4}px ${gem.light})` : undefined,
        ...style,
      }}
    >
      <defs>
        <radialGradient id={`${id}-face`} cx="38%" cy="30%" r="80%">
          <stop offset="0%" stopColor={gem.light} />
          <stop offset="42%" stopColor={gem.base} />
          <stop offset="100%" stopColor={gem.dark} />
        </radialGradient>
        <clipPath id={`${id}-clip`}>
          <ellipse cx={0} cy={0} rx={RX} ry={RY} />
        </clipPath>
      </defs>
      <ellipse cx={0} cy={0} rx={RX} ry={RY} fill={`url(#${id}-face)`} />
      <g clipPath={`url(#${id}-clip)`}>
        {/* The facets: an inner table joined to the girdle, lit from the top left. */}
        {INNER.map(([x, y], i) => {
          const [nx, ny] = INNER[(i + 1) % FACETS];
          const [ox, oy] = OUTER[i];
          const [px, py] = OUTER[(i + 1) % FACETS];
          const lit = Math.cos(((i + 0.5) / FACETS) * 2 * Math.PI - Math.PI / 2 + 2.3);
          return (
            <path
              key={i}
              d={`M${x} ${y}L${nx} ${ny}L${px} ${py}L${ox} ${oy}Z`}
              fill={lit > 0 ? "#ffffff" : "#000000"}
              fillOpacity={Math.abs(lit) * 0.16}
              stroke="#ffffff"
              strokeOpacity={0.28}
              strokeWidth={0.8}
            />
          );
        })}
        <polygon
          points={INNER.map(([x, y]) => `${x},${y}`).join(" ")}
          fill="#ffffff"
          fillOpacity={0.08}
          stroke="#ffffff"
          strokeOpacity={0.4}
          strokeWidth={0.9}
        />
        {/* A band of light that sweeps across once. */}
        <rect
          x={glintX - 9}
          y={-80}
          width={18}
          height={160}
          fill="#ffffff"
          fillOpacity={0.55}
          transform={`rotate(24 ${glintX} 0)`}
        />
      </g>
      <ellipse cx={-15} cy={-27} rx={11} ry={6.5} fill="#ffffff" fillOpacity={0.6} transform="rotate(-32 -15 -27)" />
      <ellipse cx={0} cy={0} rx={RX} ry={RY} fill="none" stroke={gem.dark} strokeWidth={2.2} />
      <g
        transform="translate(-19 -19) scale(1.6)"
        style={{ color: "#ffffff" }}
        fill="none"
        stroke="#ffffff"
        strokeWidth={1.7}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={icon}
        dangerouslySetInnerHTML={{ __html: gem.icon }}
      />
    </svg>
  );
};
