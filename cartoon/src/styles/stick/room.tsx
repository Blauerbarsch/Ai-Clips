// Räume mit Tiefe: Wand, Boden, Licht von oben. Farbe kommt aus dem Szenenplan (bg), Möbel aus furniture.tsx.
import React from "react";
import { random } from "remotion";
import { at, Brush, Props } from "../../furniture";
import { Pt, shade } from "../../puppet";
import { Extra, INK } from "./figure";

const line = { stroke: INK, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const pt = (p: Pt[]) => p.map((q) => q.join(",")).join(" ");
export const ink: Brush = {
  rect: (x, y, w, h, c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} fill={c} {...line} strokeWidth={9} />,
  poly: (p, c) => <polygon points={pt(p)} fill={c} {...line} strokeWidth={9} />,
  ell: (x, y, rx, ry, c) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill={c} {...line} strokeWidth={9} />,
  line: (p, c, w = 9) => <g fill="none">{w > 11 && <polyline points={pt(p)} {...line} strokeWidth={w + 14} />}<polyline points={pt(p)} {...line} stroke={c} strokeWidth={w} /></g>,
  text: (x, y, size, s, c) => <text x={x} y={y} fontSize={size} style={{ fontFamily: "var(--comic, Luckiest)" }} textAnchor="middle" fill={c}>{s}</text>,
};

export const WALL: Record<string, string> = {
  blue: "#4f86b8", yellow: "#d9a93c", green: "#4fa172", red: "#b8453f", purple: "#7a63b5", pink: "#cf6f94", teal: "#3f9ba0", orange: "#d97f45", night: "#33407a", gray: "#68788a",
};
export const FLOOR = 1180;   // Kante Wand/Boden
export const FEET = 1420;    // hier stehen die Figuren

export const Room: React.FC<{ bg: string; kind: string; label?: string; t: number; SW: number; close: boolean; uid: string }> = ({ bg, kind, label, t, SW, close, uid }) => {
  const c = WALL[bg] ?? WALL.blue, cx = SW / 2, out = kind === "outside", wide = SW > 1400;
  const wall = out ? (bg === "night" ? "#2a3570" : "#7fc4e8") : c, floor = out ? "#6fae5c" : shade(c, -0.42);
  const P = Props, b = ink, far = Math.min(cx - 170, 1000);
  let set: React.ReactNode = null;
  switch (kind) {
    case "kitchen": set = <g>{at(cx - 60, 560, P.window(b), 0.95)}{at(cx - 330, FLOOR + 14, P.counter(b, t))}{at(cx + 390, FLOOR + 14, P.fridge(b), 1.1)}{wide && at(cx - far, FLOOR + 14, P.shelf(b))}{wide && at(cx + far, FLOOR + 14, P.plant(b, t), 1.3)}</g>; break;
    case "office": set = <g>{at(cx - 150, 560, P.board(b), 0.95)}{at(cx + 330, 480, P.clock(b, t, 1.5))}{at(cx + 330, FLOOR + 14, P.desk(b, t), 0.95)}{at(cx - 440, FLOOR + 14, P.plant(b, t), 1.25)}{wide && at(cx - far, FLOOR + 14, P.shelf(b))}{wide && at(cx + far, 560, P.window(b))}</g>; break;
    case "meeting": set = <g>{at(cx, 520, P.board(b), 1.15)}{at(cx - 440, 450, P.clock(b, t, 6), 0.9)}{[-400, -200, 200, 400].map((x, i) => <Extra key={i} x={cx + x} y={FLOOR + 60} s={0.62} t={t} seed={i + 1} />)}{at(cx, FLOOR + 40, P.meeting(b, Math.min(SW - 40, 1250)))}{wide && at(cx - far, FLOOR + 14, P.plant(b, t), 1.4)}</g>; break;
    case "door": set = <g>{at(cx + 40, FLOOR + 6, P.door(b, (label ?? "").slice(0, 4).toUpperCase()), 1.12)}{at(cx - 380, 600, P.picture(b), 1.05)}{at(cx + 430, FLOOR + 14, P.plant(b, t), 1.1)}{wide && at(cx - far, FLOOR + 14, P.lamp(b), 1.2)}</g>; break;
    case "home": set = <g>{at(cx + 250, 540, P.window(b, bg === "night" ? "#1d2a5c" : "#8fd3f5", bg === "night"), 1.02)}{at(cx - 270, 560, P.picture(b), 1.1)}{at(cx - 60, FLOOR + 40, P.sofa(b, shade(c, 0.25), shade(c, 0.08)), 1.2)}{at(cx + 420, FLOOR + 14, P.lamp(b), 1.1)}{wide && at(cx - far, FLOOR + 14, P.shelf(b))}{wide && at(cx + far, FLOOR + 14, P.plant(b, t), 1.4)}</g>; break;
    case "outside": set = <g>
      {bg !== "night" ? b.ell(cx + 300, 430, 92, 92, "#ffe14d") : b.ell(cx + 300, 430, 80, 80, "#f6f3dc")}
      {[0, 1, 2, 3].map((i) => <React.Fragment key={i}>{at(((t * (14 + i * 5) + i * 760 + 100) % (SW + 500)) - 250, 380 + (i % 3) * 120, P.cloud(b), 0.95 - (i % 2) * 0.25)}</React.Fragment>)}
      {at(cx - 330, FLOOR + 14, P.house(b), 1.05)}{at(cx + 330, FLOOR + 14, P.house(b, "#c9a7dd", "#5b4a86"), 0.95)}{at(cx + 20, FLOOR + 20, P.tree(b, t), 0.95)}{at(cx - 500, FLOOR + 60, P.streetlight(b))}
      {wide && at(cx - far, FLOOR + 14, P.house(b, "#8fd09a", "#3d6b52"))}{wide && at(cx + far, FLOOR + 14, P.tree(b, t), 1.5)}</g>; break;
    case "party": set = <g><g transform="translate(0 260)">{P.garland(b, SW, t)}</g>{[-430, -300, 330, 450].map((x, i) => <React.Fragment key={i}>{at(cx + x, 760 + (i % 2) * 90 + Math.sin(t * 1.3 + i) * 14, P.balloon(b, ["#ff5a5f", "#ffd15a", "#4aa3df", "#58b868"][i], t + i))}</React.Fragment>)}
      {[-420, -140, 140, 420].map((x, i) => <Extra key={i} x={cx + x} y={FLOOR + 40} s={0.74} t={t * 1.6} seed={i * 3} />)}{wide && [-far, far].map((x, i) => <Extra key={i} x={cx + x} y={FLOOR + 40} s={0.8} t={t * 1.6} seed={i + 7} />)}</g>; break;
  }
  const n = Math.ceil(SW / 200) + 6;
  return (
    <g>
      <defs>
        <linearGradient id={`${uid}w`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#12101c" stopOpacity={0.62} /><stop offset="0.5" stopColor="#12101c" stopOpacity={0.06} /><stop offset="1" stopColor="#12101c" stopOpacity={0.12} /></linearGradient>
        <radialGradient id={`${uid}l`} cx="0.5" cy="0.5" r="0.5"><stop offset="0" stopColor="#fff3c9" stopOpacity={0.55} /><stop offset="1" stopColor="#fff3c9" stopOpacity={0} /></radialGradient>
      </defs>
      <rect width={SW} height={1920} fill={wall} />
      {!out && kind !== "none" && [...Array(Math.ceil(SW / 150))].map((_, i) => <rect key={i} x={cx - Math.ceil(SW / 300) * 150 + i * 150} y={0} width={62} height={FLOOR} fill="#fff" opacity={0.055} />)}
      <ellipse cx={cx} cy={760} rx={Math.min(SW * 0.62, 900)} ry={700} fill={`url(#${uid}l)`} />
      <rect x={-20} y={FLOOR} width={SW + 40} height={760} fill={floor} {...line} strokeWidth={10} />
      {out ? <g><polygon points={`${cx - 190},${FLOOR + 5} ${cx + 190},${FLOOR + 5} ${cx + 620},1930 ${cx - 620},1930`} fill="#d9c49a" {...line} strokeWidth={9} /></g>
        : <g stroke={shade(c, -0.62)} strokeWidth={6}>{[...Array(n * 2 + 1)].map((_, i) => <line key={i} x1={cx + (i - n) * 120} y1={FLOOR + 5} x2={cx + (i - n) * 290} y2={1930} />)}<line x1={0} x2={SW} y1={FLOOR + 90} y2={FLOOR + 90} /><line x1={0} x2={SW} y1={FLOOR + 250} y2={FLOOR + 250} /><line x1={0} x2={SW} y1={FLOOR + 500} y2={FLOOR + 500} /></g>}
      {!out && <rect x={-20} y={FLOOR - 46} width={SW + 40} height={48} fill={shade(c, 0.3)} {...line} strokeWidth={9} />}
      {set}
      <rect width={SW} height={1920} fill={`url(#${uid}w)`} />
      <ellipse cx={cx} cy={FEET + 6} rx={Math.min(SW * 0.48, 760)} ry={120} fill="#fff3c9" opacity={0.16} />
    </g>
  );
};

/** Tempolinien für energische Momente, springen alle 3 Bilder um */
export const Speed: React.FC<{ SW: number; f: number; c: string }> = ({ SW, f, c }) => {
  const k = Math.floor(f / 3), R = Math.hypot(SW, 1920) * 0.62;
  return (
    <g>
      {[...Array(56)].map((_, i) => {
        const a = (i / 56) * Math.PI * 2 + random(`a${i}${k}`) * 0.07, r = 560 + random(`r${i}${k}`) * 260, w = 0.012 + random(`w${i}${k}`) * 0.03;
        const p = (ang: number, d: number) => `${SW / 2 + Math.cos(ang) * d * Math.max(1, SW / 1500)},${800 + Math.sin(ang) * d * 1.25}`;
        return <polygon key={i} points={`${p(a, r)} ${p(a - w, R * 1.3)} ${p(a + w, R * 1.3)}`} fill={i % 3 ? "#fff" : shade(c, -0.5)} opacity={i % 3 ? 0.62 : 0.6} />;
      })}
    </g>
  );
};
