// Gegenstände für den automatischen Szenenplan (gleicher Strich wie props.tsx)
import React from "react";
import { useCurrentFrame } from "remotion";
import { thing } from "./furniture";
import { comic, INK, STICKER } from "./kit";
import { Bowl, Chili, Lunchbox } from "./props";

const S = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };

const Svg: React.FC<{ w: number; h: number; vb: string; children: React.ReactNode }> = ({ w, h, vb, children }) => (
  <svg width={w} height={h} viewBox={vb} style={{ overflow: "visible", filter: STICKER }}>{children}</svg>
);

const Phone = () => {
  const f = useCurrentFrame();
  return (
    <Svg w={260} h={440} vb="0 0 260 440">
      <rect x="10" y="10" width="240" height="420" rx="36" fill="#263238" {...S} />
      <rect x="30" y="50" width="200" height="330" rx="12" fill="#e3f2fd" {...S} strokeWidth={6} />
      <rect x="50" y="80" width="160" height="60" rx="16" fill="#69f0ae" {...S} strokeWidth={6} />
      <rect x="50" y="160" width="130" height="60" rx="16" fill="#fff" {...S} strokeWidth={6} />
      <circle cx="210" cy="70" r={18 + Math.sin(f / 3) * 3} fill="#ff1744" {...S} strokeWidth={5} />
    </Svg>
  );
};
const Money = () => (
  <Svg w={420} h={260} vb="0 0 420 260">
    {[0, 1, 2].map((i) => (
      <g key={i} transform={`translate(${i * 24} ${i * -22}) rotate(${-6 + i * 5} 200 130)`}>
        <rect x="20" y="60" width="360" height="170" rx="14" fill="#a5d6a7" {...S} />
        <circle cx="200" cy="145" r="48" fill="#66bb6a" {...S} strokeWidth={8} />
        <text x="200" y="168" textAnchor="middle" fontFamily="Luckiest" fontSize="64" fill={INK}>$</text>
      </g>
    ))}
  </Svg>
);
const Heart = ({ broken }: { broken?: boolean }) => (
  <Svg w={340} h={300} vb="0 0 340 300">
    <path d="M170 280 C 40 190 10 130 30 80 C 50 30 120 20 170 80 C 220 20 290 30 310 80 C 330 130 300 190 170 280 Z" fill="#ff4081" {...S} />
    {broken && <path d="M170 80 L 150 130 L 190 170 L 160 210 L 175 270" fill="none" {...S} strokeWidth={12} />}
  </Svg>
);
const Letter = () => (
  <Svg w={420} h={290} vb="0 0 420 290">
    <rect x="10" y="10" width="400" height="270" rx="16" fill="#fff8e1" {...S} />
    <path d="M10 20 L 210 160 L 410 20" fill="none" {...S} />
    <circle cx="210" cy="160" r="30" fill="#e53935" {...S} strokeWidth={7} />
  </Svg>
);
const Laptop = () => (
  <Svg w={460} h={330} vb="0 0 460 330">
    <rect x="60" y="10" width="340" height="230" rx="16" fill="#455a64" {...S} />
    <rect x="80" y="30" width="300" height="190" rx="8" fill="#80d8ff" {...S} strokeWidth={6} />
    <path d="M10 250 L 450 250 L 420 310 L 40 310 Z" fill="#b0bec5" {...S} />
    <polyline points="110,180 170,120 220,150 300,70 350,90" fill="none" stroke="#ff1744" strokeWidth={10} strokeLinecap="round" />
  </Svg>
);
const Cake = () => {
  const f = useCurrentFrame();
  return (
    <Svg w={380} h={360} vb="0 0 380 360">
      <rect x="30" y="170" width="320" height="170" rx="20" fill="#f8bbd0" {...S} />
      <path d="M30 210 Q 70 250 110 210 Q 150 250 190 210 Q 230 250 270 210 Q 310 250 350 210" fill="none" stroke="#fff" strokeWidth={16} />
      {[120, 190, 260].map((x, i) => (
        <g key={i}>
          <rect x={x - 10} y="100" width="20" height="70" fill="#81d4fa" {...S} strokeWidth={6} />
          <path d={`M${x} ${60 + Math.sin(f / 3 + i) * 5} Q ${x + 16} 85 ${x} 96 Q ${x - 16} 85 ${x} ${60 + Math.sin(f / 3 + i) * 5} Z`} fill="#ffca28" {...S} strokeWidth={5} />
        </g>
      ))}
    </Svg>
  );
};
const Ring = () => (
  <Svg w={300} h={320} vb="0 0 300 320">
    <circle cx="150" cy="210" r="95" fill="none" stroke={INK} strokeWidth={42} />
    <circle cx="150" cy="210" r="95" fill="none" stroke="#ffd54f" strokeWidth={26} />
    <path d="M100 70 L 150 20 L 200 70 L 150 130 Z" fill="#80deea" {...S} />
  </Svg>
);
const Trophy = () => (
  <Svg w={320} h={380} vb="0 0 320 380">
    <path d="M70 30 L 250 30 L 240 150 Q 160 230 80 150 Z" fill="#ffd54f" {...S} />
    <path d="M70 60 Q 10 60 20 110 Q 30 150 85 150" fill="none" {...S} />
    <path d="M250 60 Q 310 60 300 110 Q 290 150 235 150" fill="none" {...S} />
    <rect x="135" y="200" width="50" height="80" fill="#ffb300" {...S} />
    <rect x="80" y="280" width="160" height="70" rx="10" fill="#8d6e63" {...S} />
  </Svg>
);
const Car = () => {
  const f = useCurrentFrame();
  return (
    <Svg w={560} h={300} vb="0 0 560 300">
      <path d="M30 200 L 40 140 L 150 130 L 210 60 L 380 60 L 450 130 L 530 150 L 530 210 Z" fill="#ff5252" {...S} />
      <path d="M225 80 L 290 80 L 290 130 L 180 130 Z M 310 80 L 370 80 L 420 130 L 310 130 Z" fill="#b3e5fc" {...S} strokeWidth={7} />
      {[140, 420].map((x) => (
        <g key={x} transform={`rotate(${f * 12} ${x} 220)`}>
          <circle cx={x} cy="220" r="50" fill="#37474f" {...S} />
          <line x1={x - 30} y1="220" x2={x + 30} y2="220" stroke="#cfd8dc" strokeWidth={8} />
        </g>
      ))}
    </Svg>
  );
};
const Skull = () => (
  <Svg w={300} h={320} vb="0 0 300 320">
    <path d="M150 20 C 60 20 20 80 30 160 C 35 200 70 210 80 240 L 80 290 L 220 290 L 220 240 C 230 210 265 200 270 160 C 280 80 240 20 150 20 Z" fill="#fafafa" {...S} />
    <circle cx="105" cy="150" r="32" fill={INK} />
    <circle cx="195" cy="150" r="32" fill={INK} />
    <path d="M150 190 L 135 220 L 165 220 Z" fill={INK} />
    {[115, 150, 185].map((x) => <line key={x} x1={x} y1="250" x2={x} y2="290" {...S} strokeWidth={7} />)}
  </Svg>
);
const Gift = () => (
  <Svg w={340} h={340} vb="0 0 340 340">
    <rect x="30" y="130" width="280" height="190" rx="12" fill="#7c4dff" {...S} />
    <rect x="15" y="90" width="310" height="60" rx="12" fill="#b388ff" {...S} />
    <rect x="150" y="90" width="40" height="230" fill="#ffd740" {...S} strokeWidth={7} />
    <path d="M170 90 C 120 20 70 60 110 90 Z M 170 90 C 220 20 270 60 230 90 Z" fill="#ffd740" {...S} strokeWidth={7} />
  </Svg>
);
const Coffee = () => {
  const f = useCurrentFrame();
  return (
    <Svg w={300} h={340} vb="0 0 300 340">
      {[110, 170].map((x, i) => <path key={x} d={`M${x} 90 Q ${x + 20 * Math.sin(f / 5 + i)} 60 ${x} 30`} fill="none" stroke="#fff" strokeWidth={12} strokeLinecap="round" />)}
      <path d="M40 110 L 240 110 L 220 310 L 60 310 Z" fill="#fff" {...S} />
      <path d="M235 150 Q 300 150 285 200 Q 275 240 225 235" fill="none" {...S} />
      <rect x="55" y="170" width="170" height="60" fill="#8d6e63" {...S} strokeWidth={6} />
    </Svg>
  );
};
const Bomb = () => {
  const f = useCurrentFrame();
  return (
    <Svg w={320} h={340} vb="0 0 320 340">
      <circle cx="150" cy="200" r="120" fill="#37474f" {...S} />
      <rect x="125" y="60" width="60" height="40" rx="6" fill="#78909c" {...S} />
      <path d="M155 60 Q 180 20 230 30" fill="none" {...S} strokeWidth={8} />
      <circle cx="235" cy="28" r={18 + Math.sin(f) * 6} fill="#ffea00" {...S} strokeWidth={5} />
      <circle cx="100" cy="160" r="22" fill="#fff" opacity={0.5} />
    </Svg>
  );
};
const Key = () => (
  <Svg w={380} h={200} vb="0 0 380 200">
    <circle cx="80" cy="100" r="62" fill="#ffd54f" {...S} />
    <circle cx="80" cy="100" r="22" fill="#fff" {...S} strokeWidth={7} />
    <path d="M140 85 L 360 85 L 360 115 L 330 115 L 330 150 L 300 150 L 300 115 L 270 115 L 270 140 L 240 140 L 240 115 L 140 115 Z" fill="#ffd54f" {...S} />
  </Svg>
);

// Weltraum-Gegenstände kommen aus dem gemeinsamen Vorrat (furniture.tsx)
const SpaceThing: React.FC<{ kind: string }> = ({ kind }) => {
  const el = thing(comic, kind, useCurrentFrame() / 30);
  return el && <Svg w={420} h={360} vb="-210 -180 420 360">{el}</Svg>;
};

export const ITEMS = ["lunchbox", "chili", "food", "phone", "money", "heart", "broken_heart", "letter", "laptop", "cake", "ring",
  "trophy", "car", "skull", "gift", "coffee", "bomb", "key", "ship", "console", "laser", "helmet", "planet", "tape", "pizza"] as const;

export const Item: React.FC<{ kind: string; label?: string }> = ({ kind, label }) => {
  const lab = label ? (
    <div style={{ marginTop: 14, padding: "10px 22px", background: "#fff59d", border: `7px solid ${INK}`, borderRadius: 14, fontFamily: "var(--comic, Luckiest)", fontSize: 46, color: "#d50000", rotate: "-4deg", boxShadow: "7px 7px 0 rgba(0,0,0,0.25)", whiteSpace: "nowrap" }}>
      {label}
    </div>
  ) : null;
  let el: React.ReactNode;
  switch (kind) {
    case "lunchbox": return <Lunchbox w={560} label={label ? <div style={{ padding: "8px 18px", background: "#fff59d", border: `7px solid ${INK}`, borderRadius: 12, fontFamily: "var(--comic, Luckiest)", fontSize: 44, color: "#d50000", rotate: "-5deg", whiteSpace: "nowrap" }}>{label}</div> : undefined} />;
    case "chili": el = <div style={{ filter: STICKER }}><Chili size={340} /></div>; break;
    case "food": el = <Bowl w={480} />; break;
    case "phone": el = <Phone />; break;
    case "money": el = <Money />; break;
    case "heart": el = <Heart />; break;
    case "broken_heart": el = <Heart broken />; break;
    case "letter": el = <Letter />; break;
    case "laptop": el = <Laptop />; break;
    case "cake": el = <Cake />; break;
    case "ring": el = <Ring />; break;
    case "trophy": el = <Trophy />; break;
    case "car": el = <Car />; break;
    case "skull": el = <Skull />; break;
    case "gift": el = <Gift />; break;
    case "coffee": el = <Coffee />; break;
    case "bomb": el = <Bomb />; break;
    case "key": el = <Key />; break;
    default: el = <SpaceThing kind={kind} />;
  }
  return <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>{el}{lab}</div>;
};
