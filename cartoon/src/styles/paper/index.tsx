// Papierfiguren: gebastelter Trickfilm aus ausgeschnittenem Papier, 12 Bewegungen pro Sekunde. Alles selbst gezeichnet.
import React from "react";
import { interpolate, random, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { SceneProps } from "../../Auto";
import { channelTag, fitSize, isRtl, upper } from "../../fonts";
import { at, circle, Props, star, thing } from "../../furniture";
import { StageW } from "../../kit";
import { Pt, shade, snap } from "../../puppet";
import { isShared, sharedSet } from "../../past";
import { bits, cleanWord, COMIC, expandRooms, StoryContext, useCaptionGroup, useStage, wrap } from "../../stage";
import type { Style } from "../types";
import { box, cut, paper as b, PEN, ribbon } from "./cut";
import { headAt, PaperToon } from "./figure";

const STEP = 12, FLOOR = 1190, FEET = 1440;
const PAL = ["#ff5a5f", "#ffc531", "#36b5a2", "#5a8dee", "#ff8fc0", "#fffaf0", "#a26be0"];
const WALL: Record<string, string> = { blue: "#8fc3cf", yellow: "#f0cd78", green: "#9ccb9c", red: "#e58a78", purple: "#b9a3dc", pink: "#efa9bd", teal: "#7fc4bb", orange: "#f0ad72", night: "#4a5590", gray: "#b3bcc4" };

const Set: React.FC<{ bg: string; kind: string; label?: string; t: number; SW: number }> = ({ bg, kind, label, t, SW }) => {
  const P = Props, cx = SW / 2, wide = SW > 1400, far = Math.min(cx - 170, 1000), c = WALL[bg] ?? WALL.blue, out = kind === "outside", night = bg === "night";
  // Kulissen klappen beim Schnitt nacheinander hoch wie im Papiertheater
  const up = (i: number, el: React.ReactElement) => { const k = snap(t - 0.02 - i * 0.05, 2.4, 9); return <g key={i} transform={`translate(0 ${(1 - k) * 330})`}>{el}</g>; };
  const wall = (i: number, el: React.ReactElement) => { const k = snap(t - i * 0.05, 2.2, 9); return <g key={`w${i}`} transform={`translate(0 ${(1 - k) * -420})`}>{el}</g>; };
  if (isShared(kind)) return sharedSet(b, b, kind, { SW, floor: FLOOR, t, bg, label });
  let w: React.ReactElement[] = [], f: React.ReactElement[] = [];
  switch (kind) {
    case "kitchen": w = [at(cx - 60, 560, P.window(b))]; f = [at(cx - 330, FLOOR + 20, P.counter(b, t)), at(cx + 390, FLOOR + 20, P.fridge(b), 1.1), ...(wide ? [at(cx - far, FLOOR + 20, P.shelf(b)), at(cx + far, FLOOR + 20, P.plant(b, t), 1.3)] : [])]; break;
    case "office": w = [at(cx - 150, 560, P.board(b)), at(cx + 330, 470, P.clock(b, t, 1.5))]; f = [at(cx + 330, FLOOR + 20, P.desk(b, t)), at(cx - 440, FLOOR + 20, P.plant(b, t), 1.25), ...(wide ? [at(cx - far, FLOOR + 20, P.shelf(b))] : [])]; break;
    case "meeting": w = [at(cx, 530, P.board(b), 1.15), at(cx - 440, 440, P.clock(b, t, 6), 0.9)]; f = [at(cx, FLOOR + 50, P.meeting(b, Math.min(SW - 40, 1250))), at(cx + (wide ? far : 470), FLOOR + 20, P.plant(b, t), 1.2)]; break;
    case "door": w = [at(cx - 380, 600, P.picture(b), 1.05)]; f = [at(cx + 40, FLOOR + 10, P.door(b, upper((label ?? "").slice(0, 4), "en")), 1.1), at(cx + 430, FLOOR + 20, P.plant(b, t), 1.1)]; break;
    case "home": w = [at(cx + 250, 540, P.window(b, night ? "#26346b" : "#bfe6f2", night)), at(cx - 270, 560, P.picture(b), 1.1)]; f = [at(cx - 60, FLOOR + 44, P.sofa(b, "#d1665a", "#b44f46"), 1.2), at(cx + 420, FLOOR + 20, P.lamp(b), 1.1), ...(wide ? [at(cx - far, FLOOR + 20, P.shelf(b)), at(cx + far, FLOOR + 20, P.plant(b, t), 1.4)] : [])]; break;
    case "outside": {
      const sun = night ? "#f6f3dc" : "#ffd76b";
      w = [<g>{!night && [...Array(12)].map((_, i) => <g key={i}>{cut([[-13, -132], [13, -132], [0, -200]], "#ffb64a", { o: [cx + 300, 400], rot: i * 30 + t * 8, lift: 0.5, w: 3 })}</g>)}{cut(circle(cx + 300, 400, 108, 108, 20), sun)}</g>,
        at(cx - 280 + Math.sin(t * 0.7) * 18, 400, P.cloud(b), 1.15), at(cx + 90 + Math.sin(t * 0.6 + 2) * 18, 590, P.cloud(b), 0.75)];
      f = [at(cx - 340, FLOOR + 20, P.house(b), 1.1), at(cx + 340, FLOOR + 20, P.house(b, "#c9a7dd", "#5b4a86"), 1.05), at(cx + 10, FLOOR + 20, P.tree(b, t), 1),
        ...(wide ? [at(cx - far, FLOOR + 20, P.house(b, "#8fd09a", "#3d6b52"), 1.1), at(cx + far, FLOOR + 20, P.tree(b, t), 1.5)] : []),
        <g>{[...Array(Math.ceil(SW / 76))].map((_, i) => { const x = i * 76 + 30; return Math.abs(x - cx) < 170 ? null : <g key={i}>{cut([[x - 24, FLOOR + 90], [x - 24, FLOOR - 40], [x, FLOOR - 74], [x + 24, FLOOR - 40], [x + 24, FLOOR + 90]], "#fdfaf2", { lift: 0.5, w: 2 })}</g>; })}</g>]; break;
    }
    case "party": w = [<g transform="translate(0 250)">{P.garland(b, SW, t)}</g>]; f = [-440, -290, 320, 460].map((x, i) => at(cx + x, 800 + (i % 2) * 90 + Math.sin(t * 1.3 + i) * 14, P.balloon(b, PAL[i], t + i), 1.1)); break;
  }
  return (
    <g>
      {cut(box(-40, -40, SW + 80, 2000), out ? (night ? "#4a5590" : "#9fd3e0") : c, { e: 0, lift: 0 })}
      {!out && kind !== "none" && [...Array(Math.ceil(SW / 170) + 1)].map((_, i) => <g key={i}>{cut([[i * 170 - 24, -30], [i * 170 + 34, -30], [i * 170 + 34, FLOOR], [i * 170 - 24, FLOOR]], shade(c, 0.16), { lift: 0.25, e: 0.3, w: 2 })}</g>)}
      {w.map((e, i) => wall(i, e))}
      {out ? <g>{cut([[-40, FLOOR], [SW * 0.25, FLOOR - 26], [SW * 0.5, FLOOR + 4], [SW * 0.78, FLOOR - 26], [SW + 40, FLOOR], [SW + 40, 1980], [-40, 1980]], "#7fb65d")}{cut([[cx - 130, FLOOR + 40], [cx + 130, FLOOR + 40], [cx + 420, 1980], [cx - 420, 1980]], "#e9d6b0", { lift: 0.4 })}</g>
        : <g>{cut([[-40, FLOOR], [SW * 0.3, FLOOR + 5], [SW * 0.7, FLOOR - 4], [SW + 40, FLOOR + 2], [SW + 40, 1980], [-40, 1980]], shade(c, -0.36))}{cut([[-40, FLOOR - 26], [SW + 40, FLOOR - 26], [SW + 40, FLOOR + 14], [-40, FLOOR + 14]], "#fffaf0", { lift: 0.5 })}{cut(circle(cx, FEET + 14, Math.min(SW * 0.46, 760), 130, 30), shade(c, 0.35), { lift: 0.5 })}</g>}
      {f.map((e, i) => up(i, e))}
    </g>
  );
};

// Schnipsel-Schrift: jeder Buchstabe auf eigenem Papier. Schriften, deren Zeichen zusammenhängen, bekommen ein Papier pro Wort.
const joined = (s: string) => /[\u0600-\u06ff\u0900-\u0dff]/.test(s);
const Letters: React.FC<{ text: string; size: number; seed: number; k?: (i: number) => number; lang: string }> = ({ text, size, seed, k = () => 1, lang }) => {
  const cols = ["#fffaf0", "#ffe14d", "#ff5a5f", "#36b5a2", PEN];
  const parts = joined(text) ? text.split(" ") : Array.from(text);
  return (
    <div style={{ display: "flex", direction: isRtl(lang) && joined(text) ? "rtl" : "ltr" }}>
      {parts.map((ch, i) => {
        if (ch === " ") return <div key={i} style={{ width: size * 0.35 }} />;
        const bg = cols[(i * 2 + seed) % 5], w = (100 / fitSize(ch, 9999, 100, lang)) * size * 0.86 + size * 0.24, h = size * 1.14;
        return (
          <svg key={i} width={w} height={h} style={{ overflow: "visible", marginLeft: i ? -size * 0.03 : 0, scale: `${Math.max(0, k(i))}`, rotate: `${(random(`r${seed}${i}`) - 0.5) * 15}deg` }}>
            {cut([[2, 4], [w / 2, 0], [w - 2, 3], [w, h / 2], [w - 2, h - 3], [w / 2, h], [3, h - 4], [0, h / 2]], bg, { j: size * 0.03, lift: 0.6 })}
            <text x={w / 2} y={h * 0.83} fontSize={size * 0.92} textAnchor="middle" style={COMIC} fill={bg === PEN ? "#ffe14d" : PEN}>{ch}</text>
          </svg>
        );
      })}
    </div>
  );
};
const wide = (text: string, max: number, width: number, lang: string) => Math.min(fitSize(text, max, width * 0.94, lang), width / (joined(text) ? 1 : Array.from(text).length * 0.45));

const Bubble: React.FC<{ text: string; head: Pt; SW: number; k: number; lang: string }> = ({ text, head, SW, k, lang }) => {
  const lines = wrap(upper(text, lang), text.length > 15 ? 14 : 18), size = fitSize(lines.join("\n"), 72, 620, lang), lh = size * 1.14;
  const w = Math.max(220, ...lines.map((l) => (100 / fitSize(l, 9999, 100, lang)) * size)) + 90, h = lines.length * lh + 60;
  const x = Math.max(w / 2 + 46, Math.min(SW - w / 2 - 46, head[0] + (head[0] > SW / 2 ? -90 : 90))), y = Math.max(250 + h / 2, Math.min(560, head[1] - 260 - h / 2));
  const bx = Math.max(x - w / 2 + 70, Math.min(x + w / 2 - 70, head[0])), l = x - w / 2, r = x + w / 2, u = y - h / 2, d = y + h / 2;
  const tip: Pt = [head[0] + (x - head[0]) * 0.15, Math.max(d + 30, head[1] - 190)];
  return (
    <g transform={`translate(${tip[0]} ${tip[1]}) scale(${k}) rotate(${(1 - k) * 20}) translate(${-tip[0]} ${-tip[1]})`}>
      {cut([[l + 30, u], [x, u - 6], [r - 30, u], [r, u + 30], [r + 4, y], [r, d - 30], [r - 30, d], [bx + 34, d], tip, [bx - 26, d], [l + 30, d], [l, d - 30], [l - 4, y], [l, u + 30]], "#fffaf0", { j: 3 })}
      {lines.map((s, i) => <text key={i} x={x} y={u + 30 + size * 0.86 + i * lh} style={COMIC} fontSize={size} textAnchor="middle" fill={PEN}>{s}</text>)}
    </g>
  );
};

const Scene: React.FC<SceneProps> = (p) => {
  const { sc, idx, lang } = p;
  const { t, real, SW, cx, dur, beat, ix, many, hasItem, actors } = useStage(p, STEP);
  const n = actors.length, solo = actors[0]?.close, s = solo ? 1.95 : n >= 3 ? 1.02 : 1.2, y = solo ? 1960 : FEET;
  const heads: Record<string, Pt> = {};
  actors.forEach((a) => { heads[a.a.id] = headAt(a, y, s); });
  const part = heads[sc.particles_actor ?? ""] ?? Object.values(heads)[0] ?? [cx, 700];
  const hit = t - beat, talker = sc.bubble ? heads[sc.bubble_actor ?? ""] : undefined, beside = !!talker && many, left = random(`w${idx}`) > 0.5;
  const plain = (a?: string) => upper(a ?? "", lang).replace(/[^\p{L}\p{N}]/gu, "");
  const word = sc.bubble && plain(sc.bubble) === plain(sc.word) ? "" : upper(sc.word ?? "", lang);
  const zoom = 1 + (real / dur) * 0.03 + (sc.punch && hit > 0 ? 0.08 * Math.exp(-hit * 4.5) : 0);
  const jig = Math.floor(t * 6), pic = (k: string, a: number) => (random(`${k}${jig}${idx}`) - 0.5) * a;   // Hand des Trickfilmers: alles sitzt nie ganz still
  const kind = sc.item ?? "none", ik = snap(t - 0.2), iy = many ? (n > 2 ? 1330 : 1240) : 1010;
  return (
    <>
      <svg width={SW} height={1920} viewBox={`0 0 ${SW} 1920`} style={{ position: "absolute", inset: 0, scale: `${zoom}`, transformOrigin: "50% 42%" }}>
        <g transform={solo ? `translate(${cx} 1000) scale(1.22) translate(${-cx} -1000)` : undefined}><Set bg={sc.bg} kind={sc.setting} label={sc.setting_label} t={solo ? t + 1 : t} SW={SW} /></g>
        {sc.burst && (solo || !many) && (() => { const c: Pt = solo ? [cx, 800] : [ix && hasItem ? ix : cx, 960], k = Math.max(0, snap(t - Math.min(beat, 0.25), 2, 7)) * (solo ? 1.35 : 0.74); return (
          <g>{cut(star(0, 0, 470 * k, 300 * k, 15), "#ffe14d", { o: c, rot: jig * 5, j: 6 })}{cut(star(0, 0, 380 * k, 240 * k, 13), "#ff8a3c", { o: c, rot: -jig * 6, j: 6 })}</g>); })()}
        {actors.map((a, i) => {
          const k = a.walking || a.a.enter === "left" || a.a.enter === "right" ? 1 : snap(t + 0.1 - i * 0.04, 2.3, 9);
          return <g key={a.a.id + i} transform={`translate(${pic(`x${i}`, 4)} ${(1 - k) * 700 + pic(`y${i}`, 3)}) rotate(${(1 - k) * (i % 2 ? 12 : -12) + pic(`r${i}`, 0.7)} ${a.x} ${FEET})`}><PaperToon st={a} t={t} y={y} s={s} /></g>;
        })}
        {hasItem && t > 0.18 && (
          <g transform={`translate(${ix} ${iy + (1 - ik) * -500}) scale(${many ? (n > 2 ? 0.55 : 0.72) : 1.02}) rotate(${Math.sin(t * 2.6) * 5 + pic("i", 2)})`}>
            {!many && <path d={`M0 -150 V -1600`} stroke="#fffaf0" strokeWidth={5} opacity={0.75} />}
            {thing(b, kind, t)}
            {sc.item_label && (() => { const l = upper(sc.item_label, lang), z = fitSize(l, 52, 400, lang), w = (100 / fitSize(l, 9999, 100, lang)) * z + 50; return <g transform="translate(0 212) rotate(-4)">{cut(box(-w / 2, -44, w, 88), "#ffe14d", { j: 3 })}<text y={z * 0.38} style={COMIC} fontSize={z} textAnchor="middle" fill={PEN}>{l}</text></g>; })()}
          </g>
        )}
        {bits(sc.particles ?? "none", sc.particles === "confetti" ? cx : part[0], sc.particles === "confetti" ? 900 : part[1], sc.particles === "confetti" ? t - beat : t - 0.1, SW, ({ x, y: py, rot, age, i, r }) =>
          sc.particles === "confetti" ? cut([[-20 - r * 12, -13], [20 + r * 12, -15], [18 + r * 12, 13], [-18 - r * 12, 15]], PAL[i % 7], { o: [x, py], rot, lift: 0.5, w: 2, j: 3 })
            : sc.particles === "tears" || sc.particles === "sweat" ? cut([[0, -30], [15, 2], [12, 20], [0, 26], [-12, 20], [-15, 2]], "#7fd0f0", { o: [x, py], rot: rot * 0.4, lift: 0.4, w: 2, j: 2 })
              : sc.particles === "steam" ? cut(circle(0, 0, 26 + age * 44, 24 + age * 36, 11), "#fffaf0", { o: [x, py], rot, lift: 0.5, w: 2 })
                : cut([[-11, -8], [9, -12], [12, 8], [-8, 11]], "#e0a126", { o: [x, py], rot, lift: 0.3, w: 1, j: 2 }))}
        {talker && t > 0.25 && <Bubble text={sc.bubble!} head={talker} SW={SW} k={Math.max(0, snap(t - 0.24))} lang={lang} />}
      </svg>
      {word && hit > 0 && (
        <div style={{ position: "absolute", left: beside ? (talker![0] > cx ? cx - SW * 0.28 : cx + SW * 0.28) : cx, top: beside ? 470 : sc.bubble ? 1290 : solo ? 330 : 420, translate: "-50% -50%", rotate: `${(left ? -5 : 5) + pic("w", 2)}deg` }}>
          <Letters text={word} size={wide(word, 150, beside ? 350 : 880, lang)} seed={idx} k={(i) => snap(hit - i * 0.035)} lang={lang} />
        </div>
      )}
    </>
  );
};

const Slip: React.FC<{ text: string; size: number; bg: string; fg?: string; rot?: number; lang: string }> = ({ text, size, bg, fg = PEN, rot = 0, lang }) => {
  const w = (100 / fitSize(text || " ", 9999, 100, lang)) * size + size * 0.42, h = size * 1.3;
  return <svg width={w} height={h} style={{ overflow: "visible", rotate: `${rot}deg`, flex: "none" }}>{cut([[0, 5], [w / 2, 0], [w, 4], [w - 3, h / 2], [w, h - 4], [w / 2, h], [2, h - 3], [4, h / 2]], bg, { j: 3 })}<text x={w / 2} y={h * 0.79} fontSize={size} textAnchor="middle" style={COMIC} fill={fg}>{text}</text></svg>;
};

const Captions: NonNullable<Style["Captions"]> = ({ words, from, hot, lang }) => {
  const g = useCaptionGroup(words, from), SW = React.useContext(StageW);
  if (!g) return null;
  const txt = g.group.map((w) => cleanWord(w.w, lang)), size = fitSize(txt.join("   "), 104, Math.min(SW - 210, 1300), lang);
  return (
    <div style={{ position: "absolute", left: 20, width: SW - 40, top: 1510, display: "flex", justifyContent: "center", alignItems: "center", gap: 12, direction: isRtl(lang) ? "rtl" : "ltr" }}>
      {txt.map((w, i) => {
        const age = g.t - g.group[i].s, cur = age >= 0 && g.t < g.group[i].e + 0.05, h = hot && hot.test(w);
        return <div key={i} style={{ scale: `${age >= 0 ? Math.max(0, snap(age + 0.05, 2.4, 10)) : 0}` }}><Slip text={w} size={size} bg={h ? "#ff5a5f" : cur ? "#ffe14d" : "#fffaf0"} fg={h ? "#fffaf0" : PEN} rot={(random(`${g.i}${i}`) - 0.5) * 6} lang={lang} /></div>;
      })}
    </div>
  );
};

const TopBar: NonNullable<Style["TopBar"]> = ({ sub, hideUntil }) => {
  const f = useCurrentFrame(), { fps, durationInFrames } = useVideoConfig(), SW = React.useContext(StageW), story = React.useContext(StoryContext), lang = story?.lang ?? "en";
  const k = snap(f / fps - hideUntil, 1.8, 6), L = SW - 120;
  return (
    <div style={{ position: "absolute", left: 60, width: L, top: 66, translate: `0 ${(1 - k) * -260}px` }}>
      <svg width={L} height={26} style={{ overflow: "visible", display: "block" }}>{cut([[0, 0], [L, 2], [L, 22], [0, 24]], "#fffaf0", { j: 2, lift: 0.6 })}{cut(ribbon([[4, 12], [Math.max(14, (L - 6) * (f / durationInFrames)), 12]], 15), "#ff5a5f", { j: 1, lift: 0.2, w: 1 })}</svg>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 22 }}><Slip text={channelTag(sub)} size={52} bg="#fffaf0" rot={-2} lang={lang} />{story?.partLabel && <Slip text={story.partLabel} size={52} bg="#ffe14d" rot={2} lang={lang} />}</div>
    </div>
  );
};

const TitleCard: NonNullable<Style["TitleCard"]> = ({ title, sub, part, end, lang }) => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), SW = React.useContext(StageW), t = Math.floor((f / fps) * STEP) / STEP;
  if (f / fps > end) return null;
  const k = snap(t + 0.08, 2.1, 8), out = interpolate(t, [end - 0.25, end], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const w = Math.min(SW - 100, 960), size = title.length > 90 ? 58 : title.length > 55 ? 66 : 80;
  const lines = wrap(upper(title, lang), Math.max(8, Math.floor((w - 110) / (size * 0.56)))), z = fitSize(lines.join("\n"), size, w - 100, lang), lh = z * 1.18, h = lines.length * lh + 190;
  const edge: Pt[] = [...Array(17)].map((_, i): Pt => [(w * (16 - i)) / 16, h - (i % 2 ? 0 : 16)]);   // unten abgerissen
  return (
    <svg width={w} height={h} style={{ overflow: "visible", position: "absolute", left: (SW - w) / 2, top: 1330 - h / 2, rotate: `${-1.5 + (1 - k) * -14}deg`, translate: `0 ${(1 - k) * 900 + out * 1100}px` }}>
      {cut([[0, 0], [w / 2, 4], [w, 0], [w + 3, h / 2], ...edge, [-3, h / 2]], "#fffaf0", { j: 3 })}
      {cut([[-70, -26], [70, -22], [66, 26], [-66, 22]], "#f1d98a", { o: [w / 2, 0], rot: 2, lift: 0.3, e: 0.3 })}
      <g transform="translate(34 40)"><foreignObject width={w - 68} height={110} style={{ overflow: "visible" }}><div style={{ display: "flex", justifyContent: "space-between" }}><Slip text={channelTag(sub)} size={44} bg="#ff5a5f" fg="#fffaf0" rot={-2} lang={lang} />{part && <Slip text={part} size={44} bg="#ffe14d" rot={2} lang={lang} />}</div></foreignObject></g>
      {lines.map((l, i) => <text key={i} x={isRtl(lang) ? w - 50 : 50} y={132 + z * 0.86 + i * lh} textAnchor="start" direction={isRtl(lang) ? "rtl" : "ltr"} style={COMIC} fontSize={z} fill={PEN}>{l}</text>)}
    </svg>
  );
};

// Papierstruktur einmal über dem ganzen Bild statt in jedem Teil: rendert etwa dreimal so schnell. Sie springt mit dem Legetrick-Takt weiter.
const Overlay: React.FC = () => {
  const SW = React.useContext(StageW), k = Math.floor(useCurrentFrame() / 5), o = (a: string) => Math.floor(random(`${a}${k}`) * 512);
  return (
    <>
      <div style={{ position: "absolute", inset: 0, backgroundImage: `url(${staticFile("paper/grain.png")})`, backgroundSize: "512px", backgroundPosition: `${o("gx")}px ${o("gy")}px` }} />
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(ellipse ${SW * 0.78}px 1250px at 45% 42%, rgba(42,20,32,0) 55%, rgba(42,20,32,0.42) 100%)` }} />
    </>
  );
};

export default { brush: b, Scene, Captions, TitleCard, TopBar, Overlay, flash: false, expand: expandRooms } satisfies Style;
