// Ausschneiden: jedes Teil bekommt leicht krumme Kanten, helle Schnittkante, Papierstruktur und Schatten.
import React from "react";
import { random, staticFile } from "remotion";
import type { Brush } from "../../furniture";
import { circle } from "../../furniture";
import { Pt } from "../../puppet";

export const PEN = "#2b2430";
const str = (p: Pt[]) => p.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ");
type Opt = { j?: number; e?: number; w?: number; lift?: number; o?: Pt; rot?: number };

/** pts sind lokal; o/rot setzen das Teil ins Bild. Der Schatten fällt immer nach rechts unten. */
export const cut = (pts: Pt[], c: string, { j = 4, e = 0.8, w = 4, lift = 1, o = [0, 0], rot = 0 }: Opt = {}) => {
  const q = pts.map(([x, y], i): Pt => [x + (random(`${i}x${Math.round(x * 3 + y)}`) - 0.5) * j * 2, y + (random(`${i}y${Math.round(y * 3 - x)}`) - 0.5) * j * 2]);
  const s = str(q), tf = `translate(${o[0]} ${o[1]}) rotate(${rot})`;
  const sh = (d: number, op: number) => <g transform={`translate(${d * 0.7 * lift} ${d * lift})`}><polygon points={s} transform={tf} fill="#1b1020" opacity={op} stroke="#1b1020" strokeWidth={w} strokeLinejoin="round" /></g>;
  return (
    <g>
      {lift > 0 && <g>{sh(17, 0.1)}{sh(11, 0.14)}{sh(5, 0.2)}</g>}
      <g transform={tf}><polygon points={s} fill={c} stroke="#fffaf0" strokeOpacity={e} strokeWidth={w} strokeLinejoin="round" /><polygon points={s} fill="url(#grain)" /></g>
    </g>
  );
};
export const box = (x: number, y: number, w: number, h: number): Pt[] => [[x, y], [x + w / 2, y], [x + w, y], [x + w, y + h / 2], [x + w, y + h], [x + w / 2, y + h], [x, y + h], [x, y + h / 2]];
/** Papierstreifen entlang einer Linie */
export const ribbon = (p: Pt[], w: number): Pt[] => {
  const side = (s: number) => p.map((q, i): Pt => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [q[0] - ((b[1] - a[1]) / l) * w * s, q[1] + ((b[0] - a[0]) / l) * w * s]; });
  return [...side(0.5), ...side(-0.5).reverse()];
};
export const Brad: React.FC<{ p: Pt; s?: number }> = ({ p, s = 1 }) => (
  <g transform={`translate(${p[0]} ${p[1]}) scale(${s})`}><circle cx="3" cy="5" r="13" fill="#1b1020" opacity={0.35} /><circle r="12" fill="#d9a63a" /><circle cx="-4" cy="-4" r="4.5" fill="#ffeaa8" /></g>
);
export const Grain = () => <pattern id="grain" width="512" height="512" patternUnits="userSpaceOnUse"><image href={staticFile("paper/grain.png")} width="512" height="512" /></pattern>;

export const paper: Brush = {
  rect: (x, y, w, h, c) => cut(w < 30 || h < 30 ? [[x, y], [x + w, y], [x + w, y + h], [x, y + h]] : box(x, y, w, h), c, { j: Math.min(4, w * 0.05, h * 0.05), w: 3, lift: 0.45 }),
  poly: (p, c) => cut(p, c, { j: 2.5, w: 3, lift: 0.6 }),
  ell: (x, y, rx, ry, c) => cut(circle(x, y, rx, ry, rx < 30 ? 9 : 18), c, { j: Math.min(3, rx * 0.06), w: rx < 20 ? 1.5 : 3, lift: 0.5 }),
  line: (p, c, w = 9) => cut(ribbon(p, Math.max(8, w)), c, { j: 0.6, w: 1.5, lift: 0.35 }),
  text: (x, y, size, s, c) => <text x={x} y={y} fontSize={size} style={{ fontFamily: "var(--comic, Luckiest)" }} textAnchor="middle" fill={c}>{s}</text>,
};
