// Gesichter für die Gelenkpuppen (rig.ts), gezeichnet um den Kopfmittelpunkt mit Kopfradius 100.
import React from "react";
import { Expr } from "./puppet";

export type FaceSkin = {
  ink: string; white: string; lid: string; dark: string; tongue: string; sw: number; brow: string; browW: number;
  blush: string; eyeR: number; eyeX: number; eyeY: number; mouthY: number; outline: boolean;
};

const Eye: React.FC<{ ex: Expr; s: number; look: [number, number]; blink: boolean; k: FaceSkin; id: string }> = ({ ex, s, look, blink, k, id }) => {
  const x = s * k.eyeX, y = k.eyeY;
  const st = { stroke: k.ink, strokeWidth: k.sw, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, fill: "none" };
  const r = k.eyeR * (ex.eye === "wide" ? 1.24 : 1);
  if (blink && !["happy", "closed", "tight", "love"].includes(ex.eye)) return <path d={`M${x - r * 0.8} ${y + 2} q ${r * 0.8} 9 ${r * 1.6} 0`} {...st} />;
  switch (ex.eye) {
    case "happy": return <path d={`M${x - r * 0.8} ${y + 8} Q ${x} ${y - r * 1.15} ${x + r * 0.8} ${y + 8}`} {...st} />;
    case "closed": return <path d={`M${x - r * 0.8} ${y} Q ${x} ${y + r * 0.85} ${x + r * 0.8} ${y}`} {...st} />;
    case "tight": return <path d={`M${x + s * r * 0.7} ${y - r * 0.62} L ${x - s * r * 0.55} ${y} L ${x + s * r * 0.7} ${y + r * 0.62}`} {...st} />;
    case "dot": return <circle cx={x} cy={y} r={r * 0.36} fill={k.ink} />;
    case "love": return <path d={`M${x} ${y + r} C ${x - r * 1.7} ${y - r * 0.1} ${x - r * 0.9} ${y - r * 1.2} ${x} ${y - r * 0.35} C ${x + r * 0.9} ${y - r * 1.2} ${x + r * 1.7} ${y - r * 0.1} ${x} ${y + r} Z`} fill="#ff3d6e" stroke={k.ink} strokeWidth={k.outline ? k.sw * 0.7 : 0} />;
  }
  const pr = r * 0.44 * (ex.pupil ?? 1), lim = Math.max(0, r - pr - k.sw * 0.5);
  const px = x + look[0] * lim * 0.8, py = y + look[1] * lim * 0.8;
  const lid = ex.eye === "half" ? 0.5 : ex.eye === "squint" ? 0.66 : 0;
  return (
    <g>
      <clipPath id={`${id}${s}`}><ellipse cx={x} cy={y} rx={r * 0.92} ry={r} /></clipPath>
      <ellipse cx={x} cy={y} rx={r * 0.92} ry={r} fill={k.white} />
      <g clipPath={`url(#${id}${s})`}>
        <circle cx={px} cy={py + (lid ? r * 0.18 : 0)} r={pr} fill={k.dark} />
        <circle cx={px - pr * 0.3} cy={py - pr * 0.35 + (lid ? r * 0.18 : 0)} r={pr * 0.32} fill="#fff" />
        {lid > 0 && <rect x={x - r * 1.2} y={y - r * 1.2} width={r * 2.4} height={r * (0.2 + lid * 1.5)} fill={k.lid} stroke={k.ink} strokeWidth={k.sw * 0.8} />}
        {ex.eye === "squint" && <rect x={x - r * 1.2} y={y + r * 0.5} width={r * 2.4} height={r} fill={k.lid} stroke={k.ink} strokeWidth={k.sw * 0.8} />}
      </g>
      {k.outline && <ellipse cx={x} cy={y} rx={r * 0.92} ry={r} fill="none" stroke={k.ink} strokeWidth={k.sw * 0.85} />}
      {ex.bags && <path d={`M${x - r * 0.7} ${y + r * 1.3} q ${r * 0.7} 9 ${r * 1.4} 0`} {...st} strokeWidth={k.sw * 0.55} />}
    </g>
  );
};

const Mouth: React.FC<{ ex: Expr; open: number; t: number; k: FaceSkin; id: string }> = ({ ex, open, t, k, id }) => {
  const st = { stroke: k.ink, strokeWidth: k.sw, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  const o = Math.max(0, Math.min(1, open));
  // Gefüllter Mund mit Zähnen oben und Zunge unten
  const hole = (d: string, teeth: number, h: number) => (
    <g>
      <clipPath id={`${id}m`}><path d={d} /></clipPath>
      <path d={d} fill="#6d1230" />
      <g clipPath={`url(#${id}m)`}>
        <ellipse cx={4} cy={h + 4} rx={26} ry={Math.max(8, h * 0.42)} fill={k.tongue} />
        {teeth > 0 && <rect x={-80} y={-50} width={160} height={50 + teeth} fill="#fff" />}
      </g>
      <path d={d} fill="none" {...st} />
    </g>
  );
  switch (ex.mouth) {
    case "grin": { const h = 40 + o * 16; return hole(`M-46 -4 Q 0 10 46 -4 Q 40 ${h} 0 ${h} Q -40 ${h} -46 -4 Z`, 15, h); }
    case "laugh": { const h = 50 + Math.abs(Math.sin(t * 15)) * 16; return hole(`M-54 -12 Q 0 4 54 -12 Q 50 ${h} 0 ${h} Q -50 ${h} -54 -12 Z`, 14, h); }
    case "wail": { const h = 38 + Math.max(o * 20, Math.abs(Math.sin(t * 11)) * 12); return hole(`M-34 ${h} Q -48 -6 0 -10 Q 48 -6 34 ${h} Q 0 ${h - 13} -34 ${h} Z`, 6, h); }
    case "o": { const h = 24 + o * 9 + Math.sin(t * 9) * 2; return hole(`M0 ${-h * 0.55} C 27 ${-h * 0.55} 27 ${h * 1.45} 0 ${h * 1.45} C -27 ${h * 1.45} -27 ${-h * 0.55} 0 ${-h * 0.55} Z`, 0, h * 1.4); }
    case "fangs": {
      const h = 46 + Math.sin(t * 14) * 5;
      return (<g><path d={`M-62 -14 Q 0 12 62 -14 Q 52 ${h} 0 ${h} Q -52 ${h} -62 -14 Z`} fill="#4a0820" {...st} />
        <path d="M-52 -8 L -42 18 L -30 -2 L -18 20 L -6 0 L 8 20 L 20 -1 L 32 18 L 44 -5 Z" fill="#fff" stroke={k.ink} strokeWidth={k.sw * 0.5} strokeLinejoin="round" /></g>);
    }
    case "grit": return (<g><rect x={-42} y={-8} width={84} height={34 + o * 8} rx={13} fill="#fff" {...st} /><path d={`M-42 ${9 + o * 4} H 42 M-20 -8 V ${26 + o * 8} M 0 -8 V ${26 + o * 8} M 20 -8 V ${26 + o * 8}`} fill="none" {...st} strokeWidth={k.sw * 0.55} /></g>);
    case "chew": return <path d={`M-20 ${6 + Math.sin(t * 16) * 4} Q 0 ${20 + Math.sin(t * 16) * 7} 20 ${6 - Math.sin(t * 16) * 4}`} fill="none" {...st} />;
  }
  if (o > 0.12) {   // beim Reden öffnet sich jeder geschlossene Mund
    const h = 8 + o * 34, w = 31 - o * 5, sad = ex.mouth === "frown" || ex.mouth === "wavy" ? 1 : 0;
    return hole(`M${-w} ${sad * 7} Q 0 ${-9 - sad * 7} ${w} ${sad * 7} Q ${w * 0.9} ${h} 0 ${h} Q ${-w * 0.9} ${h} ${-w} ${sad * 7} Z`, o > 0.4 ? 5 : 0, h);
  }
  const line = { smile: "M-34 0 Q 0 30 34 0", flat: "M-26 8 H 26", frown: "M-30 18 Q 0 -12 30 18", wavy: "M-34 10 q 11 -15 22 0 t 22 0 t 22 0", smirk: "M-28 12 Q 12 20 36 -8" }[ex.mouth as string];
  return <path d={line} fill="none" {...st} />;
};

export const Face: React.FC<{ ex: Expr; look: [number, number]; blink: boolean; open: number; t: number; skin: FaceSkin; id: string; pop?: number }> = ({ ex, look, blink, open, t, skin: k, id, pop = 0 }) => {
  const shift = look[0] * 9;
  return (
    <g transform={`translate(${shift} ${look[1] * 5})`}>
      {ex.blush && [-1, 1].map((s) => <ellipse key={s} cx={s * (k.eyeX + 20)} cy={k.eyeY + k.eyeR + 14} rx={17} ry={10} fill={k.blush} opacity={0.6} />)}
      <Eye ex={ex} s={-1} look={look} blink={blink} k={k} id={id} />
      <Eye ex={ex} s={1} look={look} blink={blink} k={k} id={id} />
      {ex.eye !== "dot" && [-1, 1].map((s) => (
        <g key={s} transform={`translate(${s * k.eyeX} ${k.eyeY - k.eyeR * 1.42 + (ex.browY ?? 0) - pop * 14 - (s > 0 ? ex.browSkew ?? 0 : 0) + (ex.brow < 0 ? 9 : 0)}) rotate(${s * (ex.brow + (s > 0 ? ex.browSkew ?? 0 : 0))})`}>
          <path d="M-25 3 Q 0 -8 25 3" fill="none" stroke={k.brow} strokeWidth={k.browW} strokeLinecap="round" />
        </g>
      ))}
      <g transform={`translate(0 ${k.mouthY}) scale(${1 + pop * 0.2})`}><Mouth ex={ex} open={open} t={t} k={k} id={id} /></g>
      {ex.vein && <path d="M58 -78 q 6 12 -4 18 M80 -72 q -12 2 -14 14 M62 -46 q 12 0 14 -10 M86 -60 q -8 8 0 16" fill="none" stroke="#e5392f" strokeWidth={k.sw * 0.85} strokeLinecap="round" />}
    </g>
  );
};
