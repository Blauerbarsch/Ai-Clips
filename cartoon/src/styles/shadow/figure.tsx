// Silhouetten: dieselbe Gelenkpuppe, ganz in Schwarz, mit Lichtkante in Figurenfarbe. Gefühle zeigen leuchtende Augen und Mund.
import React from "react";
import { Build, EXPR, Expr, hairKind, HELD, Look, Pose, Pt, Rig, solve } from "../../puppet";
import type { Brush } from "../../furniture";
import { crest, isAlien } from "../../space";
import { helmet, isViking } from "../../outfit";
import type { Staged } from "../../stage";

export const DARK = "#05070d";
// Die erste Figur ist ein Mensch, die zweite unnatürlich lang, die dritte klein und breit
const BUILDS: Build[] = [
  { torso: 240, arm: 134, fore: 128, thigh: 142, shin: 146, neck: 10, headR: 98, shoulder: 66, hip: 30 },
  { torso: 268, arm: 182, fore: 178, thigh: 176, shin: 182, neck: 26, headR: 88, shoulder: 74, hip: 28 },
  { torso: 200, arm: 112, fore: 106, thigh: 96, shin: 98, neck: 0, headR: 108, shoulder: 74, hip: 34 },
];
export const buildOf = (i: number) => BUILDS[Math.max(0, i) % 3];
const pts = (p: Pt[]) => p.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ");
const taper = (a: Pt, b: Pt, wa: number, wb: number, k: string) => {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l;
  return <g key={k}><polygon points={pts([[a[0] + nx * wa, a[1] + ny * wa], [b[0] + nx * wb, b[1] + ny * wb], [b[0] - nx * wb, b[1] - ny * wb], [a[0] - nx * wa, a[1] - ny * wa]])} /><circle cx={a[0]} cy={a[1]} r={wa} /><circle cx={b[0]} cy={b[1]} r={wb} /></g>;
};

// Pinsel für Silhouetten: Farbe kommt wie beim Rest der Figur von außen
const sil: Brush = {
  rect: (x, y, w, h, _c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} />, poly: (p) => <polygon points={pts(p)} />,
  ell: (x, y, rx, ry) => <ellipse cx={x} cy={y} rx={rx} ry={ry} />, text: () => <g />,
  line: (p, _c, w = 9) => <polyline points={pts(p)} fill="none" stroke="currentColor" strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" />,
};
const hair = (look: Look): React.ReactNode => {
  switch (hairKind(look.hair)) {
    case "long": return <path d="M-94 -30 C -112 -136 112 -136 94 -30 C 100 40 108 110 132 176 L 96 160 L 88 190 L 58 150 L -58 150 L -84 192 L -98 158 L -132 176 C -108 110 -100 40 -94 -30 Z" />;
    case "bob": return <path d="M-94 -30 C -114 -134 114 -134 94 -30 C 104 20 116 60 122 98 L 70 88 L -70 88 L -122 98 C -116 60 -104 20 -94 -30 Z" />;
    case "bun": return <g><circle cy="-122" r="38" /><path d="M-92 -10 C -104 -124 104 -124 92 -10 Z" /></g>;
    case "buns": return <g><circle cx="-78" cy="-96" r="38" /><circle cx="78" cy="-96" r="38" /><path d="M-92 -10 C -104 -124 104 -124 92 -10 Z" /></g>;
    case "curly": return <g>{[...Array(12)].map((_, i) => { const a = Math.PI * (0.94 + (i / 11) * 1.12); return <circle key={i} cx={Math.cos(a) * 92} cy={Math.sin(a) * 94 - 6} r="38" />; })}</g>;
    case "spiky": return <path d="M-92 0 L -128 -48 L -92 -56 L -112 -114 L -58 -92 L -40 -156 L -2 -104 L 40 -152 L 56 -94 L 110 -112 L 92 -54 L 126 -40 L 92 0 Z" />;
    case "mohawk": return <path d="M-30 -80 L -54 -140 L -18 -124 L -4 -176 L 18 -128 L 50 -158 L 34 -78 Z" />;
    case "beanie": return <g><path d="M-98 -34 C -112 -146 112 -146 98 -34 Z" /><circle cy="-126" r="22" /></g>;
    case "cap": return <path d="M-94 -36 C -108 -134 104 -136 96 -50 L 164 -34 C 140 -24 110 -26 90 -28 Z" />;
    case "hijab": return <path d="M-104 20 C -124 -138 124 -138 104 20 C 110 90 130 140 150 176 L -150 176 C -130 140 -110 90 -104 20 Z" />;
    case "rim": return <g><circle cx="-88" cy="-6" r="24" /><circle cx="88" cy="-6" r="24" /></g>;
    case "short": return <path d="M-92 4 L -106 -34 L -98 -78 L -78 -104 L -66 -98 L -40 -128 L -22 -112 L 6 -134 L 24 -112 L 52 -122 L 62 -100 L 88 -96 L 92 -66 L 108 -34 L 92 4 Z" />;
  }
  return null;
};

const hand = (el: Pt, ha: Pt, claw: number, k: string) => {
  const a = Math.atan2(ha[1] - el[1], ha[0] - el[0]);
  return <g key={k}><circle cx={ha[0]} cy={ha[1]} r={16} />{[-0.62, -0.2, 0.2, 0.62].map((d, i) => { const q = a + d, l = 34 + claw * 46, w = 6.5; return <polygon key={i} points={pts([[ha[0] - Math.sin(q) * w, ha[1] + Math.cos(q) * w], [ha[0] + Math.cos(q) * l, ha[1] + Math.sin(q) * l], [ha[0] + Math.sin(q) * w, ha[1] - Math.cos(q) * w]])} />; })}</g>;
};
const heldShape = (kind: string, r: Rig, main: Pt): React.ReactNode => {
  const m: Pt = [(r.haL[0] + r.haR[0]) / 2, (r.haL[1] + r.haR[1]) / 2], [x, y] = main;
  switch (kind) {
    case "paper": return <polygon points={pts([[m[0] - 62, m[1] - 96], [m[0] + 62, m[1] - 90], [m[0] + 58, m[1] + 60], [m[0] - 62, m[1] + 56]])} />;
    case "pad": return <path d={`M${m[0] - 70} ${m[1] - 26} h140 l14 66 l-40 0 l-18 -24 h-52 l-18 24 l-40 0 Z`} />;
    case "mug": return <g><path d={`M${x - 34} ${y - 78} h68 l-6 72 h-56 Z`} /><circle cx={x + 40} cy={y - 44} r="20" fill="none" stroke="currentColor" strokeWidth={9} /></g>;
    case "phone": return <rect x={x - 32} y={y - 108} width="64" height="118" rx="10" />;
    case "knife": return <path d={`M${x - 12} ${y + 20} L ${x - 14} ${y - 26} L ${x - 20} ${y - 168} Q ${x + 24} ${y - 120} ${x + 14} ${y - 26} L ${x + 12} ${y + 20} Z`} />;
    case "board": return <rect x={x - 54} y={y - 96} width="100" height="138" rx="6" />;
  }
  return null;
};

export const mainHand = (st: Staged, r: Rig) => (st.flip ? r.haL : r.haR);
export const poseOfShadow = (st: Staged, idx: number, pose: Pose = st.pose) => solve(pose, buildOf(idx), st.flip);

/** Umriss der ganzen Figur, Farbe kommt von außen (fill). claw 0..1 lässt Finger zu Krallen wachsen. */
export const Shape: React.FC<{ st: Staged; idx: number; claw: number; r: Rig; t?: number }> = ({ st, idx, claw, r, t = 0 }) => {
  const b = buildOf(idx), body = st.a.body, fit = st.cast.outfit, dress = fit === "dress" || fit === "doctor", suit = fit === "suit", hr = b.headR / 100, d = st.flip ? -1 : 1, walk = st.walking || st.pose.kL !== 0;
  const foot = (k: Pt, f: Pt, s: number, n: string) => <path key={n} d={`M${f[0] - s * 18} ${f[1] + 6} L ${f[0] - s * 14} ${f[1] - 22} L ${f[0] + s * 14} ${f[1] - 20} Q ${f[0] + s * 52} ${f[1] - 10} ${f[0] + s * 56} ${f[1] + 6} Z`} />;
  const H = HELD[body];
  return (
    <g>
      {taper(r.hiL, r.knL, 34, 22, "a")}{taper(r.knL, r.foL, 22, 14, "b")}{taper(r.hiR, r.knR, 34, 22, "c")}{taper(r.knR, r.foR, 22, 14, "d")}
      {foot(r.knL, r.foL, walk ? d : -1, "e")}{foot(r.knR, r.foR, walk ? d : 1, "f")}
      <g transform={`translate(${r.hip[0]} ${r.hip[1]}) rotate(${r.lean})`}>
        <path d={dress ? `M${-b.shoulder - 16} ${-b.torso + 14} Q 0 ${-b.torso - 22} ${b.shoulder + 16} ${-b.torso + 14} C 66 -140 50 -100 62 -40 L 128 118 L 88 104 L 40 124 L 0 106 L -42 126 L -88 104 L -128 118 L -62 -40 C -50 -100 -66 -140 ${-b.shoulder - 16} ${-b.torso + 14} Z`
          : `M${-b.shoulder - 20} ${-b.torso + 20} Q -34 ${-b.torso - 8} 0 ${-b.torso - 14} Q 34 ${-b.torso - 8} ${b.shoulder + 20} ${-b.torso + 20} C ${b.shoulder + 14} -130 54 -90 ${suit ? 84 : 62} ${suit ? 56 : 26} Q 0 ${suit ? 66 : 40} ${suit ? -84 : -62} ${suit ? 56 : 26} C -54 -90 ${-b.shoulder - 14} -130 ${-b.shoulder - 20} ${-b.torso + 20} Z`} />
        <rect x={-22} y={-b.torso - b.neck - 40} width={44} height={b.neck + 60} />
      </g>
      {taper(r.shL, r.elL, 25, 17, "g")}{taper(r.elL, r.haL, 17, 11, "h")}{taper(r.shR, r.elR, 25, 17, "i")}{taper(r.elR, r.haR, 17, 11, "j")}
      {hand(r.elL, r.haL, claw, "k")}{hand(r.elR, r.haR, claw, "l")}
      <g transform={`translate(${r.head[0]} ${r.head[1]}) rotate(${r.headRot}) scale(${hr})`}>
        <path d="M0 -100 C 62 -100 92 -58 90 -6 C 88 52 48 102 0 104 C -48 102 -88 52 -90 -6 C -92 -58 -62 -100 0 -100 Z" />{isAlien(st.cast.species) ? crest(sil, st.cast.species, t, true) : hair(st.cast)}{isViking(st.cast.species) && helmet(sil)}{st.cast.species === "robot" && <rect x="-96" y="-98" width="192" height="196" rx="22" />}{st.cast.dome && <circle cy={-14} r={150} fill="none" stroke="currentColor" strokeWidth={13} />}
        {st.cast.facialHair && !isAlien(st.cast.species) && !["None", "MoustacheThin"].includes(st.cast.facialHair) && <path d="M-60 60 L -30 134 L 0 150 L 30 134 L 60 60 Z" />}
      </g>
      {H && heldShape(H, r, mainHand(st, r))}
    </g>
  );
};

// Gesichter wie bei einer Laterne ausgeschnitten: nur Licht in der Farbe des Raums, kantige Formen, keine Pupillen und keine Lippen.
const eyeCut = (ex: Expr, s: number): Pt[] => {
  const w = ex.eye === "wide" ? 27 : 22, h = ex.eye === "wide" ? 25 : ex.eye === "half" ? 9 : ex.eye === "squint" ? 5.5 : ex.eye === "dot" ? 7 : 16;
  const tilt = Math.max(-1, Math.min(1, ex.brow / 26)) * (ex.eye === "wide" ? 17 : 13);   // < 0: innen tief = böse, > 0: innen hoch = ängstlich
  // innen, oben, außen, unten
  return [[-w * s, -tilt * 0.9], [-w * 0.2 * s, -h - tilt * 0.35], [w * 0.62 * s, -h * 0.72 + tilt * 0.5], [w * s, tilt * 0.9], [w * 0.3 * s, h * 0.8 + tilt * 0.3], [-w * 0.5 * s, h * 0.62 - tilt * 0.3]];
};
const teeth = (w: number, top: number, low: number, n: number): Pt[] => {
  const up: Pt[] = [], down: Pt[] = [];
  for (let i = 0; i <= n * 2; i++) { const u = (i / (n * 2)) * 2 - 1, e = 1 - u * u; up.push([u * w, -10 * (1 - e) + (i % 2 ? top : 0) + e * 6]); down.push([u * w * 0.96, -8 * (1 - e) + low * e - (i % 2 ? 0 : top * 0.8 * e)]); }
  return [...up, ...down.reverse()];
};
const mouthCut = (ex: Expr, o: number, t: number): Pt[] => {
  switch (ex.mouth) {
    case "grin": return teeth(48, 9, 24 + o * 16, 4);
    case "laugh": return teeth(54, 10, 36 + Math.abs(Math.sin(t * 15)) * 18, 4);
    case "fangs": return teeth(64, 18, 48, 5);
    case "grit": return teeth(44, 12, 21, 6);
    case "wail": { const h = 34 + Math.max(o * 22, Math.abs(Math.sin(t * 11)) * 16); return [[-12, -10], [8, -13], [20, 4], [25, h], [6, h - 9], [-9, h + 3], [-27, h - 5], [-19, 6]]; }
    case "o": return [[-8, -12], [9, -11], [16, 10], [8, 30 + o * 10], [-9, 28 + o * 10], [-16, 8]];
  }
  if (o > 0.12) { const h = 6 + o * 26; return [[-24, -2], [-6, -5], [10, -2], [25, -5], [16, h], [0, h - 3], [-15, h + 1]]; }
  switch (ex.mouth) {   // geschlossener Mund: schmaler Riss
    case "smile": return [[-30, -6], [-12, 6], [10, 7], [31, -7], [12, 12], [-12, 11]];
    case "smirk": return [[-22, 6], [6, 6], [33, -10], [10, 12], [-10, 11]];
    case "frown": return [[-27, 15], [-8, 1], [9, 1], [28, 14], [8, 6], [-8, 7]];
    case "wavy": return [[-30, 4], [-15, -3], [0, 5], [15, -3], [30, 4], [15, 3], [0, 11], [-15, 3]];
    case "chew": return [[-14, 2], [0, 6 + Math.sin(t * 16) * 4], [15, 1], [0, 13 + Math.sin(t * 16) * 4]];
  }
  return [[-24, 4], [0, 2], [24, 4], [0, 8]];
};

/** Leuchtendes Gesicht. col = Lichtfarbe, bei Wut rot */
export const Glow: React.FC<{ st: Staged; idx: number; r: Rig; t: number; col: string; id: string }> = ({ st, idx, r, t, col, id }) => {
  const ex = EXPR[st.face] ?? EXPR.Calm, hr = buildOf(idx).headR / 100, evil = ex.mouth === "fangs" || ex.brow <= -28, c = evil ? "#ff3a2a" : col;
  const thin = (p: Pt[]) => <polyline points={pts(p)} fill="none" stroke={c} strokeWidth={7} strokeLinecap="square" strokeLinejoin="miter" />;
  const eye = (s: number) => {
    const x = s * 34;
    let el: React.ReactNode;
    if (st.blink || ex.eye === "closed") el = thin([[-17, -2], [0, 5], [17, -2]]);
    else if (ex.eye === "happy") el = thin([[-18, 8], [0, -11], [18, 8]]);
    else if (ex.eye === "tight") el = thin([[s * 17, -14], [-s * 13, 0], [s * 17, 14]]);
    else if (ex.eye === "love") el = <polygon points="0,20 -24,-2 -20,-18 -9,-20 0,-9 9,-20 20,-18 24,-2" fill="#ff4a7a" />;
    else el = <polygon points={pts(eyeCut(ex, s))} fill={c} />;
    return <g transform={`translate(${x} -10)`}>{el}</g>;
  };
  const third = st.cast.species === "alien_horned" && <ellipse cx="0" cy="-64" rx="13" ry={st.blink ? 3 : 13} fill={c} />;
  const face = <g>{third}{eye(-1)}{eye(1)}<g transform="translate(0 42)"><polygon points={pts(mouthCut(ex, st.open, t))} fill={c} /></g></g>;
  return (
    <g transform={`translate(${r.head[0]} ${r.head[1]}) rotate(${r.headRot}) scale(${hr * (1 + st.pop * 0.12)}) translate(${st.look[0] * 17} ${st.look[1] * 8})`}>
      <radialGradient id={`${id}h`}><stop offset="0" stopColor={c} stopOpacity={0.3} /><stop offset="1" stopColor={c} stopOpacity={0} /></radialGradient>
      <ellipse cx="0" cy="6" rx="84" ry="80" fill={`url(#${id}h)`} />
      {face}
      {/^Glass/.test(st.cast.accessory ?? "") && <g fill="none" stroke={c} strokeWidth={4} opacity={0.5}><circle cx="-35" cy="-10" r="31" /><circle cx="35" cy="-10" r="31" /><path d="M-4 -12 H 4" /></g>}
    </g>
  );
};
