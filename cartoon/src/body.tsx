// Figur aus einem Stück: Körper mit Gesicht, dazu Arme, Beine und Kleidung. Früchte, Aliens und Roboter haben nur eine andere Hülle.
import React from "react";
import { comic, INK, STICKER, useMotion } from "./kit";
import { elbow, Face, legsOf, poseOf, Prop } from "./rig";
import { Dome, SUIT, suitPanel } from "./space";
import type { ActorProps } from "./styles/types";

// Mitte = (0,0), etwa 460 breit und 650 hoch, Boden bei y = 325
export type Shell = {
  d: string; // Umriss
  fill: string; limb: string; lid: string; // Farbe, Arme und Beine, Augenlider
  brow?: string; blush?: string;
  faceY: number; // Höhe der Augen
  top: [number, number]; topW: number; // Ansatzpunkt und Breite für Mützen und Schleifen
  side: number; // halbe Breite an der Schulter (y = 110)
  back?: React.ReactNode; // hinter der Frucht
  skin?: React.ReactNode; // Muster, wird am Umriss abgeschnitten
  front?: React.ReactNode; // Blätter und Stiel davor
};

const L = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const BOW = /^(Long|Bun|Bangs|Medium|Twists|CornRows)/;
const COVER = /^(Beanie|HatHip|Gray|BaldSides|Mohawk|Hijab|Turban)/; // Kopfbedeckung statt Blätter
const PANTS = ["#3f5f94", "#4a4458", "#7b4b3a"];
const ARM = 250;

const Limb: React.FC<{ a: number[]; m: number[]; b: number[]; w: number; c: string }> = ({ a, m, b, w, c }) => {
  const d = `M${a[0]} ${a[1]} Q${m[0]} ${m[1]} ${b[0]} ${b[1]}`;
  return <g fill="none"><path d={d} {...L} strokeWidth={w + 20} /><path d={d} {...L} stroke={c} strokeWidth={w} /></g>;
};

// kurzer Ärmel: das erste Stück des Arms, etwas dicker
const Sleeve: React.FC<{ a: number[]; m: number[]; b: number[]; c: string }> = ({ a, m, b, c }) => {
  const t = 0.42, mix = (p: number[], q: number[]) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
  const m1 = mix(a, m), end = mix(m1, mix(m, b));
  return <g strokeLinecap="butt"><path d={`M${a[0]} ${a[1]} Q${m1[0]} ${m1[1]} ${end[0]} ${end[1]}`} fill="none" stroke={INK} strokeWidth={76} /><path d={`M${a[0]} ${a[1]} Q${m1[0]} ${m1[1]} ${a[0] + (end[0] - a[0]) * 0.92} ${a[1] + (end[1] - a[1]) * 0.92}`} fill="none" stroke={c} strokeWidth={56} /></g>;
};

const Hand: React.FC<{ x: number; y: number; c: string; s: number; point?: boolean; angle?: number }> = ({ x, y, c, s, point, angle = 0 }) => (
  <g transform={`translate(${x} ${y})`}>
    {point && <g transform={`rotate(${angle})`}><path d="M0 0 H62" {...L} strokeWidth={42} /><path d="M0 0 H62" {...L} stroke={c} strokeWidth={22} /></g>}
    <circle r={33} fill={c} {...L} />
    <path d={`M${-s * 8} -14 q${-s * 16} 10 ${-s * 6} 26`} fill="none" {...L} strokeWidth={6} />
  </g>
);

const Held: React.FC<{ kind: Prop; x: number; y: number }> = ({ kind, x, y }) => (
  <g transform={`translate(${x} ${y})`}>
    {kind === "cup" && <g transform="translate(0 -34)"><path d="M34 -26 q44 4 30 38 q-8 18 -34 14" fill="none" {...L} /><path d="M-42 -44 H42 L34 48 H-34Z" fill="#fff" {...L} /><path d="M-38 -10 H38" {...L} stroke="#ff7043" strokeWidth={12} /></g>}
    {kind === "phone" && <g transform="rotate(-10) translate(0 -46)"><rect x={-42} y={-72} width={84} height={144} rx={16} fill="#2b2f3a" {...L} /><rect x={-28} y={-54} width={56} height={104} rx={6} fill="#8fe0ff" /></g>}
    {kind === "paper" && <g transform="rotate(4) translate(0 -40)"><rect x={-74} y={-92} width={148} height={184} rx={8} fill="#fff" {...L} /><path d="M-48 -56 H48 M-48 -24 H48 M-48 8 H20 M-48 40 H36" {...L} stroke="#90a4ae" strokeWidth={8} /></g>}
    {kind === "gamepad" && <g transform="translate(0 -14)"><path d="M-70 -34 H70 Q104 -30 98 26 Q92 56 62 34 L44 18 H-44 L-62 34 Q-92 56 -98 26 Q-104 -30 -70 -34Z" fill="#5c6bc0" {...L} /><path d="M-62 -14 v28 M-76 0 h28" {...L} stroke="#fff" strokeWidth={8} /><circle cx={56} cy={-8} r={8} fill="#ff5252" /><circle cx={72} cy={8} r={8} fill="#ffd740" /></g>}
    {kind === "knife" && <g transform="rotate(16)"><path d="M-14 -36 L-14 -190 Q34 -150 24 -36Z" fill="#dfe6ee" {...L} /><rect x={-18} y={-40} width={44} height={86} rx={12} fill="#5d4037" {...L} /></g>}
  </g>
);

const Clothes: React.FC<{ color: string; outfit?: string; variant: number }> = ({ color, outfit, variant }) => {
  const y = 112;
  const edge = `M-300 ${y - 26} Q0 ${y + 52} 300 ${y - 26}`;
  const base = `${edge} V400 H-300Z`;
  if (outfit === "suit" || outfit === "doctor") {
    const c = outfit === "suit" ? "#37406b" : "#fff";
    return <g><path d={base} fill="#fff" {...L} /><path d={`M-300 ${y - 30} Q-170 ${y + 26} -72 ${y + 20} L0 330 V420 H-300Z M300 ${y - 30} Q170 ${y + 26} 72 ${y + 20} L0 330 V420 H300Z`} fill={c} {...L} />
      {outfit === "suit" ? <path d={`M-22 ${y + 22} H22 L12 ${y + 56} L28 ${y + 150} L0 ${y + 184} L-28 ${y + 150} L-12 ${y + 56}Z`} fill={color === "#fff" ? "#e53935" : color} {...L} strokeWidth={8} />
        : <><path d={`M-96 ${y + 10} Q-80 ${y + 130} 0 ${y + 120} Q80 ${y + 130} 96 ${y + 10}`} fill="none" {...L} stroke="#546e7a" strokeWidth={9} /><circle cx={0} cy={y + 124} r={18} fill="#cfd8dc" {...L} strokeWidth={7} /></>}</g>;
  }
  if (outfit === "hoodie") return <g><path d={base} fill={color} {...L} /><path d={`M-84 ${y + 86} H84 L112 ${y + 170} H-112Z`} fill="#000" fillOpacity={0.1} {...L} strokeWidth={8} /><path d={`M-34 ${y + 20} v54 M34 ${y + 20} v46`} {...L} stroke="#fff" strokeWidth={11} /></g>;
  return (
    <g>
      <path d={base} fill={color} {...L} />
      {variant === 0 && [52, 104].map((k) => <path key={k} d={`M-300 ${y - 26 + k} Q0 ${y + 52 + k} 300 ${y - 26 + k}`} fill="none" stroke="#fff" strokeWidth={18} />)}
      {variant === 1 && [[-130, 74], [-46, 104], [46, 70], [130, 100], [0, 160], [-90, 160], [92, 158]].map(([x, k], i) => <circle key={i} cx={x} cy={y + k} r={12} fill="#fff" />)}
      {variant === 2 && <><path d={`M0 ${y + 14} V400`} {...L} strokeWidth={8} />{[60, 110, 160].map((k) => <circle key={k} cx={20} cy={y + k} r={7} fill={INK} />)}<path d={`M-72 ${y + 14} L0 ${y + 64} L72 ${y + 14}`} fill="#fff" {...L} strokeWidth={8} /></>}
    </g>
  );
};

const Hat: React.FC<{ hair: string; fr: Shell; color: string }> = ({ hair, fr, color }) => {
  const [x, y] = fr.top, w = fr.topW / 2;
  const c = color === "#fff" ? "#ff5d8f" : color;
  if (hair === "Beanie") return <g transform={`translate(${x} ${y})`}><path d={`M${-w} 54 C${-w} -74 ${w} -74 ${w} 54Z`} fill={c} {...L} /><rect x={-w - 14} y={28} width={2 * w + 28} height={44} rx={20} fill="#fff" {...L} /><circle cy={-52} r={26} fill="#fff" {...L} /></g>;
  if (hair === "HatHip") return <g transform={`translate(${x} ${y}) rotate(-6)`}><path d={`M${-w * 0.75} 30 C${-w * 0.8} -90 ${w * 0.8} -90 ${w * 0.75} 30Z`} fill="#8d5a3b" {...L} /><path d={`M${-w * 0.78} 8 H${w * 0.78}`} {...L} stroke={c} strokeWidth={22} /><rect x={-w - 36} y={22} width={2 * w + 72} height={26} rx={13} fill="#8d5a3b" {...L} /></g>;
  if (hair === "GrayBun") return <g transform={`translate(${x} ${y + 10}) scale(1.25)`}><circle cy={-44} r={44} fill="#e3e0ea" {...L} /><path d={`M${-w} 44 C${-w} -56 ${w} -56 ${w} 44 Q${w * 0.5} -4 0 8 Q${-w * 0.5} -4 ${-w} 44Z`} fill="#e3e0ea" {...L} /><path d="M-18 -58 Q0 -74 20 -56" fill="none" {...L} strokeWidth={6} /></g>;
  if (hair.startsWith("Gray") || hair === "BaldSides") return <g transform={`translate(${x} ${y})`}><path d={`M${-w} 40 C${-w - 6} -50 ${w * 0.5} -76 ${w * 0.9} -8 L${w + 46} 36 Q${w} 56 ${-w} 40Z`} fill="#8a93a6" {...L} /><circle cx={-6} cy={-46} r={10} fill="#8a93a6" {...L} strokeWidth={7} /></g>;
  if (hair === "Mohawk") return <path transform={`translate(${x} ${y})`} d={`M${-w * 0.6} 34 L${-w * 0.62} -40 L${-w * 0.28} -6 L${-w * 0.2} -86 L${w * 0.1} -20 L${w * 0.32} -84 L${w * 0.42} -8 L${w * 0.78} -34 L${w * 0.6} 34Z`} fill={c} {...L} />;
  if (hair === "Hijab" || hair === "Turban") return <g transform={`translate(${x} ${y})`}><path d={`M${-w - 6} 62 C${-w - 20} -76 ${w + 20} -76 ${w + 6} 62 Q0 -8 ${-w - 6} 62Z`} fill={c} {...L} /><path d={`M${-w * 0.7} 12 Q0 -56 ${w * 0.7} 12`} fill="none" {...L} strokeWidth={6} /></g>;
  if (BOW.test(hair)) return <g transform={`translate(${x - w * 0.5} ${y + 34}) rotate(-14)`}><path d="M-8 0 C-50 -56 -100 -34 -86 6 C-78 40 -34 34 -8 8 C24 40 70 38 78 2 C86 -40 36 -54 8 0Z" fill={c} {...L} /><circle r={19} fill={c} {...L} strokeWidth={8} /></g>;
  return null;
};

const Beard: React.FC<{ kind?: string; y: number; c: string }> = ({ kind, y, c }) => {
  if (!kind || kind === "None") return null;
  if (kind === "MoustacheThin" || kind === "Handlebars") return <path d={`M0 ${y - 24} C-24 ${y - 46} -66 ${y - 36} -${kind === "Handlebars" ? 96 : 74} ${y - (kind === "Handlebars" ? 34 : 14)} C-60 ${y + 2} -20 ${y} 0 ${y - 10} C20 ${y} 60 ${y + 2} ${kind === "Handlebars" ? 96 : 74} ${y - (kind === "Handlebars" ? 34 : 14)} C66 ${y - 36} 24 ${y - 46} 0 ${y - 24}Z`} fill={c} {...L} strokeWidth={7} />;
  const w = kind === "Full" ? 84 : 36;
  return <path d={`M${-w} ${y + 58} Q0 ${y + 48} ${w} ${y + 58} Q${w * 0.8} ${y + 104} 0 ${y + 112} Q${-w * 0.8} ${y + 104} ${-w} ${y + 58}Z`} fill={c} {...L} strokeWidth={7} />;
};

export const BodyActor: React.FC<ActorProps & { fr: Shell }> = ({ fr, ...p }) => {
  const m = useMotion(p);
  const id = React.useId().replace(/:/g, "");
  const suited = p.species === "astronaut";
  const base = poseOf(p.body, m.anim, m.t, m.talking), pose = { ...base, outfit: suited ? undefined : p.outfit }, feet = legsOf(m.anim, m.t);
  // Nahaufnahme: große Frucht auf kurzen Beinen, damit das Gesicht das Bild füllt
  const k = p.crop ? 1.3 : 1.02, leg = p.crop ? 105 : 250, scale = p.h / (p.crop ? 900 : 1060);
  const foot = p.crop ? p.y + 215 : p.y - 20;
  const female = BOW.test(p.hair) || p.hair === "GrayBun", old = p.hair.startsWith("Gray");
  const glasses = p.accessory && p.accessory !== "None" ? p.accessory : p.hair === "GrayBun" ? "GlassRoundThick" : undefined;
  const color = suited ? SUIT : p.color === "#fff" ? "#fafafa" : p.color;
  const long = suited ? SUIT : pose.outfit === "suit" ? "#37406b" : pose.outfit === "doctor" ? "#fff" : pose.outfit === "hoodie" ? color : null;
  const pants = suited ? SUIT : pose.outfit === "suit" ? "#37406b" : pose.outfit === "dress" ? fr.limb : PANTS[(p.index + p.hair.length) % 3];
  const arms = ([["l", -1], ["r", 1]] as const).map(([s, dir]) => {
    const sh: [number, number] = [dir * (fr.side - 16), 118];
    const hand: [number, number] = [sh[0] + dir * pose[s][0] * ARM, sh[1] + pose[s][1] * ARM];
    return { dir, sh, hand, mid: elbow(sh, hand, ARM * 1.18, -dir * (pose[s][1] < -0.2 ? -1 : 1)) };
  });
  // gekreuzte oder vor dem Bauch liegende Hände bleiben vor der Frucht, alle anderen Arme setzen dahinter an
  const inFront = (a: (typeof arms)[number]) => Math.abs(a.hand[0]) < fr.side || !!pose.prop;
  const drawArm = (a: (typeof arms)[number], i: number) => (
    <g key={i}><Limb a={a.sh} m={a.mid} b={a.hand} w={36} c={long ?? fr.limb} />{!long && <Sleeve a={a.sh} m={a.mid} b={a.hand} c={color} />}
      {pose.prop && i === 1 && <Held kind={pose.prop} x={pose.l[0] === pose.r[0] ? 0 : a.hand[0]} y={a.hand[1]} />}
      <Hand x={a.hand[0]} y={a.hand[1]} s={a.dir} c={fr.limb} point={pose.point && i === 1} angle={(Math.atan2(a.hand[1] - a.mid[1], a.hand[0] - a.mid[0]) * 180) / Math.PI} /></g>
  );
  return (
    <svg width={1} height={1} style={{ position: "absolute", left: m.x + m.dx, top: foot + m.dy, overflow: "visible", filter: STICKER, transformOrigin: "0 0",
      scale: `${(p.flip ? -1 : 1) * m.sx * m.pop * scale} ${m.sy * m.pop * scale}`, rotate: `${m.rot}deg` }}>
      {([["l", -1], ["r", 1]] as const).map(([s, dir]) => {
        const fx = dir * 82 + feet[s][0] * leg, fy = -20 + feet[s][1] * leg;
        return <g key={s}><Limb a={[dir * 74, -leg - 60]} m={[dir * 78 + feet[s][0] * leg * 0.3 + (feet[s][1] ? 34 : 0), -leg * 0.55]} b={[fx, fy]} w={44} c={pants} />
          <path d={`M${fx - 40} ${fy + 24} C${fx - 46} ${fy - 26} ${fx + 14} ${fy - 34} ${fx + 30} ${fy - 14} C${fx + 74} ${fy - 8} ${fx + 80} ${fy + 24} ${fx + 70} ${fy + 24}Z`} fill={female ? "#ff5d8f" : "#fff"} {...L} /></g>;
      })}
      <g transform={`translate(0 ${-leg - 325 * k + 14}) scale(${k})`}>
        {fr.back}
        {arms.map((a, i) => (inFront(a) ? null : drawArm(a, i)))}
        <clipPath id={id}><path d={fr.d} /></clipPath>
        <path d={fr.d} fill={INK} {...L} strokeWidth={20} />
        <path d={fr.d} fill={fr.fill} />
        <g clipPath={`url(#${id})`}>{fr.skin}<Clothes color={color} outfit={pose.outfit} variant={suited ? 3 : p.hair.length % 3} />{suited && <g transform="translate(0 212) scale(1.5)">{suitPanel(comic, p.color, m.t)}</g>}</g>
        {pose.outfit === "dress" && <path d={`M${-fr.side} 170 Q0 240 ${fr.side} 170 L${fr.side + 70} 322 Q0 380 ${-fr.side - 70} 322Z`} fill={color} {...L} />}
        {!COVER.test(p.hair) && fr.front}
        <Hat hair={p.hair} fr={fr} color={p.color} />
        <g transform={`translate(${fr.top[0] * 0.1} ${fr.faceY}) scale(1.12)`}>
          <Face face={m.face} talking={m.talking} f={m.f} seed={p.index} ink={INK} skin={fr.lid} gap={54} r={46} sw={9} mouthY={94} mouthScale={1.25} brow={old ? "#a39db0" : fr.brow} blush={fr.blush} lashes={female} glasses={glasses} />
          <Beard kind={p.facialHair} y={96} c={old ? "#e3e0ea" : "#5d4037"} />
        </g>
        {(p.dome || suited) && <g>{p.dome && <g transform={`translate(${fr.top[0] * 0.4} ${fr.faceY - 20})`}><Dome ink={INK} r={fr.side + 116} w={10} /></g>}<path d={`M${-fr.side - 26} 138 Q0 208 ${fr.side + 26} 138`} fill="none" {...L} strokeWidth={46} /><path d={`M${-fr.side - 26} 138 Q0 208 ${fr.side + 26} 138`} fill="none" {...L} stroke="#cfd8e2" strokeWidth={26} /></g>}
        {arms.map((a, i) => (inFront(a) ? drawArm(a, i) : null))}
      </g>
    </svg>
  );
};
