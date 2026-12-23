// Die eigenen Hände im Vordergrund. Nullpunkt = Handgelenk, Finger zeigen nach oben. Gezeichnet ist die linke Hand, die rechte ist gespiegelt.
import React from "react";
import { L, O, Person } from "./person";

export type Shape = "open" | "fist" | "point" | "thumb" | "relax";
// je Finger: Ansatz x, Ansatz y, Winkel, Länge (kleiner Finger zuerst); Daumen zuletzt
const SHAPES: Record<Shape, number[][]> = {
  open: [[-74, -176, -22, 122], [-30, -200, -8, 160], [18, -204, 5, 168], [64, -188, 17, 146], [84, -70, 58, 128]],
  relax: [[-72, -176, -4, 86], [-28, -198, 2, 118], [18, -202, 8, 124], [62, -188, 13, 108], [82, -76, 36, 112]],
  point: [[-70, -166, 0, 14], [-26, -186, 0, 18], [20, -192, 0, 20], [64, -186, 4, 196], [70, -96, -30, 84]],
  fist: [[-70, -166, 0, 16], [-26, -186, 0, 20], [20, -190, 0, 20], [64, -176, 0, 16], [64, -92, -56, 96]],
  thumb: [[-70, -166, 0, 14], [-26, -186, 0, 16], [20, -190, 0, 16], [62, -178, 0, 12], [66, -110, 16, 190]],
};
const PALM = "M-98 -40 C-112 -120 -108 -196 -72 -204 Q0 -232 68 -210 C104 -196 108 -120 96 -60 C92 -10 70 20 62 40 H-62 C-70 10 -92 0 -98 -40Z";

export const Hand: React.FC<{ p: Person; shape: Shape; x: number; y: number; rot?: number; s?: number; right?: boolean; sleeve?: string }> = ({ p, shape, x, y, rot = 0, s = 1.1, right, sleeve }) => {
  const fingers = SHAPES[shape], curled = shape === "fist" || shape === "point" || shape === "thumb";
  const finger = ([fx, fy, a, len]: number[], i: number, w = 48) => (
    <g key={i} transform={`translate(${fx} ${fy}) rotate(${a})`}>
      <path d={`M0 30 V${-len}`} {...L} strokeWidth={w + 24} /><path d={`M0 30 V${-len}`} {...L} stroke={p.skin} strokeWidth={w} />
      {len > 80 && <path d={`M-13 ${-len - 2} q13 -18 26 0 v18 q-13 9 -26 0Z`} fill="#fff" fillOpacity={0.55} stroke={O} strokeWidth={5} strokeLinejoin="round" />}
      {len > 100 && <path d={`M-10 ${-len * 0.45} q10 -7 20 0`} fill="none" {...L} strokeWidth={5} />}
    </g>
  );
  const thumbFront = curled && shape !== "thumb";
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${right ? -s : s} ${s})`}>
      <path d="M-62 10 C-74 160 -92 300 -110 620 H110 C92 300 74 160 62 10Z" fill={p.skin} {...L} />
      {!thumbFront && finger(fingers[4], 4, 54)}
      <path d={PALM} fill={p.skin} {...L} />
      {fingers.slice(0, 4).map((q, i) => finger(q, i))}
      <path d={PALM} fill={p.skin} transform="translate(0 -6) scale(.93 .9)" />
      {!thumbFront && <path d="M58 -40 L80 -90" {...L} stroke={p.skin} strokeWidth={48} />}
      {[-66, -24, 20, 62].map((k, i) => <path key={k} d={`M${k - 12} ${-158 - [0, 14, 16, 6][i]} q12 -10 24 0`} fill="none" {...L} strokeWidth={6} />)}
      {thumbFront && finger(fingers[4], 4, 50)}
      <path d="M-106 130 Q0 164 106 130 L142 640 H-142Z" fill={sleeve ?? p.color} {...L} /><path d="M-110 184 Q0 218 110 184" fill="none" {...L} strokeWidth={8} />
    </g>
  );
};

// Hand, die etwas hält: Arm dahinter, Finger rechts um den Rand, Daumen links darüber. w/h = Größe des Gegenstands
export const Grip: React.FC<{ p: Person; x: number; y: number; w: number; h: number; rot?: number; right?: boolean; at?: number; children: React.ReactNode }> = ({ p, x, y, w, h, rot = 0, right, at = 0.25, children }) => {
  const k = right ? 1 : -1, r = (w / 2) * k, cy = h * at;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot})`}>
      <g transform={`translate(${r * 0.55} ${cy + 60})`}>
        <path d={`M${-k * 90} -120 C${k * 40} -170 ${k * 170} -100 ${k * 170} 40 C${k * 175} 160 ${k * 230} 400 ${k * 330} 900 H${k * 20} C${-k * 20} 500 ${-k * 60} 200 ${-k * 90} 120Z`} fill={p.skin} {...L} />
        <path d={`M${k * 196} 290 Q${k * 80} 350 ${-k * 74} 300 L${-k * 60} 960 H${k * 400}Z`} fill={p.color} {...L} />
      </g>
      {children}
      {[-96, -34, 28, 88].map((o, i) => {
        const d = `M${r + k * 34} ${cy + o + 10} Q${r} ${cy + o - 6} ${r - k * (46 - Math.abs(i - 1.5) * 8)} ${cy + o}`;
        return <g key={o} fill="none"><path d={d} {...L} strokeWidth={64} /><path d={d} {...L} stroke={p.skin} strokeWidth={41} /></g>;
      })}
    </g>
  );
};
