// Dunkle Orte mit genau einer starken Lichtquelle hinter den Figuren.
import React from "react";
import { random } from "remotion";
import { at, Brush, Props } from "../../furniture";
import { Pt } from "../../puppet";
import { isSpace, spaceSet } from "../../space";

export const LIGHT: Record<string, string> = { blue: "#6d9fe6", yellow: "#f0b04a", green: "#52c98a", red: "#ff3a24", purple: "#a06bf0", pink: "#ff4f86", teal: "#3fc9c4", orange: "#ff8238", night: "#5f86e0", gray: "#a9bcd6" };
export const FLOOR = 1230, FEET = 1450;
const hex = (h: string) => { if (h.startsWith("rgb")) return h.match(/\d+/g)!.map(Number); let s = h.replace("#", ""); if (s.length === 3) s = [...s].map((c) => c + c).join(""); return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16)); };
export const mixc = (a: string, b: string, k: number) => { const p = hex(a), q = hex(b); return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * k)).join(",")})`; };
// Alles Leuchtende im Weltraum (Fenster, Bildschirme, Lampen) strahlt in der Lichtfarbe der Szene
const glowing = (L: string): Brush => {
  const f = (c: string) => { const [r, g, b] = hex(c), v = (r * 0.3 + g * 0.6 + b * 0.1) / 255; return v < 0.25 ? mixc(L, "#05070d", 0.3) : mixc(L, "#ffffff", v * 0.75); };
  const flat = dim(1);
  return { rect: (x, y, w, h, c, r) => flat.rect(x, y, w, h, f(c), r), poly: (p, c) => flat.poly(p, f(c)), ell: (x, y, rx, ry, c) => flat.ell(x, y, rx, ry, f(c)), line: (p, c, w) => flat.line(p, f(c), w), text: (x, y, s, v, c) => flat.text(x, y, s, v, f(c)) };
};
const str = (p: Pt[]) => p.map((q) => q.join(",")).join(" ");
/** Pinsel, der alles fast schwarz malt; k = wie viel Eigenfarbe übrig bleibt */
export const dim = (k: number, edge?: string): Brush => {
  const e = edge ? { stroke: edge, strokeWidth: 4, strokeLinejoin: "round" as const } : {}, f = (c: string) => mixc("#05070d", c, k);
  return {
    rect: (x, y, w, h, c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} fill={f(c)} {...e} />, poly: (p, c) => <polygon points={str(p)} fill={f(c)} {...e} />,
    ell: (x, y, rx, ry, c) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill={f(c)} {...e} />,
    line: (p, c, w = 9) => <polyline points={str(p)} fill="none" stroke={f(c)} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" />,
    text: (x, y, s, v, c) => <text x={x} y={y} fontSize={s} style={{ fontFamily: "var(--comic, Luckiest)" }} textAnchor="middle" fill={f(c)}>{v}</text>,
  };
};
// Unruhiges Licht: meist ruhig, manchmal kurzes Flackern
export const flicker = (t: number, seed: string) => { const w = Math.floor(t * 1.4), on = random(`${seed}${w}`) > 0.62, q = Math.floor(t * 15); return on ? 0.62 + 0.38 * random(`${seed}q${q}`) : 0.96 + 0.04 * Math.sin(t * 7); };

export const Place: React.FC<{ kind: string; bg: string; label?: string; t: number; SW: number; id: string; wall?: React.ReactNode }> = ({ kind, bg, label, t, SW, id, wall }) => {
  const L = LIGHT[bg] ?? LIGHT.blue, cx = SW / 2, b = dim(0.07), P = Props, wide = SW > 1400, far = Math.min(cx - 170, 1000), fl = flicker(t, id), out = kind === "outside";
  const K = "#04060b";
  const halo = (x: number, y: number, r: number, o = 0.8) => <circle cx={x} cy={y} r={r} fill={`url(#${id}g)`} opacity={o * fl} />;
  const spill = (x1: number, x2: number, y: number, s = 260) => <polygon points={`${x1},${y} ${x2},${y} ${x2 + s},1930 ${x1 - s},1930`} fill={`url(#${id}s)`} opacity={0.75 * fl} />;
  const pane = (x: number, y: number, w: number, h: number) => (<g>
    {halo(x + w / 2, y + h / 2, Math.max(w, h) * 1.05)}<rect x={x} y={y} width={w} height={h} fill={`url(#${id}p)`} opacity={fl} /></g>);
  const branch = (x: number, y: number, s: number) => <g transform={`translate(${x} ${y}) scale(${s}) rotate(${Math.sin(t * 0.8) * 1.4})`} stroke={K} fill="none" strokeLinecap="round"><path d="M0 0 C 10 -150 -20 -240 10 -400" strokeWidth={44} /><path d="M4 -220 C -60 -300 -120 -310 -170 -400 M-70 -310 L -90 -400 M6 -300 C 60 -380 130 -390 170 -480 M90 -390 L 80 -480 M10 -390 C 0 -470 -40 -500 -40 -580 M8 -400 C 30 -480 60 -500 70 -570" strokeWidth={16} /></g>;
  let back: React.ReactNode = null, frontal: React.ReactNode = null;
  switch (kind) {
    case "kitchen": back = <g>{pane(cx - 160, 330, 360, 520)}<path d={`M${cx - 170} 320 H ${cx + 210} V 344 H ${cx - 170} Z M${cx + 12} 330 h 18 V 850 h -18 Z M${cx - 160} 580 h 360 v 16 h -360 Z M${cx - 200} 848 h 440 v 30 h -440 Z`} fill={K} />
      {[-1, 0, 1, 2].map((i) => <g key={i} transform={`translate(${cx - 330 + i * 78 + (i > 0 ? 440 : 0)} 250) rotate(${Math.sin(t * 1.2 + i) * 3})`}><path d="M-3 0 h 6 v 70 h -6 Z" fill={K} /><path d={i % 2 ? "M-14 70 h 30 l -4 190 q -20 -60 -26 -190 Z" : "M-10 70 h 20 v 90 h 24 v 90 h -68 v -90 h 24 Z"} fill={K} /></g>)}
      {at(cx - 400, FLOOR + 10, P.counter(b, t), 1.05)}{at(cx + 440, FLOOR + 10, P.fridge(b), 1.2)}</g>; frontal = spill(cx - 160, cx + 200, FLOOR); break;
    case "office": back = <g>{pane(cx - 380, 300, 760, 560)}{[...Array(13)].map((_, i) => <rect key={i} x={cx - 390} y={300 + i * 44} width={780} height={21} fill={K} />)}{at(cx + 390, FLOOR + 10, P.desk(b, t), 1.05)}{at(cx - 440, FLOOR + 10, P.plant(b, t), 1.4)}</g>; frontal = spill(cx - 380, cx + 380, FLOOR); break;
    case "meeting": back = <g>{pane(cx - 420, 300, 840, 470)}<path d={`M${cx - 434} 286 h 868 v 498 h -868 Z M${cx - 420} 300 v 470 h 840 v -470 Z`} fillRule="evenodd" fill={K} />
      {[-400, -190, 190, 400].map((x, i) => <g key={i} transform={`translate(${cx + x} ${FLOOR + 30 + Math.sin(t * 1.1 + i) * 4})`} fill={K}><circle cy="-330" r="66" /><path d="M-100 0 C -100 -190 -60 -260 0 -262 C 60 -260 100 -190 100 0 Z" />{t % 5 > 3.2 && i % 2 === 0 && <g fill={L}><circle cx="-20" cy="-336" r="6" /><circle cx="20" cy="-336" r="6" /></g>}</g>)}{at(cx, FLOOR + 70, P.meeting(b, Math.min(SW - 20, 1300)))}</g>; frontal = spill(cx - 420, cx + 420, FLOOR + 90); break;
    case "door": { const open = Math.min(1, 0.25 + t * 0.55), w = 360 * open; back = <g>{pane(cx - 180, 330, w, FLOOR - 330)}<path d={`M${cx - 200} 306 h 400 V ${FLOOR} h -20 V 330 h -360 V ${FLOOR} h -20 Z`} fill={K} /><polygon points={`${cx - 180 + w},330 ${cx + 180},330 ${cx + 180},${FLOOR} ${cx - 180 + w},${FLOOR + 40 * (1 - open)}`} fill="#080b13" /><circle cx={cx - 160 + w} cy={800} r={11} fill={L} opacity={0.6} />
      {label ? <g><rect x={cx - 110} y={210} width={220} height={80} fill={K} stroke={L} strokeWidth={4} opacity={fl} /><text x={cx} y={270} fontSize={56} textAnchor="middle" fill={L} style={{ fontFamily: "var(--comic, Luckiest)" }} opacity={fl}>{label.slice(0, 4).toUpperCase()}</text></g> : null}</g>; frontal = spill(cx - 180, cx - 180 + w, FLOOR); break; }
    case "home": back = <g>{pane(cx - 170, 320, 380, 560)}<circle cx={cx + 90} cy={470} r={60} fill="#fff" opacity={0.92} />{branch(cx - 60, 900, 0.8)}
      <path d={`M${cx - 186} 304 h 412 v 24 h -412 Z M${cx + 12} 320 h 18 v 560 h -18 Z M${cx - 170} 588 h 380 v 16 h -380 Z M${cx - 200} 876 h 440 v 30 h -440 Z`} fill={K} />
      {[-1, 1].map((s) => <path key={s} d={`M${cx + 20 + s * 330} 280 C ${cx + 20 + s * (300 + Math.sin(t) * 10)} 560 ${cx + 20 + s * 340} 760 ${cx + 20 + s * (270 + Math.sin(t * 0.9) * 22)} 1010 L ${cx + 20 + s * 150} 1000 C ${cx + 20 + s * 210} 760 ${cx + 20 + s * 150} 560 ${cx + 20 + s * 190} 280 Z`} fill="#0a1020" />)}
      {at(cx - 400, FLOOR + 10, P.lamp(b), 1.3)}{at(cx + 340, FLOOR + 30, P.sofa(b), 1.05)}</g>; frontal = spill(cx - 170, cx + 210, FLOOR); break;
    case "outside": back = <g>{halo(cx + 60, 600, 760, 1)}<circle cx={cx + 60} cy={600} r={250} fill={mixc(L, "#ffffff", 0.72)} /><g fill={L} opacity={0.22}><circle cx={cx - 20} cy={540} r={46} /><circle cx={cx + 140} cy={660} r={64} /><circle cx={cx + 90} cy={470} r={26} /></g>
      <path d={`M0 ${FLOOR} V 1080 C ${SW * 0.2} 1000 ${SW * 0.35} 1090 ${SW * 0.55} 1040 C ${SW * 0.75} 990 ${SW * 0.9} 1070 ${SW} 1020 V ${FLOOR} Z`} fill="#0a1222" />
      {at(cx + 390, FLOOR + 20, P.house(b), 1.25)}<rect x={cx + 446} y={FLOOR - 390} width={64} height={90} fill={L} opacity={random(`${id}h${Math.floor(t * 9)}`) > 0.2 ? 0.95 : 0.4} />{branch(cx - 430, FLOOR + 40, 1.9)}{wide && branch(cx + far, FLOOR + 40, 2.1)}{wide && branch(cx - far, FLOOR + 40, 1.5)}
      <g fill={K}>{[...Array(Math.ceil(SW / 64))].map((_, i) => <path key={i} d={`M${i * 64 + 10} ${FLOOR + 70} v -150 l 12 -30 l 12 30 v 150 Z`} transform={`rotate(${(random(`z${i}`) - 0.5) * 10} ${i * 64 + 22} ${FLOOR})`} />)}<rect x={0} y={FLOOR - 40} width={SW} height={12} /></g></g>; break;
    case "party": back = <g>{halo(cx, 560, 700, 0.75)}<path d={`M0 270 Q ${cx} 470 ${SW} 270`} fill="none" stroke={K} strokeWidth={7} />{[...Array(Math.round(SW / 110))].map((_, i, a) => { const u = (i + 0.5) / a.length, x = u * SW, y = 270 + Math.sin(u * Math.PI) * 100 + 34, on = random(`${id}b${i}${Math.floor(t * 5)}`) > 0.25; return <g key={i}>{on && <circle cx={x} cy={y} r={70} fill={`url(#${id}g)`} opacity={0.8} />}<circle cx={x} cy={y} r={18} fill={on ? mixc(L, "#ffffff", 0.55) : "#10141f"} /></g>; })}
      {[-430, -300, 330, 470].map((x, i) => <React.Fragment key={i}>{at(cx + x, 900 + (i % 2) * 90 + Math.sin(t + i) * 16, P.balloon(b, "#999999", t + i), 1.15)}</React.Fragment>)}</g>; break;
    default: back = halo(cx, 760, 780, 0.9);
  }
  const defs = (
      <defs>
        <radialGradient id={`${id}g`}><stop offset="0" stopColor={L} stopOpacity={0.75} /><stop offset="0.45" stopColor={L} stopOpacity={0.25} /><stop offset="1" stopColor={L} stopOpacity={0} /></radialGradient>
        <radialGradient id={`${id}p`} cx="0.5" cy="0.4" r="0.85"><stop offset="0" stopColor={mixc(L, "#ffffff", 0.5)} /><stop offset="0.5" stopColor={L} /><stop offset="1" stopColor={mixc(L, "#05070d", 0.6)} /></radialGradient>
        <linearGradient id={`${id}s`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={L} stopOpacity={0.62} /><stop offset="1" stopColor={L} stopOpacity={0} /></linearGradient>
        <linearGradient id={`${id}w`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#05070d" /><stop offset="0.55" stopColor={mixc("#0c1424", L, 0.16)} /><stop offset="1" stopColor="#070a13" /></linearGradient>
        <radialGradient id={`${id}f`}><stop offset="0" stopColor={mixc(L, "#c9d6ea", 0.5)} stopOpacity={0.3} /><stop offset="1" stopColor={L} stopOpacity={0} /></radialGradient>
      </defs>
  );
  if (isSpace(kind)) return (
    <g>{defs}<g opacity={0.55 + 0.45 * fl}>{spaceSet(b, glowing(L), kind, { SW, floor: FLOOR, t, bg, label })}</g>{halo(cx, 640, 620, 0.5)}{wall}{!["planet", "space"].includes(kind) && spill(cx - 300, cx + 300, FLOOR)}</g>
  );
  return (
    <g>
      {defs}
      <rect width={SW} height={1920} fill={`url(#${id}w)`} />
      {!out && kind !== "none" && [...Array(Math.ceil(SW / 80))].map((_, i) => <rect key={i} x={i * 80} y={0} width={28} height={FLOOR} fill={L} opacity={0.035} />)}
      {wall}{back}
      <rect x={0} y={FLOOR} width={SW} height={760} fill={mixc("#05070c", L, out ? 0.05 : 0.09)} /><rect x={0} y={FLOOR - 5} width={SW} height={14} fill={K} />
      {!out && [...Array(9)].map((_, i) => <line key={i} x1={cx + (i - 4) * 150} y1={FLOOR + 8} x2={cx + (i - 4) * 390} y2={1930} stroke="#04060b" strokeWidth={6} />)}
      {frontal}
    </g>
  );
};
export const Fog: React.FC<{ t: number; SW: number; id: string; y: number; o?: number }> = ({ t, SW, id, y, o = 1 }) => (
  <g opacity={o}>{[0, 1, 2, 3].map((i) => <ellipse key={i} cx={((i * SW * 0.36 + t * (26 + i * 11)) % (SW * 1.5)) - SW * 0.25} cy={y + (i % 2) * 90 + Math.sin(t * 0.6 + i) * 16} rx={Math.max(480, SW * 0.4)} ry={130} fill={`url(#${id}f)`} />)}</g>
);
