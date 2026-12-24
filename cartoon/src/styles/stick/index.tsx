// Strichmännchen: Räume mit Licht, Figuren mit Gelenken, am Ende Abstimmung A oder B. Alles selbst gezeichnet.
import React from "react";
import { interpolate, random, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { SceneProps } from "../../Auto";
import { channelTag, fitSize, isRtl, upper, wordColor, wordShift } from "../../fonts";
import { at, thing } from "../../furniture";
import { Comic, Particles, Pop, StageW } from "../../kit";
import type { Pt } from "../../puppet";
import { snap, shade } from "../../puppet";
import { cleanWord, COMIC, expandRooms, StoryContext, useCaptionGroup, useStage, wrap } from "../../stage";
import type { Style } from "../types";
import { headAt, Stick } from "./figure";
import { INK, ink } from "./ink";
import { FEET, Room, Speed, WALL } from "./room";

const YELLOW = "#ffe14d";

// Sprechblase mit Zipfel, der wirklich auf den Kopf der sprechenden Figur zeigt
const Bubble: React.FC<{ text: string; head: Pt; top: number; SW: number; k: number; lang: string }> = ({ text, head, top, SW, k, lang }) => {
  const lines = wrap(upper(text, lang), text.length > 15 ? 14 : 18), size = fitSize(lines.join("\n"), 74, 640, lang), lh = size * 1.12;
  const w = Math.max(220, ...lines.map((l) => (100 / fitSize(l, 9999, 100, lang)) * size)) + 90, h = lines.length * lh + 62;
  const x = Math.max(w / 2 + 50, Math.min(SW - w / 2 - 50, head[0] + (head[0] > SW / 2 ? -90 : 90)));
  const y = Math.max(top + h / 2, Math.min(560, head[1] - 210 - h / 2));
  const bx = Math.max(x - w / 2 + 70, Math.min(x + w / 2 - 70, head[0])), tip: Pt = [head[0] + (x - head[0]) * 0.15, Math.max(y + h / 2 + 26, head[1] - 130)];
  return (
    <g transform={`translate(${tip[0]} ${tip[1]}) scale(${k}) translate(${-tip[0]} ${-tip[1]})`}>
      <path d={`M${x - w / 2 + 50} ${y - h / 2} H ${x + w / 2 - 50} q 50 0 50 50 V ${y + h / 2 - 50} q 0 50 -50 50 H ${bx + 36} L ${tip[0]} ${tip[1]} L ${bx - 28} ${y + h / 2} H ${x - w / 2 + 50} q -50 0 -50 -50 V ${y - h / 2 + 50} q 0 -50 50 -50 Z`} fill="#fff" stroke={INK} strokeWidth={10} strokeLinejoin="round" />
      {lines.map((l, i) => <text key={i} x={x} y={y - h / 2 + 31 + size * 0.86 + i * lh} style={COMIC} fontSize={size} textAnchor="middle" fill={INK}>{l}</text>)}
    </g>
  );
};

const Scene: React.FC<SceneProps> = (p) => {
  const { sc, idx, lang } = p;
  const { t, f, fps, SW, cx, dur, beat, ix, many, hasItem, actors } = useStage(p);
  const n = actors.length, solo = actors[0]?.close;
  const scale = solo ? 2.2 : n >= 3 ? 1.04 : 1.24, y = solo ? 2030 : FEET;
  const heads: Record<string, Pt> = {};
  actors.forEach((a) => { heads[a.a.id] = headAt(a, y, scale); });
  const part = heads[sc.particles_actor ?? ""] ?? Object.values(heads)[0] ?? [cx, 700];
  const hit = t - beat;
  const kick = sc.punch && hit > 0 ? 0.09 * Math.exp(-hit * 4.5) : 0;
  const zoom = 1 + 0.12 * Math.exp(-t * 11) + (t / dur) * 0.035 + kick;
  const rock = sc.beat_sfx === "boom" && hit > 0 && hit < 0.5 ? (random(`k${f}`) - 0.5) * 34 * (1 - hit * 2) : 0;
  const itemK = snap(t - 0.22), left = random(`w${idx}`) > 0.5;
  const kind = sc.item ?? "none";
  const same = (a?: string) => upper(a ?? "", lang).replace(/[^\p{L}\p{N}]/gu, "");
  const word = sc.bubble && same(sc.bubble) === same(sc.word) ? "" : upper(sc.word ?? "", lang);   // nicht doppelt sagen
  const talker = sc.bubble ? heads[sc.bubble_actor ?? ""] : undefined;
  const beside = !!talker && many;   // Sprechblase über der einen, Comic-Wort über der anderen Figur
  const wsize = fitSize(word, 170, beside ? 440 : 660, lang);
  const wx = beside ? (talker![0] > cx ? cx - SW * 0.27 : cx + SW * 0.27) : cx + (left ? -1 : 1) * wordShift(word, wsize, lang, SW, Math.min(190, SW * 0.2));
  return (
    <>
      <div style={{ position: "absolute", inset: 0, scale: `${zoom}`, translate: `${rock}px ${rock * 0.7}px`, transformOrigin: "50% 42%" }}>
        <svg width={SW} height={1920} viewBox={`0 0 ${SW} 1920`} style={{ position: "absolute", inset: 0 }}>
          <g transform={solo ? `translate(${cx} 1000) scale(1.3) translate(${-cx} -1000)` : undefined}>
              <Room bg={sc.bg} kind={sc.setting} label={sc.setting_label} t={t} SW={SW} close={!!solo} uid={`r${idx}`} /></g>
          {solo && <rect x={-60} y={-60} width={SW + 120} height={2040} fill={shade(WALL[sc.bg] ?? WALL.blue, -0.15)} opacity={0.42} />}{/* Raum tritt zurück; ein Weichzeichner wäre 4-mal so langsam */}
          {sc.burst && <Speed SW={SW} f={f} c={WALL[sc.bg] ?? WALL.blue} />}
          <defs><radialGradient id={`glow${idx}`}><stop offset="0.35" stopColor="#fff3c9" stopOpacity={0.6} /><stop offset="1" stopColor="#fff3c9" stopOpacity={0} /></radialGradient></defs>
          {actors.map((a, i) => <Stick key={a.a.id + i} st={a} t={t} y={y} s={scale} uid={`f${idx}_${i}`} />)}
          {hasItem && t > 0.2 && (
            <g transform={`translate(${ix} ${(many ? (n > 2 ? 1330 : 1230) : 1010) + Math.sin(t * 3) * 10}) scale(${Math.max(0, itemK) * (many ? (n > 2 ? 0.55 : 0.72) : 1)}) rotate(${Math.sin(t * 2.6) * 4})`}>
              {!many && <ellipse cx="0" cy="400" rx={150 - Math.sin(t * 3) * 8} ry={20} fill="#000" opacity={0.25} />}
              <ellipse rx={290} ry={250} fill={`url(#glow${idx})`} />{thing(ink, kind, t)}
              {sc.item_label && (() => { const l = upper(sc.item_label, lang), s = fitSize(l, 52, 400, lang), w = (100 / fitSize(l, 9999, 100, lang)) * s + 46; return at(0, 210, <g><rect x={-w / 2} y={-44} width={w} height={86} rx={14} fill={YELLOW} stroke={INK} strokeWidth={9} /><text y={s * 0.38} style={COMIC} fontSize={s} textAnchor="middle" fill={INK}>{l}</text></g>, 1, -4); })()}
            </g>
          )}
        </svg>
        {sc.particles && sc.particles !== "none" && (
          <Particles kind={sc.particles as any} x={sc.particles === "confetti" ? cx : part[0]} y={sc.particles === "confetti" ? 700 : part[1] - (sc.particles === "steam" ? 110 : sc.particles === "crumbs" ? -48 : 10) * scale}
            from={sc.particles === "confetti" ? beat : 0.1} count={sc.particles === "confetti" ? 70 : sc.particles === "tears" ? 26 : 10} spread={0.8} />
        )}
      </div>
      {talker && t > 0.25 && (
        <svg width={SW} height={1920} style={{ position: "absolute", inset: 0 }}><Bubble text={sc.bubble!} head={talker} top={250} SW={SW} lang={lang} k={Math.max(0, snap(t - 0.28))} /></svg>
      )}
      {word && (
        <Pop at={beat} x={wx} y={beside ? 480 : sc.bubble ? 1290 : solo ? 330 : 440} rot={left ? -9 : 9} wobble={5} damping={6}>
          <Comic size={wsize} stroke={22} color={wordColor(idx, sc.bg)}>{word}</Comic>
        </Pop>
      )}
    </>
  );
};

const Captions: NonNullable<Style["Captions"]> = ({ words, from, hot, lang }) => {
  const g = useCaptionGroup(words, from), SW = React.useContext(StageW), story = React.useContext(StoryContext);
  if (!g || (story?.choiceStart != null && g.t >= story.choiceStart)) return null;
  const k = snap(g.t - g.group[0].s + 0.05, 2.4, 10), txt = g.group.map((w) => cleanWord(w.w, lang)), cjk = lang === "ja" || lang === "zh";
  const size = fitSize(txt.join(cjk ? "" : " "), 122, Math.min(SW - 170, 1300), lang);
  return (
    <div style={{ position: "absolute", left: 30, width: SW - 60, top: 1500, height: 170, display: "flex", justifyContent: "center", alignItems: "center", gap: cjk ? "0 4px" : "0 26px", direction: isRtl(lang) ? "rtl" : "ltr", scale: `${0.7 + 0.3 * k}` }}>
      {txt.map((w, i) => {
        const on = g.t >= g.group[i].s, cur = on && g.t < g.group[i].e + 0.05;
        return <Comic key={i} size={size} stroke={20} color={(hot && hot.test(w)) || cur ? YELLOW : "#fff"} style={{ opacity: on ? 1 : 0, translate: `0 ${cur ? -8 : 0}px` }}>{w}</Comic>;
      })}
    </div>
  );
};

const chip = (bg: string): React.CSSProperties => ({ background: bg, border: `9px solid ${INK}`, borderRadius: 24, ...COMIC, whiteSpace: "nowrap", lineHeight: 1 });

const TopBar: NonNullable<Style["TopBar"]> = ({ sub, hideUntil }) => {
  const f = useCurrentFrame(), { fps, durationInFrames } = useVideoConfig(), SW = React.useContext(StageW), part = React.useContext(StoryContext)?.partLabel;
  const k = spring({ frame: f - Math.round(hideUntil * fps), fps, config: { damping: 12 } });
  return (
    <div style={{ position: "absolute", left: 56, width: SW - 112, top: 78, display: "flex", justifyContent: "space-between", alignItems: "center", translate: `0 ${(1 - k) * -220}px` }}>
      <div style={{ ...chip("#17131a"), color: "#fff", fontSize: 50, padding: "20px 28px 14px", position: "relative", overflow: "hidden" }}>{channelTag(sub)}
        <div style={{ position: "absolute", left: 0, bottom: 0, height: 9, width: `${(f / durationInFrames) * 100}%`, background: "#ff4b3e" }} /></div>
      {part && <div style={{ ...chip(YELLOW), color: INK, fontSize: 50, padding: "20px 28px 14px" }}>{part}</div>}
    </div>
  );
};

const TitleCard: NonNullable<Style["TitleCard"]> = ({ title, sub, part, end, lang }) => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), SW = React.useContext(StageW), t = f / fps;
  if (t > end) return null;
  const k = spring({ frame: f, fps, config: { damping: 11, stiffness: 170 } }), out = interpolate(t, [end - 0.2, end], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const w = Math.min(SW - 90, 980), size = title.length > 90 ? 58 : title.length > 55 ? 68 : 82;
  return (
    <div style={{ position: "absolute", left: SW / 2, top: 1330, width: w, translate: "-50% -50%", scale: `${k * (1 - out)}`, rotate: `${-1.5 + (1 - k) * 9}deg`, background: "#fff", border: `12px solid ${INK}`, borderRadius: 40, padding: "36px 40px 34px", boxShadow: "0 18px 0 rgba(0,0,0,0.35)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 22 }}>
        <span style={{ ...chip("#ff4b3e"), color: "#fff", fontSize: 42, padding: "14px 22px 8px", borderWidth: 7 }}>{channelTag(sub)}</span>
        {part && <span style={{ ...chip(YELLOW), color: INK, fontSize: 42, padding: "14px 22px 8px", borderWidth: 7 }}>{part}</span>}
      </div>
      <div style={{ ...COMIC, direction: isRtl(lang) ? "rtl" : "ltr", fontSize: size, lineHeight: "var(--comic-line, 1.08)" as any, color: INK }}>{upper(title, lang)}</div>
    </div>
  );
};

// Schluss des letzten Parts: die Zuschauer entscheiden (Antwort in die Kommentare)
const Choice: React.FC = () => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), SW = React.useContext(StageW), s = React.useContext(StoryContext);
  if (!s?.choice || s.choiceStart == null) return null;
  const t = f / fps - s.choiceStart;
  if (t < 0) return null;
  const a = snap(t, 2.2, 8), b = snap(t - 0.25, 2.4, 7), c = snap(t - 0.45, 2.4, 7), wide = Math.min(SW - 70, 1040), pick = Math.floor(t * 2.6) % 2;
  const lang = s.lang ?? "en";
  const btn = (n: string, text: string, col: string, k: number, on: boolean) => (
    <div style={{ ...chip(col), borderWidth: 12, borderRadius: 40, width: (wide - 34) / 2, height: 196, display: "flex", alignItems: "center", gap: 20, padding: "0 24px", scale: `${Math.max(0, k) * (on && t > 1 ? 1.045 : 1)}`, boxShadow: `0 14px 0 ${INK}` }}>
      <div style={{ width: 112, height: 112, flex: "none", borderRadius: "50%", background: "#fff", border: `10px solid ${INK}`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 84, color: INK, paddingTop: 12, boxSizing: "border-box" }}>{n}</div>
      <Comic size={fitSize(text, 78, wide / 2 - 240, lang)} stroke={14}>{text}</Comic>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: (SW - wide) / 2, width: wide, top: 1130, display: "flex", flexDirection: "column", alignItems: "center", gap: 40 }}>
      <div style={{ scale: `${Math.max(0, a)}`, rotate: "-2deg", ...chip(YELLOW), borderWidth: 12, borderRadius: 34, color: INK, padding: "30px 40px 18px", fontSize: fitSize(s.choice.q, 82, wide - 110, lang), whiteSpace: "nowrap" }}>{s.choice.q}</div>
      <div style={{ display: "flex", gap: 34 }}>{btn("A", s.choice.a, "#e5392f", b, pick === 0)}{btn("B", s.choice.b, "#2f7de5", c, pick === 1)}</div>
    </div>
  );
};

const Overlay: React.FC = () => {
  const SW = React.useContext(StageW);
  return (
    <>
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(ellipse ${SW * 0.72}px 1150px at 50% 44%, rgba(8,6,16,0) 55%, rgba(8,6,16,0.55) 100%)` }} />
      <Choice />
    </>
  );
};

export default { brush: ink, Scene, Captions, TitleCard, TopBar, Overlay, flash: false, expand: expandRooms } satisfies Style;
