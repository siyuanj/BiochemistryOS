// The five apps of the web app as gems, plus the kernel (the network they all read), for the
// closing scene (scenes/Gauntlet.tsx). Icon paths are the web app's own Dock icons
// (web/app.js, ICONS: build, atlas, case, trace, cell), drawn on a 24 x 24 grid; TONE is the
// faint fill and SOLID the full fill they use there, here in white.
const TONE = 'fill="currentColor" fill-opacity=".28"';
const SOLID = 'fill="currentColor" stroke="none"';

export type Gem = {
  readonly key: string;
  readonly name: string;
  readonly light: string;
  readonly base: string;
  readonly dark: string;
  readonly icon: string;
};

// Left to right as they sit on the glove: thumb, index, middle, ring, little finger.
export const APPS: readonly Gem[] = [
  {
    key: "build",
    name: "Grow",
    light: "#b6f5cf",
    base: "#1fbf6a",
    dark: "#0b6b3a",
    icon:
      `<path d="M12 12.8C12 8.3 14.7 5.6 19.6 5.4c.1 4.7-2.6 7.3-7.6 7.4z" ${TONE}/><path d="M12 15.6c0-3.6-2.3-5.7-6.8-5.8-.1 3.6 2.2 5.7 6.8 5.8z" ${TONE}/>` +
      '<path d="M12 20V12.6M7.5 20h9"/>',
  },
  {
    key: "atlas",
    name: "Atlas",
    light: "#b9dcff",
    base: "#0a84ff",
    dark: "#0a4a99",
    icon:
      `<path d="M8.8 4.4l6.4 2.2v13l-6.4-2.2z" ${TONE} stroke="none"/><path d="M3.5 6.6 8.8 4.4l6.4 2.2 5.3-2.2v13l-5.3 2.2-6.4-2.2-5.3 2.2z"/>` +
      '<path d="M8.8 4.4v13M15.2 6.6v13"/>',
  },
  {
    key: "case",
    name: "Stress-test",
    light: "#ffc2bd",
    base: "#ff3b30",
    dark: "#99140d",
    icon:
      `<path d="M7.6 13.2h8.8L19 17.6a1.9 1.9 0 0 1-1.65 2.9H6.65A1.9 1.9 0 0 1 5 17.6z" ${TONE} stroke="none"/>` +
      '<path d="M9.3 3.5h5.4M10.2 3.5v5.3L5 17.6a1.9 1.9 0 0 0 1.65 2.9h10.7A1.9 1.9 0 0 0 19 17.6l-5.2-8.8V3.5"/><path d="M9.6 16.6l1.7 1.6 3.2-3.2"/>',
  },
  {
    key: "trace",
    name: "Trace",
    light: "#ffd9a8",
    base: "#ff8a00",
    dark: "#a34f00",
    icon:
      `<path d="M10.4 7L15.94 10.2v6.4L10.4 19.8 4.86 16.6v-6.4z" ${TONE}/><circle cx="15.94" cy="10.2" r="2.6" ${SOLID}/>` +
      `<path d="M19.6 2c.31 1.72.88 2.29 2.6 2.6-1.72.31-2.29.88-2.6 2.6-.31-1.72-.88-2.29-2.6-2.6 1.72-.31 2.29-.88 2.6-2.6z" ${SOLID}/>`,
  },
  {
    key: "cell",
    name: "Cell",
    light: "#dcc8ff",
    base: "#8e5cff",
    dark: "#4b25a8",
    icon:
      `<path d="M12 3.6c4.9 0 8.6 3.6 8.6 8.2s-3.7 8.6-8.6 8.6-8.6-3.8-8.6-8.4S7.1 3.6 12 3.6z"/><circle cx="9.3" cy="10.2" r="2.7" ${TONE}/>` +
      '<rect x="12.4" y="13.2" width="5.6" height="3" rx="1.5"/>',
  },
];

// The kernel: the one network every app reads (report Figure 1a), set in the back of the hand.
// Its icon is a small network: three nodes joined.
export const KERNEL: Gem = {
  key: "kernel",
  name: "Kernel",
  light: "#fff6b0",
  base: "#ffc800",
  dark: "#a87400",
  icon:
    `<circle cx="6" cy="16.5" r="2.6" ${TONE}/><circle cx="18" cy="16.5" r="2.6" ${TONE}/><circle cx="12" cy="6" r="2.6" ${TONE}/>` +
    '<path d="M7.3 14.2 10.7 8.3M13.3 8.3l3.4 5.9M8.6 16.5h6.8"/>',
};
