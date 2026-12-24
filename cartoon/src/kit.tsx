// Bausteine für den 2D-Cartoon-Look: Figuren, Requisiten, Effekte.
import React from "react";
import { interpolate, random, spring, useCurrentFrame, useVideoConfig } from "remotion";
import Peep from "react-peeps";
import type { Brush } from "./furniture";

export const INK = "#1b1b1b";
// Bühnenbreite in Design-Pixeln (Höhe immer 1920); 1080 = Hochformat
export const StageW = React.createContext(1080);
export const STICKER =
  "drop-shadow(7px 0 0 #fff) drop-shadow(-7px 0 0 #fff) drop-shadow(0 7px 0 #fff) drop-shadow(0 -7px 0 #fff) drop-shadow(14px 18px 0 rgba(0,0,0,0.22))";

const pen = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const pts = (p: number[][]) => p.map((q) => q.join(",")).join(" ");
/** Pinsel für Kulissen und Gegenstände aus furniture.tsx und space.tsx im Strich des 2D-Comics */
export const comic: Brush = {
  rect: (x, y, w, h, c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} fill={c} {...pen} />,
  poly: (p, c) => <polygon points={pts(p)} fill={c} {...pen} />,
  ell: (x, y, rx, ry, c) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill={c} {...pen} strokeWidth={rx < 16 ? 6 : 10} />,
  line: (p, c, w = 10) => <g fill="none">{w > 11 && <polyline points={pts(p)} {...pen} strokeWidth={w + 16} />}<polyline points={pts(p)} {...pen} stroke={c} strokeWidth={w} /></g>,
  text: (x, y, size, s, c) => <text x={x} y={y} fontSize={size} style={{ fontFamily: "var(--comic, Luckiest)" }} textAnchor="middle" fill={c}>{s}</text>,
};

type Anim = "idle" | "walk" | "laugh" | "shake" | "jump" | "sob" | "sneak";

export type ToonProps = {
  x: number; // Mitte, px
  y: number; // Fußlinie, px
  h: number; // Höhe der Figur, px
  body: any;
  face: any;
  talkFace?: any;
  talk?: [number, number][]; // Sekunden (szenenlokal), in denen der Mund flattert
  faces?: [number, any][]; // Mimikwechsel ab Sekunde
  hair: any;
  accessory?: any;
  facialHair?: any;
  color: string;
  flip?: boolean;
  anim?: Anim;
  anims?: [number, Anim][];
  enter?: number; // Sekunde des Pop-ins
  moveX?: [number, number, number, number]; // t0, t1, x0, x1
  crop?: boolean; // nur Oberkörper
  species?: string; // Alien-Art, Roboter oder Raumfahrer (space.tsx)
  dome?: boolean; // Glashelm
  outfit?: string; // Kleidung in der ganzen Story (outfit.tsx)
};

export type MotionProps = Pick<ToonProps, "x" | "face" | "talk" | "faces" | "anim" | "anims" | "enter" | "moveX">;

// Bewegung einer Figur im aktuellen Bild (Mimikwechsel, Hüpfen, Zittern, Hereinlaufen), gemeinsam für alle Stile
export const useMotion = (p: MotionProps) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let face = p.face;
  for (const [ts, fc] of p.faces ?? []) if (t >= ts) face = fc;
  let anim: Anim = p.anim ?? "idle";
  for (const [ts, a] of p.anims ?? []) if (t >= ts) anim = a;
  const talking = (p.talk ?? []).some(([a, b]) => t >= a && t < b);

  const enter = p.enter ?? 0;
  // Beim Schnitt schon halb da, sonst wäre kurz nur der Hintergrund zu sehen
  const pop = spring({ frame: f - enter * fps + (enter ? 0 : fps * 0.12), fps, config: { damping: 9, stiffness: 160 } });
  let x = p.x;
  if (p.moveX) {
    const [t0, t1, x0, x1] = p.moveX;
    x = interpolate(t, [t0, t1], [x0, x1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  }
  let dy = 0, rot = 0, sx = 1, sy = 1, dx = 0;
  const w = 2 * Math.PI;
  if (anim === "idle") {
    dy = Math.sin(t * w * 0.9) * 6;
    sy = 1 + Math.sin(t * w * 0.9) * 0.012;
    rot = Math.sin(t * w * 0.45) * 1.2;
  } else if (anim === "walk" || anim === "sneak") {
    const s = anim === "sneak" ? 2.2 : 2.6;
    dy = -Math.abs(Math.sin(t * w * s * 0.5)) * (anim === "sneak" ? 26 : 34);
    rot = Math.sin(t * w * s * 0.5) * 5;
    sy = 1 - Math.abs(Math.cos(t * w * s * 0.5)) * 0.03;
  } else if (anim === "laugh") {
    const b = Math.abs(Math.sin(t * w * 3));
    dy = -b * 38;
    sy = 1 + (b - 0.5) * 0.07;
    sx = 1 - (b - 0.5) * 0.05;
    rot = Math.sin(t * w * 1.5) * 6;
  } else if (anim === "shake") {
    dx = (random(`sx${f}`) - 0.5) * 22;
    dy = (random(`sy${f}`) - 0.5) * 12;
    rot = (random(`sr${f}`) - 0.5) * 5;
  } else if (anim === "sob") {
    const b = Math.sin(t * w * 4);
    dy = b * 8;
    sy = 1 + b * 0.025;
    dx = (random(`sx${f}`) - 0.5) * 8;
    rot = Math.sin(t * w * 0.8) * 4;
  } else if (anim === "jump") {
    const ph = (t * 1.6) % 1;
    dy = -Math.sin(ph * Math.PI) * 120;
    sy = ph < 0.08 || ph > 0.92 ? 0.9 : 1.04;
    sx = 2 - sy;
  }
  return { t, f, face, talking, anim, x, dx, dy, rot, sx, sy, pop };
};

export const Toon: React.FC<ToonProps> = (p) => {
  const { f, face: mood, talking, x, dx, dy, rot, sx, sy, pop } = useMotion(p);
  const face = talking && p.talkFace && Math.floor(f / 4) % 2 === 1 ? p.talkFace : mood;
  const W = p.h * 0.56;
  const vb = p.crop
    ? { x: "0", y: "0", width: "850", height: "1200" }
    : { x: "-175", y: "-40", width: "1150", height: "2080" };
  return (
    <div
      style={{
        position: "absolute",
        left: x - W / 2 + dx,
        top: p.y - p.h + dy,
        width: W,
        height: p.h,
        transformOrigin: "50% 100%",
        scale: `${(p.flip ? -1 : 1) * sx * pop} ${sy * pop}`,
        rotate: `${rot}deg`,
        filter: STICKER,
      }}
    >
      <Peep
        style={{ width: W, height: p.h }}
        body={p.body}
        face={face}
        hair={p.hair}
        accessory={p.accessory}
        facialHair={p.facialHair}
        strokeColor={INK}
        backgroundColor={p.color}
        viewBox={vb}
      />
    </div>
  );
};

// Pop-in für beliebige Elemente (Requisiten, Texte)
export const Pop: React.FC<{
  at?: number; x: number; y: number; children: React.ReactNode; rot?: number; wobble?: number; damping?: number; style?: React.CSSProperties;
}> = ({ at = 0, x, y, children, rot = 0, wobble = 0, damping = 8, style }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - at * fps, fps, config: { damping, stiffness: 200 } });
  const r = rot + Math.sin((f / fps) * Math.PI * 2 * 1.3) * wobble;
  return (
    <div style={{ position: "absolute", left: x, top: y, translate: "-50% -50%", scale: `${s}`, rotate: `${r}deg`, ...style }}>
      {children}
    </div>
  );
};

// Hintergrund: Farbfläche mit Sonnenstrahlen-Muster + Boden
export const Backdrop: React.FC<{ c1: string; c2: string; floor?: string; floorY?: number; burst?: boolean; spin?: number }> = ({
  c1, c2, floor, floorY = 1500, burst = true, spin = 4,
}) => {
  const f = useCurrentFrame();
  const SW = React.useContext(StageW);
  const rays = Array.from({ length: 18 });
  return (
    <div style={{ position: "absolute", inset: 0, background: c1, overflow: "hidden" }}>
      {burst && (
        <svg width={SW} height={1920} style={{ position: "absolute", inset: 0 }}>
          <g transform={`translate(${SW / 2} 820) rotate(${(f / 30) * spin})`}>
            {rays.map((_, i) => {
              const a = (i / rays.length) * Math.PI * 2, b = a + Math.PI / rays.length;
              return <polygon key={i} points={`0,0 ${Math.cos(a) * 2000},${Math.sin(a) * 2000} ${Math.cos(b) * 2000},${Math.sin(b) * 2000}`} fill={c2} />;
            })}
          </g>
        </svg>
      )}
      <svg width={SW} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.18 }}>
        <defs>
          <pattern id="dots" width="34" height="34" patternUnits="userSpaceOnUse">
            <circle cx="17" cy="17" r="4" fill="#000" />
          </pattern>
        </defs>
        <rect width={SW} height="1920" fill="url(#dots)" />
      </svg>
      {floor && (
        <div style={{ position: "absolute", left: 0, right: 0, top: floorY, bottom: 0, background: floor, borderTop: `10px solid ${INK}` }} />
      )}
    </div>
  );
};

// Kamera-"Punch": kurzer Zoom-Ruck an Gag-Stellen, sonst ruhig
export const Punch: React.FC<{ at: number[]; amount?: number; origin?: string; children: React.ReactNode }> = ({ at, amount = 0.09, origin = "50% 45%", children }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let s = 1;
  for (const a of at) {
    const k = f - a * fps;
    if (k >= 0) s += amount * Math.exp(-k / 7) * (k < 2 ? k / 2 : 1);
  }
  return <div style={{ position: "absolute", inset: 0, scale: `${s}`, transformOrigin: origin }}>{children}</div>;
};

export const Comic: React.FC<{ size: number; color?: string; stroke?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  size, color = "#fff", stroke = 14, children, style,
}) => (
  <div
    style={{
      fontFamily: "var(--comic, Luckiest)", fontWeight: "var(--comic-weight, 400)" as any,
      fontSize: size,
      color,
      WebkitTextStroke: `${stroke}px ${INK}`,
      paintOrder: "stroke fill",
      textShadow: `0 ${size * 0.07}px 0 ${INK}`,
      lineHeight: 1,
      whiteSpace: "nowrap",
      textAlign: "center",
      letterSpacing: "var(--comic-gap, 2px)",
      direction: "var(--comic-dir, ltr)" as any,
      ...style,
    }}
  >
    {children}
  </div>
);

// Sprechblase
export const Bubble: React.FC<{ w: number; h: number; tail?: "left" | "right"; children: React.ReactNode }> = ({ w, h, tail = "left", children }) => (
  <div style={{ position: "relative", width: w, height: h, filter: "drop-shadow(10px 12px 0 rgba(0,0,0,0.25))" }}>
    <svg width={w + 40} height={h + 80} style={{ position: "absolute", left: -20, top: -10 }}>
      <path
        d={`M ${20 + 40} ${h + 10} Q 20 ${h + 10} 20 ${h / 2 + 10} Q 20 10 ${20 + w / 2} 10 Q ${w + 20} 10 ${w + 20} ${h / 2 + 10} Q ${w + 20} ${h + 10} ${w - 20} ${h + 10} ` +
          (tail === "left" ? `L ${w * 0.35} ${h + 10} L ${w * 0.18} ${h + 70} L ${w * 0.2} ${h + 10} Z` : `L ${w * 0.8} ${h + 10} L ${w * 0.84} ${h + 70} L ${w * 0.66} ${h + 10} Z`)}
        fill="#fff"
        stroke={INK}
        strokeWidth={9}
        strokeLinejoin="round"
      />
    </svg>
    <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>{children}</div>
  </div>
);

// Partikel: Tränen, Konfetti, Dampf, Essenskrümel
export const Particles: React.FC<{
  kind: "tears" | "confetti" | "steam" | "crumbs" | "sweat";
  x: number; y: number; from?: number; count?: number; spread?: number; dir?: number;
}> = ({ kind, x, y, from = 0, count = 24, spread = 1, dir = 1 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps - from;
  if (t < 0) return null;
  const items = [];
  for (let i = 0; i < count; i++) {
    const life = kind === "confetti" ? 2.4 : kind === "steam" ? 1.2 : 0.8;
    const born = (i / count) * (kind === "confetti" ? 0.25 : 2.0);
    let age = t - born;
    if (kind !== "confetti") age = ((t - born) % life + life) % life;
    if (age < 0 || age > life) continue;
    const r1 = random(`${kind}a${i}`), r2 = random(`${kind}b${i}`), r3 = random(`${kind}c${i}`);
    let px = x, py = y, el: React.ReactNode = null, rot = 0, op = 1;
    if (kind === "tears") {
      const side = i % 2 === 0 ? -1 : 1;
      const vx = side * (260 + r1 * 260) * spread, vy = -420 - r2 * 200;
      px += vx * age; py += vy * age + 0.5 * 2200 * age * age;
      el = <svg width="34" height="46"><path d="M17 2 C 6 20 2 28 2 33 A 15 13 0 0 0 32 33 C 32 28 28 20 17 2 Z" fill="#5ec8ff" stroke={INK} strokeWidth="4" /></svg>;
    } else if (kind === "sweat") {
      px += dir * (60 + r1 * 80) * age; py += -120 * age + 900 * age * age;
      el = <svg width="26" height="36"><path d="M13 2 C 5 16 2 22 2 26 A 11 9 0 0 0 24 26 C 24 22 21 16 13 2 Z" fill="#9be3ff" stroke={INK} strokeWidth="3" /></svg>;
    } else if (kind === "confetti") {
      const vx = (r1 - 0.5) * 1500 * spread, vy = -900 - r2 * 900;
      px += vx * age; py += vy * age + 0.5 * 1500 * age * age;
      rot = age * 720 * (r3 - 0.5);
      const cols = ["#ff5252", "#ffd740", "#69f0ae", "#40c4ff", "#e040fb", "#fff"];
      el = <div style={{ width: 26, height: 16, background: cols[i % cols.length], border: `3px solid ${INK}`, borderRadius: 4 }} />;
    } else if (kind === "steam") {
      px += (r1 - 0.5) * 120 + Math.sin(age * 6 + i) * 20; py -= age * 260;
      op = 1 - age / life;
      const s = 40 + age * 70;
      el = <div style={{ width: s, height: s, borderRadius: "50%", background: "#fff", border: `5px solid ${INK}`, scale: `${0.6 + age}` }} />;
    } else if (kind === "crumbs") {
      const vx = (r1 - 0.5) * 500, vy = -300 - r2 * 300;
      px += vx * age; py += vy * age + 1600 * age * age;
      el = <div style={{ width: 18, height: 18, borderRadius: "40%", background: "#ffb300", border: `3px solid ${INK}` }} />;
    }
    items.push(
      <div key={i} style={{ position: "absolute", left: px, top: py, rotate: `${rot}deg`, opacity: op, translate: "-50% -50%" }}>
        {el}
      </div>
    );
  }
  return <>{items}</>;
};
