// Recipes to animate an approved image without changing it (REELS-QUALITY §6, Dec 8, 2026). Each one came from an error
// the person saw on pause and already has the physics solved: no need to rediscover it scene by scene.
// Every measurement is in pixels of the IMAGE (the ones states.py grid gives), never by eye.
//
//   const g = canvas();                          // 1024×1536 image set to 1080 wide, 200 px below the top edge
//   rest(…)       "object that rests": a stamp, a glass. Resting, its underside doesn't show; the ink appears when it lifts
//   path(…)       "follows a surface": a card along a band, through the measured points and shrinking with distance
//   opening(…)    "comes out of the fog": what's behind appears through a hole with a WIDE, fixed edge (otherwise heads float)
//   lightUp(…)    "figure that lights up": one after another, from near to far and faster each time, with a flash
//   arrive(…)     something reacts when what moves passes by it (each robot's eyes)
import type { CSSProperties } from "react";
import { Easing, interpolate } from "remotion";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const c01 = (v: number) => Math.min(1, Math.max(0, v));

export type Canvas = { K: number; TOP: number; W: number; H: number; IMG: CSSProperties; pct: (x: number, y: number) => string };
export const canvas = (W = 1024, H = 1536, width = 1080, top = 200): Canvas => {
  const K = width / W;
  return {
    K, TOP: top, W, H,
    IMG: { position: "absolute", left: 0, top, width, height: H * K },
    pct: (x, y) => `${(x / W) * 100}% ${(y / H) * 100}%`,
  };
};

const mask = (m: string): CSSProperties => ({ maskImage: m, WebkitMaskImage: m });

/** Object that rests. `down` goes from 0 (up, as in the approved image) to 1 (resting).
 *  edge: y of the object's bottom edge WITHOUT its underside (measured); face: height of that underside in image px.
 *  Returns: move (the object's translate), the mask for the whole piece (the underside is revealed from top to bottom
 *  with the height: flush, nothing shows; from `threshold` of the lift, it shows whole) and `contact` (0-1) for the
 *  contact shadow. ALWAYS underneath goes the piece cut at the edge (states.py rest), and the ink or mark lights up
 *  when it lifts, not before (it peeked out at the sides). */
export const rest = (g: Canvas, { down, travel, edge, face, origin, squash = 0, threshold = 0.3 }: {
  down: number; travel: number; edge: number; face: number; origin: [number, number]; squash?: number; threshold?: number;
}) => {
  const shown = c01((1 - down) / threshold);
  const cut = (edge + shown * face) * g.K;
  return {
    move: { transformOrigin: g.pct(...origin), translate: `0 ${down * travel * g.K}px`, scale: `${1 + 0.02 * squash} ${1 - 0.04 * squash}` } as CSSProperties,
    whole: { opacity: shown > 0 ? 1 : 0, ...mask(`linear-gradient(to bottom, black ${cut}px, transparent ${cut + 2}px)`) } as CSSProperties,
    shown,
    contact: 1 - shown,
  };
};

/** Follows a surface through MEASURED points: [x, y, scale] in image px (the first one is where it sits in the approved image).
 *  p goes from 0 to 1 along the path (by distance, not by point). Returns the style and where it goes (x, y). */
export const path = (g: Canvas, points: [number, number, number?][], p: number) => {
  const pts = points.map(([x, y, s]) => [x, y, s ?? 1] as [number, number, number]);
  const lengths = [0];
  for (let i = 1; i < pts.length; i++) lengths.push(lengths[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const d = c01(p) * lengths[lengths.length - 1];
  let i = 1;
  while (i < pts.length - 1 && lengths[i] < d) i++;
  const u = lengths[i] === lengths[i - 1] ? 0 : (d - lengths[i - 1]) / (lengths[i] - lengths[i - 1]);
  const [x0, y0, s0] = pts[i - 1], [x1, y1, s1] = pts[i];
  const x = x0 + (x1 - x0) * u, y = y0 + (y1 - y0) * u, s = s0 + (s1 - s0) * u;
  return {
    x, y,
    style: { transformOrigin: g.pct(pts[0][0], pts[0][1]), translate: `${(x - pts[0][0]) * g.K}px ${(y - pts[0][1]) * g.K}px`, scale: `${s}` } as CSSProperties,
  };
};

/** Comes out of the fog: the mask for the fog layer (over what appears), with an elliptical hole at `center` that grows
 *  with f (0 = closed; 1 = the size of `radius`) and a wide, FIXED edge in px. With an edge that grows with the hole,
 *  at first the edge is short and what's behind comes out cut off (heads without bodies). `covered` (0-1) is the
 *  opacity of a second, whole fog on top while the hole is small. */
export const opening = (g: Canvas, { center, f, radius, edge = 260, close = 1.2 }: {
  center: [number, number]; f: number; radius: [number, number]; edge?: number; close?: number;
}) => {
  const rx = radius[0] * f * g.K, ry = radius[1] * f * g.K;
  const inner = (100 * rx) / (rx + edge);
  const tall = edge * (radius[1] / radius[0]);
  return {
    fog: mask(`radial-gradient(ellipse ${rx + edge}px ${ry + tall}px at ${center[0] * g.K}px ${center[1] * g.K}px, transparent ${inner}%, black 100%)`),
    covered: 1 - interpolate(f, [0, close], [0, 1], clamp),
  };
};

/** Figures that light up one after another (ordered from near to far), faster each time.
 *  Returns, for figure i of n, its opacity and that of its flash. */
export const lightUp = (t: number, i: number, n: number, { from, span, each = 0.25 }: { from: number; span: number; each?: number }) => {
  const at = from + span * Math.sqrt(i / n);
  return {
    v: interpolate(t, [at, at + each], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) }),
    flash: interpolate(t, [at, at + 0.12, at + 0.6], [0, 1, 0], clamp),
  };
};

/** Something reacts when what moves (in x) passes by it: it lights up on arrival and then dims a little. */
export const arrive = (x: number, beside: number, { before = 60, after = 140, keep = 0.65 } = {}) => {
  const v = interpolate(x, [beside - before, beside], [0, 1], clamp);
  return { v: v * (1 - (1 - keep) * interpolate(x, [beside, beside + after], [0, 1], clamp)), flash: v * (1 - interpolate(x, [beside, beside + after - 20], [0, 1], clamp)) };
};

// Attention (the creator, Dec 8, 2026: "attention has to hold through the whole video"): the push is visible (10 %, not
// 4.5 %) and each key word gives a soft camera beat (+3 % over 7 frames, and it stays), like in the hook.
// beats in seconds from the start of the shot.
export const pushWithBeats = (L: number, dur: number, beats: number[] = [], base = 0.1) => {
  const c = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
  return 1 + base * interpolate(L, [0, dur], [0, 1], { ...c, easing: Easing.inOut(Easing.sin) }) +
    beats.reduce((a, at) => a + 0.03 * interpolate(L, [at * 30, at * 30 + 7], [0, 1], { ...c, easing: Easing.inOut(Easing.cubic) }), 0);
};

// A camera per scene (the creator, Dec 8, 2026: "the zooms are very repetitive"): each scene gets ITS own move, drawn from
// what it tells (a pan, pulling back to reveal, following an object, framing cuts, still with a shake), and two scenes in
// a row never repeat. A shot is where the camera looks (px of the 1080 × 1920 frame) and how close it is.
export type Shot = { x: number; y: number; z: number };
const CENTER: [number, number] = [540, 1010];
// The style for the layer that moves. x is limited so the side edges never show.
export const framing = ({ x, y, z }: Shot, c: [number, number] = CENTER): CSSProperties => {
  const lx = Math.min(Math.max(x, c[0] / z), 1080 - (1080 - c[0]) / z);
  return { transformOrigin: "0 0", transform: `translate(${c[0] - z * lx}px, ${c[1] - z * y}px) scale(${z})` };
};
// From shot to shot, smoothly (t in seconds of the shot).
export const glide = (t: number, shots: [number, Shot][], easing = Easing.inOut(Easing.cubic)): Shot => {
  const c = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing } as const;
  const ts = shots.map(([at]) => at);
  return {
    x: interpolate(t, ts, shots.map(([, m]) => m.x), c),
    y: interpolate(t, ts, shots.map(([, m]) => m.y), c),
    z: interpolate(t, ts, shots.map(([, m]) => m.z), c),
  };
};
// Hard framing cuts: the current shot is the last one that has already started.
export const cuts = (t: number, shots: [number, Shot][]): Shot => [...shots].reverse().find(([at]) => t >= at)?.[1] ?? shots[0][1];
// A shake that dies out (the hit of something landing): px downward and extra zoom.
export const shake = (t: number, at: number, strength = 12) => {
  if (t < at) return { dy: 0, dz: 0 };
  const d = t - at;
  const fade = Math.exp(-d * 9);
  return { dy: strength * Math.sin(d * 2 * Math.PI * 8) * fade, dz: 0.03 * fade };
};
