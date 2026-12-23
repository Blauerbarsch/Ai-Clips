// Die Früchte: Umriss, Farben, Muster. Mitte der Frucht = (0,0), etwa 460 breit und 650 hoch, Boden der Frucht bei y = 325.
import React from "react";
import type { Shell } from "../../body";
import { INK } from "../../kit";

export type Fruit = Shell;
const L = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const leaf = (d: string, fill = "#4caf50", key?: number) => <path key={key} d={d} fill={fill} {...L} />;
const stem = (d: string, c = "#7a5230") => <g><path d={d} fill="none" {...L} strokeWidth={34} /><path d={d} fill="none" {...L} stroke={c} strokeWidth={16} /></g>;
const shade = (d: string, c = "#000", o = 0.12) => <path d={d} fill={c} opacity={o} />;
const shine = (d: string) => <path d={d} fill="none" stroke="#fff" strokeWidth={18} strokeLinecap="round" opacity={0.55} />;
const dots = (pts: number[][], fill: string, rx = 6, ry = 6) => pts.map(([x, y], i) => <ellipse key={i} cx={x} cy={y} rx={rx} ry={ry} fill={fill} />);

const GRAPES = [[-120, -170], [0, -205], [120, -170], [-175, -65], [175, -65], [-165, 50], [165, 50], [-115, 150], [115, 150], [0, 190], [-60, 250], [60, 250], [0, 275], [0, 90], [-90, 60], [90, 60]];
const disc = (x: number, y: number, r: number) => `M${x - r} ${y} a${r} ${r} 0 1 0 ${2 * r} 0 a${r} ${r} 0 1 0 ${-2 * r} 0Z`;

export const FRUITS: Record<string, Fruit> = {
  erdbeere: {
    d: "M0 -245 C150 -290 250 -190 232 -40 C214 150 130 316 0 325 C-130 316 -214 150 -232 -40 C-250 -190 -150 -290 0 -245Z",
    fill: "#f0384a", limb: "#f0384a", lid: "#d62839", blush: "#ff9aa2", faceY: -65, top: [0, -262], topW: 230, side: 178,
    skin: <>
      {shade("M232 -40 C214 130 96 300 0 325 C120 220 170 60 150 -240 L260 -240Z")}
      {dots([[-190, -120], [-198, -10], [-172, 90], [190, -120], [198, -10], [172, 90], [-90, -190], [0, -170], [90, -190], [-60, 170], [60, 170], [0, 115], [-110, 145], [110, 145], [0, 230]], "#ffd76a", 7, 11)}
      {shine("M-196 -150 Q-170 -205 -120 -218")}
    </>,
    front: <>{leaf("M0 -232 C-40 -150 -96 -190 -92 -226 C-150 -170 -220 -200 -226 -236 C-160 -246 -110 -290 0 -286 C110 -290 160 -246 226 -236 C220 -200 150 -170 92 -226 C96 -190 40 -150 0 -232Z")}{stem("M0 -286 Q6 -330 34 -346", "#6fbf4b")}</>,
  },
  banane: {
    d: "M62 -332 C98 -342 122 -318 116 -280 C196 -170 226 60 168 200 C120 316 -10 345 -96 316 C-134 300 -128 268 -96 258 C-206 190 -206 -40 -128 -160 C-70 -236 28 -262 50 -312Z",
    fill: "#ffd93b", limb: "#ffd93b", lid: "#f2c01f", blush: "#ffab5e", faceY: -70, top: [40, -262], topW: 170, side: 172,
    skin: <>
      {shade("M116 -280 C196 -170 226 60 168 200 C120 316 -10 345 -96 316 C60 290 140 120 90 -290Z", "#c98a00", 0.28)}
      <path d="M50 -350 H140 V-286 Q90 -270 44 -296Z M-140 250 Q-70 262 -72 340 H-150Z" fill="#6b4a26" />
      {dots([[-140, 40], [-128, 130], [150, -60], [166, 70], [110, 210], [-96, -150]], "#a8771d", 7, 10)}
      {shine("M-160 -20 Q-158 -100 -112 -150")}
    </>,
  },
  avocado: {
    d: "M0 -325 C98 -325 132 -215 172 -80 C230 110 170 325 0 325 C-170 325 -230 110 -172 -80 C-132 -215 -98 -325 0 -325Z",
    fill: "#3f7a3a", limb: "#4d8f45", lid: "#c3dc72", blush: "#ffab8a", faceY: -80, top: [0, -315], topW: 180, side: 196,
    skin: <><path d="M0 -278 C72 -278 98 -190 134 -70 C180 90 136 282 0 282 C-136 282 -180 90 -134 -70 C-98 -190 -72 -278 0 -278Z" fill="#e4f39a" stroke="#a9cc55" strokeWidth={14} />{shine("M-94 -140 Q-72 -220 -34 -246")}</>,
  },
  zitrone: {
    d: "M0 -300 C34 -300 46 -272 80 -256 C200 -206 246 -60 226 60 C204 204 110 270 46 292 C24 330 -24 330 -46 292 C-110 270 -204 204 -226 60 C-246 -60 -200 -206 -80 -256 C-46 -272 -34 -300 0 -300Z",
    fill: "#ffe63b", limb: "#ffe63b", lid: "#f2d022", blush: "#ffb86b", faceY: -60, top: [0, -290], topW: 150, side: 214,
    skin: <>{shade("M226 60 C204 204 110 270 46 292 C24 330 -24 330 -46 292 C120 240 190 90 150 -230 L260 -200Z", "#c99700", 0.25)}{dots([[-180, -90], [-196, 10], [-176, 110], [180, -90], [196, 20], [170, 130], [-110, -200], [110, -196], [0, -230], [-120, 190], [124, 196]], "#dbb512", 6, 6)}{shine("M-190 -110 Q-158 -180 -104 -206")}</>,
    front: leaf("M10 -292 C40 -350 120 -352 146 -322 C110 -280 50 -276 10 -292Z"),
  },
  orange: {
    d: "M0 -235 C160 -235 252 -110 252 40 C252 200 140 325 0 325 C-140 325 -252 200 -252 40 C-252 -110 -160 -235 0 -235Z",
    fill: "#ff9a1f", limb: "#ff9a1f", lid: "#f08410", blush: "#ff6f4a", faceY: -35, top: [0, -232], topW: 200, side: 240,
    skin: <>{shade("M252 40 C252 200 140 325 0 325 C150 260 200 60 140 -230 H270Z", "#b34a00", 0.2)}{dots([[-200, -60], [-218, 40], [-200, 140], [200, -60], [218, 40], [196, 150], [-120, -160], [0, -190], [120, -160], [-130, 230], [130, 230]], "#e07a08", 6, 6)}{shine("M-206 -50 Q-180 -140 -110 -178")}</>,
    front: <>{leaf("M6 -236 C40 -310 130 -306 154 -268 C112 -224 50 -220 6 -236Z")}{stem("M0 -234 Q-6 -268 -22 -288", "#5f8f3a")}</>,
  },
  birne: {
    d: "M0 -300 C96 -300 116 -212 132 -120 C150 -30 244 30 240 156 C236 282 124 325 0 325 C-124 325 -236 282 -240 156 C-244 30 -150 -30 -132 -120 C-116 -212 -96 -300 0 -300Z",
    fill: "#b6d94c", limb: "#b6d94c", lid: "#98bd34", blush: "#ff9d7a", faceY: -55, top: [0, -290], topW: 170, side: 224,
    skin: <>{shade("M132 -120 C150 -30 244 30 240 156 C236 282 124 325 0 325 C130 270 170 130 90 -10 C60 -100 90 -240 20 -300 H160Z", "#4a7a00", 0.2)}{dots([[-150, 90], [-190, 170], [-120, 220], [150, 100], [190, 180], [110, 240], [0, -210], [-60, -180]], "#8fb02e", 6, 6)}{shine("M-104 -170 Q-94 -240 -52 -264")}</>,
    front: <>{stem("M0 -292 Q4 -330 26 -350")}{leaf("M14 -318 C50 -366 120 -354 136 -322 C98 -292 48 -296 14 -318Z")}</>,
  },
  traube: {
    d: [...GRAPES.map(([x, y]) => disc(x, y, 78)), disc(0, 0, 150)].join(" "),
    fill: "#8e44c9", limb: "#8e44c9", lid: "#7533ab", brow: "#3b1259", blush: "#ff8fd0", faceY: -50, top: [0, -268], topW: 210, side: 206,
    skin: <>
      {GRAPES.map(([x, y], i) => <g key={i}><circle cx={x} cy={y} r={78} fill={i % 2 ? "#9b52d6" : "#8540bf"} stroke={INK} strokeWidth={6} /><path d={`M${x - 46} ${y - 18} Q${x - 38} ${y - 46} ${x - 12} ${y - 52}`} fill="none" stroke="#fff" strokeWidth={9} strokeLinecap="round" opacity={0.45} /></g>)}
      <ellipse cx={0} cy={0} rx={176} ry={158} fill="#9b52d6" />
    </>,
    front: <>{stem("M0 -270 Q0 -318 22 -340")}{leaf("M8 -282 C20 -340 70 -352 92 -326 C130 -340 158 -306 140 -280 C110 -256 50 -256 8 -282Z")}</>,
  },
  pfirsich: {
    d: "M0 -215 C70 -262 252 -226 252 10 C252 190 130 312 0 325 C-130 312 -252 190 -252 10 C-252 -226 -70 -262 0 -215Z",
    fill: "#ffb07c", limb: "#ffb07c", lid: "#ff9767", blush: "#ff5f6d", faceY: -40, top: [0, -226], topW: 210, side: 236,
    skin: <><ellipse cx={-150} cy={60} rx={170} ry={210} fill="#ff7f6b" opacity={0.45} /><ellipse cx={210} cy={120} rx={130} ry={200} fill="#ff6f61" opacity={0.45} /><path d="M0 -215 Q34 -160 14 -120" fill="none" {...L} strokeWidth={8} />{shine("M-204 -80 Q-176 -160 -110 -186")}</>,
    front: <>{leaf("M4 -222 C40 -304 136 -300 158 -258 C112 -212 50 -204 4 -222Z")}{leaf("M-4 -222 C-34 -286 -112 -286 -132 -254 C-96 -214 -44 -208 -4 -222Z", "#66bb6a")}</>,
  },
  melone: {
    d: "M0 -250 C160 -250 246 -120 246 36 C246 196 150 325 0 325 C-150 325 -246 196 -246 36 C-246 -120 -160 -250 0 -250Z",
    fill: "#58b34c", limb: "#58b34c", lid: "#3f9440", blush: "#ff8f8f", faceY: -45, top: [0, -246], topW: 200, side: 234,
    skin: <>
      {[-190, -96, 0, 96, 190].map((x, i) => <path key={i} d={`M${x * 0.35} -260 C${x * 1.15 - 22} -150 ${x * 1.25 + 26} -60 ${x * 1.25 - 10} 40 C${x * 1.2 + 24} 140 ${x - 20} 240 ${x * 0.3} 330`} fill="none" stroke="#1f6b35" strokeWidth={30} strokeLinejoin="round" />)}
      <ellipse cx={0} cy={10} rx={158} ry={150} fill="#7ccb62" />{shine("M-206 -50 Q-180 -146 -116 -184")}
    </>,
    front: stem("M0 -248 Q-4 -290 26 -300 Q56 -306 50 -280", "#5f8f3a"),
  },
  ananas: {
    d: "M0 -190 C140 -190 212 -110 212 60 C212 236 130 325 0 325 C-130 325 -212 236 -212 60 C-212 -110 -140 -190 0 -190Z",
    fill: "#ffc02e", limb: "#ffc02e", lid: "#e8a312", blush: "#ff8f5e", faceY: -20, top: [0, -188], topW: 180, side: 206,
    back: <>{[[-150, -290], [150, -290], [-86, -350], [86, -350], [0, -375]].map(([x, y], i) => leaf(`M${x * 0.25 - 44} -160 Q${x * 0.6 - 34} ${y * 0.75} ${x} ${y} Q${x * 0.75 + 44} ${y * 0.7} ${x * 0.25 + 44} -160Z`, i % 2 ? "#3f9b46" : "#57b957", i))}</>,
    skin: <>
      {[-4, -3, -2, -1, 0, 1, 2, 3, 4].map((i) => <path key={i} d={`M${i * 90 - 300} -200 L${i * 90 + 300} 340 M${i * 90 + 300} -200 L${i * 90 - 300} 340`} stroke="#d98b12" strokeWidth={8} fill="none" />)}
      <ellipse cx={0} cy={24} rx={160} ry={140} fill="#ffcf57" />{shine("M-178 -30 Q-160 -110 -104 -146")}
    </>,
  },
};

// Feste Besetzungen: gut unterscheidbare Farben. Welche dran ist, hängt an den Figuren der Story.
const CASTS = [["erdbeere", "banane", "avocado"], ["avocado", "orange", "zitrone"], ["traube", "zitrone", "birne"], ["banane", "erdbeere", "ananas"],
  ["pfirsich", "birne", "traube"], ["melone", "banane", "erdbeere"], ["ananas", "traube", "pfirsich"], ["orange", "avocado", "melone"]];
export const fruitFor = (cast: Record<string, { hair: string; color: string }>, index: number): Fruit => {
  let h = 7;
  for (const c of Object.values(cast)) for (const ch of c.hair + c.color) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const first = CASTS[h % CASTS.length];
  const all = [...first, ...Object.keys(FRUITS).filter((k) => !first.includes(k))];
  return FRUITS[all[Math.max(0, index) % all.length]];
};

// Weltraum-Obst: Sternfrucht, Rambutan, Drachenfrucht, Hornmelone und für Roboter eine Konservendose
const spikes = (n: number, rx: number, ry: number, out: number, w: number, c: string, cy = 0) => Array.from({ length: n }, (_, i) => {
  const a = (i / n) * Math.PI * 2, x = Math.cos(a) * rx, y = cy + Math.sin(a) * ry, nx = Math.cos(a), ny = Math.sin(a);
  return <path key={i} d={`M${x - ny * w} ${y + nx * w} Q${x + nx * out * 0.5} ${y + ny * out * 0.5} ${x + nx * out} ${y + ny * out + 16} Q${x + nx * out * 0.6 + ny * w} ${y + ny * out * 0.6 - nx * w} ${x + ny * w} ${y - nx * w}Z`} fill={c} {...L} />;
});
const ALIEN: Record<string, Fruit> = {
  alien_green: {
    d: "M0 -335 C44 -300 74 -210 92 -156 C160 -160 250 -150 262 -112 C268 -70 200 0 168 40 C196 110 220 230 186 262 C146 290 60 250 0 236 C-60 250 -146 290 -186 262 C-220 230 -196 110 -168 40 C-200 0 -268 -70 -262 -112 C-250 -150 -160 -160 -92 -156 C-74 -210 -44 -300 0 -335Z",
    fill: "#f6d743", limb: "#e6c02c", lid: "#dcb822", blush: "#ffa95e", faceY: -70, top: [0, -300], topW: 130, side: 164,
    skin: <><path d="M0 -330 V-190 M255 -108 L150 -60 M-255 -108 L-150 -60 M180 255 L120 150 M-180 255 L-120 150" fill="none" stroke="#7fae2e" strokeWidth={15} strokeLinecap="round" />{shine("M-34 -240 Q-46 -200 -70 -170")}</>,
  },
  alien_squid: {
    d: "M0 -265 C170 -265 226 -130 222 20 C216 190 130 325 0 325 C-130 325 -216 190 -222 20 C-226 -130 -170 -265 0 -265Z",
    fill: "#e2364f", limb: "#e2364f", lid: "#bd2440", blush: "#ff9fb0", faceY: -60, top: [0, -262], topW: 210, side: 188,
    back: <>{spikes(26, 206, 270, 84, 17, "#7ccf5a", 20)}</>,
    skin: <>{dots([[-150, -120], [-60, -200], [70, -205], [150, -110], [-180, 20], [180, 30]], "#ff7f8f", 9, 9)}{shine("M-170 -110 Q-140 -190 -90 -218")}</>,
  },
  alien_lizard: {
    d: "M0 -270 C160 -280 230 -150 226 10 C222 190 140 325 0 325 C-140 325 -222 190 -226 10 C-230 -150 -160 -280 0 -270Z",
    fill: "#ff4f9a", limb: "#ff4f9a", lid: "#d92f7a", blush: "#ffc0da", faceY: -62, top: [0, -266], topW: 200, side: 190,
    back: <>{[-1, 1].flatMap((s) => [[-190, -150, -300, -210], [-222, -10, -330, -40], [-60, -250, -120, -384]].map(([x, y, a, b], i) => <path key={`${s}${i}`} transform={`scale(${s} 1)`} d={`M${x} ${y - 40} L${a} ${b} L${x + 30} ${y + 50}Z`} fill="#7ed957" {...L} />))}<path d="M-46 -240 L0 -400 L46 -240Z" fill="#7ed957" {...L} /></>,
    skin: <>{[[-150, -170], [150, -170], [-176, 40], [176, 40], [0, -215]].map(([x, y], i) => <path key={i} d={`M${x - 32} ${y + 14} Q${x} ${y - 44} ${x + 32} ${y + 14}`} fill="none" stroke="#7ed957" strokeWidth={14} strokeLinecap="round" />)}{shine("M-186 -90 Q-160 -170 -110 -205")}</>,
  },
  alien_horned: {
    d: "M0 -262 C170 -262 232 -130 228 26 C222 196 140 325 0 325 C-140 325 -222 196 -228 26 C-232 -130 -170 -262 0 -262Z",
    fill: "#ff9a2e", limb: "#ff9a2e", lid: "#e07c12", blush: "#ffd08a", faceY: -48, top: [0, -258], topW: 200, side: 190,
    back: <>{spikes(13, 212, 272, 62, 26, "#ff9a2e", 20)}</>,
    skin: <>{[[-130, -160], [130, -160], [-184, 10], [184, 10]].map(([x, y], i) => <path key={i} d={`M${x - 24} ${y + 14} L${x} ${y - 30} L${x + 24} ${y + 14}`} fill="none" stroke="#c96508" strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />)}</>,
    front: <g transform="translate(0 -204)"><circle r={36} fill="#fff" {...L} /><circle cx={4} cy={3} r={15} fill={INK} /></g>,
  },
  robot: {
    d: "M-190 -262 C-190 -300 190 -300 190 -262 V276 C190 322 -190 322 -190 276Z",
    fill: "#cbd5df", limb: "#9fb0bf", lid: "#aebccb", blush: "#ff9aa2", faceY: -62, top: [0, -280], topW: 220, side: 178,
    back: <><path d="M0 -270 V-372" {...L} strokeWidth={22} /><circle cy={-384} r={26} fill="#ff5a5f" {...L} /></>,
    skin: <><rect x={-200} y={-196} width={400} height={236} fill="#fff4d6" {...L} strokeWidth={8} /><path d="M-200 74 H200 M-200 98 H200" stroke="#94a5b5" strokeWidth={10} />{shade("M130 -300 H200 V330 H130Z")}</>,
    front: <><ellipse cy={-268} rx={188} ry={34} fill="#e8eef4" {...L} /><ellipse cx={10} cy={-276} rx={46} ry={15} fill="#cbd5df" {...L} strokeWidth={8} /></>,
  },
};
export const alienFruit = (species?: string): Fruit | undefined => (species ? ALIEN[species] : undefined);
