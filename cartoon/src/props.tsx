// Einfache Requisiten in dicker Konturlinie (eigener Stil, keine Fremd-Assets)
import React from "react";
import { useCurrentFrame, useVideoConfig, interpolate, Easing } from "remotion";
import { INK, STICKER } from "./kit";

const S = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };

export const Fridge: React.FC<{ x: number; y: number; openAt?: number; glow?: boolean }> = ({ x, y, openAt = 99, glow }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const open = interpolate(f / fps, [openAt, openAt + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.back(2)) });
  return (
    <div style={{ position: "absolute", left: x, top: y, filter: STICKER }}>
      <svg width={420} height={760} viewBox="0 0 420 760">
        <rect x="10" y="10" width="400" height="740" rx="40" fill="#e8f4ff" {...S} />
        <rect x="40" y="60" width="340" height="660" rx="16" fill="#fff6d6" {...S} />
        <line x1="40" y1="300" x2="380" y2="300" {...S} />
        <line x1="40" y1="500" x2="380" y2="500" {...S} />
        {/* Lunchbox im Fach */}
        <g transform="translate(120 205)">
          <rect x="0" y="0" width="180" height="90" rx="14" fill="#ff7043" {...S} strokeWidth={8} />
          <rect x="-8" y="-18" width="196" height="30" rx="10" fill="#ffab91" {...S} strokeWidth={8} />
          {glow && <circle cx="90" cy="40" r={120 + Math.sin(f / 3) * 10} fill="#fff59d" opacity={0.35 * open} />}
        </g>
        <rect x="80" y="380" width="90" height="100" rx="10" fill="#aed581" {...S} strokeWidth={7} />
        <rect x="230" y="560" width="110" height="140" rx="20" fill="#81d4fa" {...S} strokeWidth={7} />
      </svg>
      {/* Tür, klappt auf */}
      <svg width={420} height={760} viewBox="0 0 420 760" style={{ position: "absolute", left: 0, top: 0, transformOrigin: "0% 50%", rotate: `y ${-open * 105}deg` }}>
        <rect x="10" y="10" width="400" height="740" rx="40" fill="#cfe8ff" {...S} />
        <line x1="10" y1="260" x2="410" y2="260" {...S} />
        <rect x="340" y="90" width="26" height="120" rx="13" fill="#fff" {...S} strokeWidth={7} />
        <rect x="340" y="320" width="26" height="160" rx="13" fill="#fff" {...S} strokeWidth={7} />
        <circle cx="120" cy="140" r="26" fill="#ff5252" {...S} strokeWidth={6} />
        <rect x="160" y="400" width="80" height="60" rx="6" fill="#fff59d" {...S} strokeWidth={6} rotate="8" />
      </svg>
    </div>
  );
};

export const Lunchbox: React.FC<{ w?: number; label?: React.ReactNode; color?: string }> = ({ w = 560, label, color = "#ff7043" }) => (
  <div style={{ position: "relative", width: w, height: w * 0.62, filter: STICKER }}>
    <svg width={w} height={w * 0.62} viewBox="0 0 560 350">
      <rect x="20" y="90" width="520" height="240" rx="40" fill={color} {...S} />
      <rect x="6" y="40" width="548" height="80" rx="30" fill="#ffccbc" {...S} />
      <rect x="220" y="10" width="120" height="44" rx="18" fill="#fff" {...S} />
    </svg>
    {label && <div style={{ position: "absolute", left: 0, right: 0, top: w * 0.27, display: "flex", justifyContent: "center" }}>{label}</div>}
  </div>
);

export const Label: React.FC<{ lines: string[]; w?: number; bg?: string }> = ({ lines, w = 440, bg = "#fff59d" }) => (
  <div
    style={{
      width: w, padding: "18px 12px", background: bg, border: `8px solid ${INK}`, borderRadius: 14,
      fontFamily: "var(--comic, Luckiest)", color: "#d50000", textAlign: "center", fontSize: 50, lineHeight: 1.05, boxShadow: "8px 8px 0 rgba(0,0,0,0.25)",
    }}
  >
    {lines.map((l, i) => (
      <div key={i} style={i > 0 ? { fontSize: 38, color: INK } : {}}>{l}</div>
    ))}
  </div>
);

export const Chili: React.FC<{ size?: number; evil?: boolean }> = ({ size = 260, evil = true }) => {
  const f = useCurrentFrame();
  return (
    <svg width={size} height={size} viewBox="0 0 260 260" style={{ overflow: "visible" }}>
      <path d="M70 70 C 20 120 40 200 120 230 C 200 250 240 210 230 180 C 160 190 120 150 120 80 Z" fill="#ff1744" {...S} />
      <path d="M95 62 C 100 40 120 30 140 34 C 130 50 125 60 122 80 C 110 82 100 76 95 62 Z" fill="#43a047" {...S} strokeWidth={8} />
      {evil && (
        <g>
          <path d="M80 125 L 120 140" {...S} strokeWidth={9} />
          <path d="M175 150 L 140 150" {...S} strokeWidth={9} />
          <circle cx="104" cy="150" r={9} fill={INK} />
          <circle cx="160" cy="166" r={9} fill={INK} />
          <path d={`M105 190 Q 135 ${210 + Math.sin(f / 2) * 6} 175 192`} fill="none" {...S} strokeWidth={8} />
        </g>
      )}
    </svg>
  );
};

export const Flames: React.FC<{ w: number; h: number }> = ({ w, h }) => {
  const f = useCurrentFrame();
  const n = 7;
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ overflow: "visible" }}>
      {Array.from({ length: n }).map((_, i) => {
        const cx = (w / (n - 1)) * i;
        const hh = h * (0.6 + 0.4 * Math.abs(Math.sin(f / 3 + i * 1.7)));
        const ww = w / n * 1.3;
        return (
          <g key={i}>
            <path d={`M ${cx - ww / 2} ${h} Q ${cx - ww / 2} ${h - hh * 0.5} ${cx + Math.sin(f / 4 + i) * 20} ${h - hh} Q ${cx + ww / 2} ${h - hh * 0.5} ${cx + ww / 2} ${h} Z`} fill="#ff6d00" {...S} strokeWidth={8} />
            <path d={`M ${cx - ww / 4} ${h} Q ${cx - ww / 4} ${h - hh * 0.3} ${cx} ${h - hh * 0.55} Q ${cx + ww / 4} ${h - hh * 0.3} ${cx + ww / 4} ${h} Z`} fill="#ffea00" />
          </g>
        );
      })}
    </svg>
  );
};

export const Bowl: React.FC<{ w?: number }> = ({ w = 560 }) => (
  <svg width={w} height={w * 0.55} viewBox="0 0 560 310" style={{ overflow: "visible", filter: STICKER }}>
    <ellipse cx="280" cy="70" rx="260" ry="56" fill="#e65100" {...S} />
    <circle cx="200" cy="60" r="22" fill="#ffcc80" {...S} strokeWidth={6} />
    <circle cx="330" cy="72" r="18" fill="#ffcc80" {...S} strokeWidth={6} />
    <circle cx="270" cy="50" r="14" fill="#8bc34a" {...S} strokeWidth={6} />
    <path d="M20 70 Q 40 290 280 290 Q 520 290 540 70" fill="#4dd0e1" {...S} />
    <path d="M80 180 Q 280 230 480 180" fill="none" stroke="#fff" strokeWidth={14} strokeLinecap="round" opacity={0.6} />
  </svg>
);

export const MeetingTable: React.FC<{ x?: number }> = ({ x = 0 }) => (
  <svg width={1080} height={420} viewBox="0 0 1080 420" style={{ position: "absolute", left: x, top: 1420, filter: STICKER, overflow: "visible" }}>
    <path d="M-20 60 L 1100 60 L 1100 180 L -20 180 Z" fill="#a1887f" {...S} />
    <rect x="150" y="20" width="160" height="50" rx="8" fill="#fff" {...S} strokeWidth={7} />
    <rect x="760" y="10" width="90" height="60" rx="14" fill="#ffd54f" {...S} strokeWidth={7} />
    <path d="M850 25 Q 880 30 870 55" fill="none" {...S} strokeWidth={7} />
  </svg>
);

export const Whiteboard: React.FC<{ x: number; y: number }> = ({ x, y }) => {
  const f = useCurrentFrame();
  return (
    <svg width={560} height={360} viewBox="0 0 560 360" style={{ position: "absolute", left: x, top: y, filter: STICKER }}>
      <rect x="10" y="10" width="540" height="340" rx="20" fill="#fff" {...S} />
      <polyline points="60,280 160,220 250,250 340,150 460,80" fill="none" stroke="#2e7d32" strokeWidth={14} strokeLinecap="round" strokeLinejoin="round" />
      <text x="60" y="80" fontFamily="Luckiest" fontSize="52" fill={INK}>Q4 SYNERGY</text>
      <circle cx="460" cy="80" r={14 + Math.sin(f / 4) * 2} fill="#ff5252" />
    </svg>
  );
};

export const Clock: React.FC<{ x: number; y: number; speed?: number }> = ({ x, y, speed = 30 }) => {
  const f = useCurrentFrame();
  return (
    <svg width={170} height={170} viewBox="0 0 170 170" style={{ position: "absolute", left: x, top: y, filter: STICKER }}>
      <circle cx="85" cy="85" r="75" fill="#fff" {...S} />
      <line x1="85" y1="85" x2="85" y2="40" {...S} transform={`rotate(${f * speed} 85 85)`} />
      <line x1="85" y1="85" x2="120" y2="85" {...S} transform={`rotate(${f * speed / 12} 85 85)`} />
    </svg>
  );
};

export const Door: React.FC<{ x: number; y: number; text: string; color?: string }> = ({ x, y, text, color = "#7e57c2" }) => (
  <div style={{ position: "absolute", left: x, top: y, filter: STICKER }}>
    <svg width={330} height={640} viewBox="0 0 330 640">
      <rect x="10" y="10" width="310" height="620" rx="16" fill={color} {...S} />
      <circle cx="270" cy="340" r="18" fill="#ffd54f" {...S} strokeWidth={7} />
      <rect x="70" y="70" width="190" height="110" rx="12" fill="#fff" {...S} strokeWidth={8} />
      <text x="165" y="148" textAnchor="middle" style={{ fontFamily: "var(--comic, Luckiest)" }} fontSize="70" fill={INK}>{text}</text>
    </svg>
  </div>
);

export const Plant: React.FC<{ x: number; y: number; s?: number }> = ({ x, y, s = 1 }) => {
  const f = useCurrentFrame();
  return (
    <svg width={220 * s} height={360 * s} viewBox="0 0 220 360" style={{ position: "absolute", left: x, top: y, filter: STICKER, overflow: "visible" }}>
      <g transform={`rotate(${Math.sin(f / 18) * 3} 110 250)`}>
        <path d="M110 250 C 60 200 30 120 50 60 C 90 100 110 180 110 250 Z" fill="#66bb6a" {...S} strokeWidth={8} />
        <path d="M110 250 C 160 190 190 110 170 40 C 130 90 110 170 110 250 Z" fill="#81c784" {...S} strokeWidth={8} />
        <path d="M110 250 C 100 170 105 90 115 20 C 135 90 125 180 110 250 Z" fill="#43a047" {...S} strokeWidth={8} />
      </g>
      <path d="M50 240 L 170 240 L 150 350 L 70 350 Z" fill="#ff8a65" {...S} />
    </svg>
  );
};

export const Stamp: React.FC<{ text: string; color?: string; size?: number }> = ({ text, color = "#00c853", size = 170 }) => (
  <div
    style={{
      padding: "18px 44px", border: `14px solid ${INK}`, borderRadius: 30, background: color,
      fontFamily: "var(--comic, Luckiest)", fontSize: size, color: "#fff", WebkitTextStroke: `12px ${INK}`, paintOrder: "stroke fill",
      boxShadow: "16px 18px 0 rgba(0,0,0,0.3)", lineHeight: "var(--comic-line, 1.05)", fontWeight: "var(--comic-weight, 400)" as any, whiteSpace: "pre", textAlign: "center", direction: "var(--comic-dir, ltr)" as any,
    }}
  >
    {text}
  </div>
);
