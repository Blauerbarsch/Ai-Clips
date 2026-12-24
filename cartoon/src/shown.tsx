// Eigens für die Story gezeichnete Dinge (rvf/things.py): freigestelltes Bild, das sich im Video bewegt. Gilt für alle Stile.
import React from "react";
import { Img, random, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { SceneProps } from "./Auto";
import { fitSize, upper, wordColor } from "./fonts";
import { Comic, comic, INK, Pop, StageW, STICKER } from "./kit";
import { stock } from "./stock";
import { StyleContext } from "./styles";

// src = eigenes Bild, sonst stock = Ding aus dem festen Vorrat (stock.tsx), tint = Farbe des Materials
export type Shown = { src?: string; stock?: string; tint?: string; w: number; h: number; move?: string };

const snap = (t: number) => (t <= 0 ? 0 : 1 - Math.exp(-7 * t) * Math.cos(11 * t));
const ease = (x: number) => { const k = Math.max(0, Math.min(1, x)); return k * k * (3 - 2 * k); };

/** Lage zur Zeit t: Verschiebung in Bildpunkten, Drehung in Grad, Größe, gap = wie weit das Ding auseinanderbricht (0..1) */
const moveAt = (move: string, t: number, dur: number, beat: number, SW: number) => {
  const p = { x: 0, y: Math.sin(t * 3) * 8, r: Math.sin(t * 2.6) * 3, k: Math.max(0, snap(t + 0.08)), gap: 0 };
  const buzz = (a: number) => (random(`b${Math.floor(t * 30)}`) - 0.5) * a;
  switch (move) {
    case "launch": {  // erst zittern, dann abheben
      const from = beat * 0.7, go = Math.max(0, (t - from) / Math.max(0.5, dur - from));   // oben erst zum Schluss der Szene
      return { ...p, x: buzz(go ? 10 : 16), y: 140 - 1150 * go * go, r: buzz(1.2) };
    }
    case "fly": return { ...p, x: Math.sin(t * 1.6) * 60, y: 300 * (1 - ease(t / 1.1)) + Math.sin(t * 3) * 26, r: Math.sin(t * 1.6 + 1) * 6 };
    case "drive": return { ...p, k: 1, x: -SW * 0.45 * (1 - ease(t / Math.min(1.1, dur * 0.6))) + Math.max(0, t - 1.4) * 22, y: -Math.abs(Math.sin(t * 9)) * 16, r: Math.sin(t * 9) * 1.6 };
    case "spin": return { ...p, r: t * 130 };
    case "fall": {
      const d = Math.min(1, t / 0.45), after = Math.max(0, t - 0.45);
      return { ...p, k: 1, y: -900 * (1 - d * d) - Math.abs(Math.sin(after * 8)) * 120 * Math.exp(-after * 4), r: 10 * Math.exp(-after * 3) * Math.cos(after * 9) };
    }
    case "shake": return { ...p, x: buzz(26), y: buzz(18), r: buzz(7) };
    case "grow": return { ...p, k: 0.3 + 0.85 * ease(t / Math.max(0.8, dur * 0.75)) };
    case "break": return { ...p, x: t < beat ? buzz(14 * (t / beat)) : 0, y: 0, r: 0, gap: ease((t - beat) / 0.5) };
    default: return p;
  }
};

const Fire: React.FC<{ t: number; w: number; on: number }> = ({ t, w, on }) => {
  const f = Math.floor(t * 15), flame = (s: number, c: string, i: number) => {
    const h = w * (1.5 + random(`f${f}${i}`) * 0.5) * s * on, b = w * 0.5 * s;
    return <path d={`M${-b} 0 Q ${-b * 1.1} ${h * 0.55} ${(random(`x${f}${i}`) - 0.5) * b} ${h} Q ${b * 1.1} ${h * 0.55} ${b} 0 Z`} fill={c} />;
  };
  return <g>{flame(1, "#ff5a1f", 0)}{flame(0.68, "#ffb300", 1)}{flame(0.38, "#fff6c2", 2)}</g>;
};
const Smoke: React.FC<{ t: number; SW: number; y: number }> = ({ t, SW, y }) => (
  <g>{Array.from({ length: 22 }, (_, i) => {
    const age = t - i * 0.07;
    if (age <= 0) return null;
    const side = i % 2 ? 1 : -1, far = 1 - Math.exp(-age * 1.6);
    return <circle key={i} cx={SW / 2 + side * far * SW * (0.12 + random(`s${i}`) * 0.4)} cy={y - far * random(`y${i}`) * 120} r={30 + far * (70 + random(`r${i}`) * 70)} fill={i % 3 ? "#eceff1" : "#cfd8dc"} />;
  })}</g>
);

export const ShownThing: React.FC<SceneProps> = ({ sc, cast, idx, lang }) => {
  const SW = React.useContext(StageW), style = React.useContext(StyleContext), { fps } = useVideoConfig(), t = useCurrentFrame() / fps;
  const s = sc.shown!, dur = sc.end - sc.start, beat = Math.min(dur - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * dur)), move = s.move ?? "none";
  const people = style.viewer ? sc.actors.filter((a) => a.id !== (cast.me ? "me" : Object.keys(cast)[0])) : sc.actors;
  const n = people.length, close = !n && dur > 3.4 && !["launch", "drive", "fall", "break", "grow"].includes(move) && t > dur * 0.55;
  const [bw, bh] = n > 1 ? [560, 430] : n ? [560, 640] : [Math.min(SW - 120, 1300), 900];
  const fit = Math.min(bw / s.w, bh / s.h) * (close ? 1.45 : 1), w = s.w * fit, h = s.h * fit;
  const x = n === 1 ? SW / 2 + Math.sign(sc.item_x || 1) * Math.min(SW * 0.21, 600) : SW / 2, stands = !["fly", "spin"].includes(move) && sc.setting !== "space" && !close;
  // Dinge stehen am Boden, die Unterkante bleibt über den Untertiteln
  const y = stands ? 1395 - h / 2 : n ? 1100 : 900;
  const m = moveAt(move, t, dur, beat, SW), label = sc.item_label ? upper(sc.item_label, lang) : "", size = fitSize(label, n ? 50 : 84, n ? 420 : SW - 260, lang);
  const Pic = s.stock ? <svg width={w} height={h} viewBox={`${-s.w / 2} ${-s.h / 2} ${s.w} ${s.h}`} style={{ display: "block", overflow: "visible", filter: style.brush ? undefined : STICKER }}>{stock(style.brush ?? comic, s.stock, t, s.tint)}</svg>
    : <Img src={staticFile(s.src!)} style={{ width: w, height: h, display: "block" }} />;
  const half = (side: -1 | 1) => (
    <div key={side} style={{ position: "absolute", inset: 0, clipPath: side < 0 ? "polygon(0 0, 56% 0, 44% 30%, 57% 55%, 45% 78%, 53% 100%, 0 100%)" : "polygon(56% 0, 100% 0, 100% 100%, 53% 100%, 45% 78%, 57% 55%, 44% 30%)",
      transform: `translate(${side * m.gap * w * 0.05}px, ${m.gap * m.gap * h * 0.12}px) rotate(${side * m.gap * 13}deg)`, transformOrigin: "50% 100%" }}>
      {Pic}
    </div>
  );
  return (
    <div style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      {move === "launch" && <svg width={SW} height={1920} style={{ position: "absolute", inset: 0 }}><Smoke t={t - 0.15} SW={SW} y={y + 140 + h / 2 + 90} /></svg>}
      {stands && !["launch", "fall"].includes(move) && <div style={{ position: "absolute", left: x + m.x - w * 0.46 * m.k, top: 1395 - w * 0.05, width: w * 0.92 * m.k, height: w * 0.1, borderRadius: "50%", background: "rgba(20,12,30,0.28)" }} />}
      <div style={{ position: "absolute", left: x - w / 2 + m.x, top: y - h / 2 + m.y, width: w, height: h, transform: `rotate(${m.r}deg) scale(${m.k})` }}>
        {move === "launch" && <svg width={w} height={h} style={{ position: "absolute", inset: 0, overflow: "visible" }}><g transform={`translate(${w / 2} ${h * 0.84})`}><Fire t={t} w={Math.min(w * 0.5, h * 0.26)} on={t > 0.25 ? 1 : 0} /></g></svg>}
        {move === "break" && m.gap > 0 ? [half(-1), half(1)] : <div style={{ position: "absolute", inset: 0 }}>{Pic}</div>}
      </div>
      {!n && sc.word && ( // sonst läge das Comic-Wort der Szene hinter dem Ding
        <Pop at={beat} x={SW / 2 + (idx % 2 ? -1 : 1) * SW * 0.08} y={430} rot={idx % 2 ? -8 : 8} wobble={6} damping={6}>
          <Comic size={fitSize(upper(sc.word, lang), 170, SW - 300, lang)} color={wordColor(idx, sc.bg)}>{upper(sc.word, lang)}</Comic>
        </Pop>
      )}
      {label && t > 0.35 && (
        <div style={{ position: "absolute", left: x, top: n ? 1395 : 1330, translate: "-50% -50%", rotate: `${idx % 2 ? 3 : -3}deg`, scale: `${snap(t - 0.35)}`, background: "#ffe14d", border: `8px solid ${INK}`, borderRadius: 18, padding: "12px 28px 6px", whiteSpace: "nowrap", fontFamily: "var(--comic)", fontSize: size, lineHeight: 1.1, color: INK }}>{label}</div>
      )}
    </div>
  );
};
