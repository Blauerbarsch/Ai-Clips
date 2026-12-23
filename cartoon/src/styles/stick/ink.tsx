// Tusche-Pinsel des Strichmännchen-Stils
import React from "react";
import type { Brush } from "../../furniture";
import type { Pt } from "../../puppet";

export const INK = "#1c1720";
export const line = { stroke: INK, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const pt = (p: Pt[]) => p.map((q) => q.join(",")).join(" ");
export const ink: Brush = {
  rect: (x, y, w, h, c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} fill={c} {...line} strokeWidth={9} />,
  poly: (p, c) => <polygon points={pt(p)} fill={c} {...line} strokeWidth={9} />,
  ell: (x, y, rx, ry, c) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill={c} {...line} strokeWidth={9} />,
  line: (p, c, w = 9) => <g fill="none">{w > 11 && <polyline points={pt(p)} {...line} strokeWidth={w + 14} />}<polyline points={pt(p)} {...line} stroke={c} strokeWidth={w} /></g>,
  text: (x, y, size, s, c) => <text x={x} y={y} fontSize={size} style={{ fontFamily: "var(--comic, Luckiest)" }} textAnchor="middle" fill={c}>{s}</text>,
};
