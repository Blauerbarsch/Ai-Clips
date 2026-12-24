// Schatten-Horror: Silhouetten, eine Lichtquelle, leuchtende Augen, und der Wandschatten macht nicht immer mit. Alles selbst gezeichnet.
import React from "react";
import { interpolate, random, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { SceneProps } from "../../Auto";
import { channelTag, fitSize, isRtl, upper } from "../../fonts";
import { thing } from "../../furniture";
import { Comic, StageW } from "../../kit";
import { FEAR, mix, poseAt, Pt, RAGE, shade, snap } from "../../puppet";
import { bits, cleanWord, COMIC, expandRooms, StoryContext, useCaptionGroup, useStage, wrap } from "../../stage";
import type { Style } from "../types";
import { DARK, Glow, mainHand, poseOfShadow, Shape } from "./figure";
import { dim, FEET, flicker, FLOOR, Fog, LIGHT, mixc, Place } from "./room";

const RED = "#ff4a3a";

const Bubble: React.FC<{ text: string; head: Pt; SW: number; k: number; lang: string; c: string }> = ({ text, head, SW, k, lang, c }) => {
  const lines = wrap(upper(text, lang), text.length > 15 ? 14 : 18), size = fitSize(lines.join("\n"), 72, 620, lang), lh = size * 1.14;
  const w = Math.max(220, ...lines.map((l) => (100 / fitSize(l, 9999, 100, lang)) * size)) + 80, h = lines.length * lh + 52;
  const x = Math.max(w / 2 + 46, Math.min(SW - w / 2 - 46, head[0] + (head[0] > SW / 2 ? -90 : 90))), y = Math.max(250 + h / 2, Math.min(560, head[1] - 190 - h / 2)), l = x - w / 2, r = x + w / 2, u = y - h / 2, d = y + h / 2;
  const bx = Math.max(l + 70, Math.min(r - 70, head[0]));
  return (
    <g opacity={Math.min(1, k * 1.4)} transform={`translate(0 ${(1 - k) * 26})`}>
      <path d={`M${l} ${u + 10} L ${x} ${u - 5} L ${r} ${u + 6} L ${r - 6} ${d} L ${bx + 34} ${d - 3} L ${head[0] + (x - head[0]) * 0.12} ${Math.max(d + 26, head[1] - 130)} L ${bx - 14} ${d} L ${l + 7} ${d - 6} Z`} fill={DARK} fillOpacity={0.93} stroke={c} strokeWidth={5} strokeLinejoin="round" />
      {lines.map((s, i) => <text key={i} x={x} y={u + 26 + size * 0.86 + i * lh} style={COMIC} fontSize={size} textAnchor="middle" fill="#f3f6ff">{s}</text>)}
    </g>
  );
};

const Scene: React.FC<SceneProps> = (p) => {
  const { sc, cast, idx, lang } = p;
  const { t, f, SW, cx, dur, beat, ix, many, hasItem, actors } = useStage(p);
  const n = actors.length, solo = actors[0]?.close, id = `s${idx}`, L = LIGHT[sc.bg] ?? LIGHT.blue, order = Object.keys(cast);
  const hit = t - beat, s = solo ? 1.95 : n >= 3 ? 0.98 : 1.12;
  const fig = actors.map((a) => {
    const i = order.indexOf(a.a.id), r = poseOfShadow(a, i);
    // Nahaufnahme: Kopf immer auf gleicher Höhe, egal wie groß die Figur ist
    const y = solo ? 850 - poseOfShadow(a, i, { ...a.pose, lift: 0, crouch: 0 }).head[1] * s : FEET;
    return { a, i, r, y, rim: mixc(a.cast.color, L, 0.35), head: [a.x + r.head[0] * s, y + r.head[1] * s] as Pt };
  });
  const by = (k?: string) => fig.find((q) => q.a.a.id === k);
  const talker = sc.bubble ? by(sc.bubble_actor) : undefined, part = by(sc.particles_actor) ?? fig[0], beside = !!talker && many;
  const plain = (a?: string) => upper(a ?? "", lang).replace(/[^\p{L}\p{N}]/gu, "");
  const word = sc.bubble && plain(sc.bubble) === plain(sc.word) ? "" : upper(sc.word ?? "", lang);
  const scare = hit > 0 ? Math.exp(-hit * 4) : 0, loud = sc.burst || sc.punch;
  const zoom = 1.02 + (t / dur) * 0.07 + (loud ? scare * 0.1 : 0);
  const q = (k: string, w: number) => (random(`${k}${Math.floor(f / 2)}`) - 0.5) * w * (loud ? scare : 0);
  const fl = flicker(t, id), cutIn = Math.min(1, 0.5 + t * 7), ik = snap(t - 0.22, 2, 8), kind = sc.item ?? "none";
  const bolt = loud && hit > 0 && hit < 0.32 ? [1, 0.2, 0.9, 0.35, 0.6, 0.3, 0.2, 0.1, 0.1, 0][Math.floor(hit * 30)] : 0;
  const out = sc.setting === "outside";
  const edge = (c: string, o: number) => mixc(DARK, c, (0.35 + 0.6 * fl) * o);   // Lichtkante flackert mit
  // Der Wandschatten hinkt hinterher. Im Schreckmoment (front) löst er sich von der Wand, wächst und bekommt Krallen und Augen.
  const wallShadow = (front: boolean) => fig.map(({ a, i, y }) => {
    const bad = hit > 0 && (loud || RAGE.has(a.face) || FEAR.has(a.face)) ? Math.min(1, snap(hit - 0.08, 1.2, 5)) : 0;
    if (front && bad < 0.02) return null;
    const own = mix(a.pose, poseAt("Whatever", "Awe", "idle", t * 0.6 + 3, `w${id}`, 0, 1), 0.25);
    const r = poseOfShadow(a, i, mix(own, { ...own, aL: -118, eL: -48, aR: 118, eR: 48, shrug: 40 }, bad));
    const side = a.x > cx || (a.x === cx && idx % 2) ? 1 : -1, x = a.x + side * Math.min(SW, 1200) * (solo ? 0.31 : 0.1), gy = solo ? y - 40 : FLOOR + 30;
    // nur so groß, dass der Kopf mit den Augen im Bild bleibt
    const k = Math.min(s * (1.34 + bad * 0.3), (gy - (solo ? 640 : 330)) / Math.max(1, -r.head[1]));
    // Deckende Farben statt Weichzeichner und Durchsichtigkeit: beides zusammen kostete über die Hälfte der Renderzeit
    const shape = (tone: number, z: number, dx: number) => { const c = mixc("#04060b", L, tone); return (
      <g transform={`translate(${x + dx} ${gy}) scale(${k * z} ${k * z * (1 + bad * 0.05)}) skewX(${side * 4})`} fill={c} color={c}><Shape st={{ ...a, a: { ...a.a, body: "Shirt" } }} idx={i} claw={0.25 + bad} r={r} t={t} /></g>
    ); };
    return (
      <g key={a.a.id}>
        {shape(front ? 0.17 : 0.09, 1.03, side * 9)}{shape(front ? 0.1 : 0.04, 1, 0)}
        {front && bad > 0.4 && <g transform={`translate(${x} ${gy}) scale(${k} ${k * (1 + bad * 0.05)}) skewX(${side * 4})`}><g fill={RED} transform={`translate(${r.head[0]} ${r.head[1]}) rotate(${r.headRot})`}><path d="M-46 -22 L -14 -4 L -40 4 Z M46 -22 L 14 -4 L 40 4 Z" /></g></g>}
      </g>
    );
  });
  return (
    <>
      <svg width={SW} height={1920} viewBox={`0 0 ${SW} 1920`} style={{ position: "absolute", inset: 0, scale: `${zoom}`, translate: `${q("x", 46) + Math.sin(t * 0.9) * 5}px ${q("y", 34)}px`, transformOrigin: "50% 40%", background: DARK }}>
        <g transform={solo ? `translate(${cx} 1000) scale(1.2) translate(${-cx} -1000)` : undefined}><Place kind={sc.setting} bg={sc.bg} label={sc.setting_label} t={t} SW={SW} id={id} wall={!out && wallShadow(false)} /></g>
        {wallShadow(true)}
        <Fog t={t} SW={SW} id={id} y={FLOOR - 10} />
        {fig.map(({ a, i, r, y, rim }) => (
          <g key={a.a.id} transform={`translate(${a.x} ${y}) scale(${s * (1 + a.squash)} ${s * (1 - a.squash)})`}>
            {!solo && <ellipse cx="0" cy="4" rx={150} ry={20} fill="#000" opacity={0.6} />}
            <g><g transform="translate(-5 -4)" fill={edge(rim, 1)} color={edge(rim, 1)}><Shape st={a} idx={i} claw={i === 1 ? 0.7 : 0} r={r} t={t} /></g><g transform="translate(5 -3)" fill={edge(L, 0.75)} color={edge(L, 0.75)}><Shape st={a} idx={i} claw={i === 1 ? 0.7 : 0} r={r} t={t} /></g></g>
            <g fill={DARK} color={DARK}><Shape st={a} idx={i} claw={i === 1 ? 0.7 : 0} r={r} t={t} /></g>
            {a.a.body === "Device" && <g transform={`translate(${mainHand(a, r)[0]} ${mainHand(a, r)[1] - 50})`}><circle r="190" fill={`url(#${id}f)`} /><rect x="-25" y="-48" width="50" height="94" rx="6" fill="#cfeaff" /></g>}
            {a.a.body === "Killer" && <path d={`M${mainHand(a, r)[0] - 17} ${mainHand(a, r)[1] - 150} L ${mainHand(a, r)[0] - 12} ${mainHand(a, r)[1] - 34}`} stroke="#fff" strokeWidth={5} opacity={0.5 + 0.5 * Math.sin(t * 5)} />}
            {(a.a.body === "Paper" || a.a.body === "Doc") && (() => { const m = a.a.body === "Doc" ? [mainHand(a, r)[0] - 4, mainHand(a, r)[1] - 28] : [(r.haL[0] + r.haR[0]) / 2, (r.haL[1] + r.haR[1]) / 2 - 16]; return <path d={`M${m[0] - 34} ${m[1] - 34} h 66 m -66 26 h 54 m -54 26 h 62`} stroke={rim} strokeWidth={5} opacity={0.7} />; })()}
            <Glow st={a} idx={i} r={r} t={t} col={mixc(mixc(a.cast.color, L, 0.55), "#ffffff", 0.3)} id={`${id}e${i}`} />
          </g>
        ))}
        {hasItem && t > 0.2 && (
          <g transform={`translate(${ix} ${(many ? (n > 2 ? 1340 : 1250) : 1000) + Math.sin(t * 1.7) * 14}) scale(${Math.max(0, ik) * (many ? (n > 2 ? 0.5 : 0.64) : 0.9)}) rotate(${Math.sin(t * 1.3) * 4})`}>
            <circle r={330} fill={`url(#${id}g)`} opacity={0.75 + 0.2 * Math.sin(t * 6)} />{thing(dim(0.62, mixc(L, "#ffffff", 0.45)), kind, t)}
            {sc.item_label && (() => { const l = upper(sc.item_label, lang), z = fitSize(l, 52, 400, lang); return <text y={236} style={{ ...COMIC, paintOrder: "stroke" }} stroke={DARK} strokeWidth={16} strokeLinejoin="round" fontSize={z} textAnchor="middle" fill={RED}>{l}</text>; })()}
          </g>
        )}
        {part && bits(sc.particles ?? "none", sc.particles === "confetti" ? cx : part.head[0], sc.particles === "confetti" ? 1000 : part.head[1], sc.particles === "confetti" ? t - beat : t - 0.1, SW, ({ x, y, rot, age, i, r }) => {
          if (sc.particles === "confetti") { if (i % 3) return null; const fw = Math.sin(t * 26 + i * 2) * 0.55 + 0.45, z = 0.7 + r * 0.9; return <g transform={`translate(${x} ${y}) rotate(${Math.sin(rot * 0.02) * 18}) scale(${z} ${z * fw})`}><path d="M0 -8 L 8 -22 L 14 -6 C 34 -34 62 -40 92 -26 C 80 -14 80 0 84 14 C 66 6 56 10 48 22 C 36 10 20 12 0 30 C -20 12 -36 10 -48 22 C -56 10 -66 6 -84 14 C -80 0 -80 -14 -92 -26 C -62 -40 -34 -34 -14 -6 L -8 -22 Z" fill={DARK} stroke={L} strokeWidth={2} /></g>; }
          if (sc.particles === "steam") return <circle cx={x} cy={y} r={26 + age * 70} fill={L} opacity={0.22 * (1 - age)} />;
          if (sc.particles === "crumbs") return <circle cx={x} cy={y} r={6 + r * 5} fill={L} />;
          return <path transform={`translate(${x} ${y}) rotate(${rot * 0.3})`} d="M0 -26 C 12 -4 14 6 12 14 A 12 11 0 0 1 -12 14 C -14 6 -12 -4 0 -26 Z" fill="#a9d8ff" opacity={0.9} />;
        })}
        <Fog t={t + 9} SW={SW} id={id} y={1640} o={0.9} />
        {talker && t > 0.25 && <Bubble text={sc.bubble!} head={talker.head} SW={SW} k={Math.max(0, Math.min(1, (t - 0.25) * 6))} lang={lang} c={talker.rim} />}
      </svg>
      <div style={{ position: "absolute", inset: 0, background: "#000", opacity: 1 - cutIn }} />
      {bolt > 0 && <div style={{ position: "absolute", inset: 0, background: mixc(L, "#ffffff", 0.7), opacity: bolt * 0.5, mixBlendMode: "screen" }} />}
      {word && hit > 0 && (
        <div style={{ position: "absolute", left: (beside ? (talker!.head[0] > cx ? cx - SW * 0.28 : cx + SW * 0.28) : cx) + (random(`a${Math.floor(f / 2)}`) - 0.5) * (6 + 30 * scare), top: (beside ? 480 : sc.bubble ? 1310 : solo ? 370 : 430) + (random(`b${Math.floor(f / 2)}`) - 0.5) * (6 + 24 * scare), translate: "-50% -50%", scale: `${1 + scare * 0.55}`, opacity: Math.min(1, hit * 12) }}>
          <Comic size={fitSize(word, 176, beside ? 400 : 760, lang)} stroke={16} color={RED} style={{ filter: `drop-shadow(0 0 ${26 + scare * 30}px ${RED})`, textShadow: "none" }}>{word}</Comic>
        </div>
      )}
    </>
  );
};

const Captions: NonNullable<Style["Captions"]> = ({ words, from, hot, lang }) => {
  const g = useCaptionGroup(words, from), SW = React.useContext(StageW);
  if (!g) return null;
  const txt = g.group.map((w) => cleanWord(w.w, lang)), cjk = lang === "ja" || lang === "zh", size = fitSize(txt.join(cjk ? "" : " "), 116, Math.min(SW - 170, 1300), lang);
  return (
    <div style={{ position: "absolute", left: 30, width: SW - 60, top: 1510, display: "flex", justifyContent: "center", alignItems: "center", gap: cjk ? "0 4px" : "0 26px", direction: isRtl(lang) ? "rtl" : "ltr" }}>
      {txt.map((w, i) => {
        const age = g.t - g.group[i].s, h = !!hot && hot.test(w), cur = age >= 0 && g.t < g.group[i].e + 0.05;
        return <Comic key={i} size={size} stroke={18} color={h ? RED : cur ? "#fff" : "#b9c4d8"} style={{ opacity: age >= 0 ? Math.min(1, 0.65 + age * 9) : 0, textShadow: `0 7px 0 ${DARK}`, filter: h ? `drop-shadow(0 0 18px ${RED})` : undefined }}>{w}</Comic>;
      })}
    </div>
  );
};

const tag: React.CSSProperties = { ...COMIC, background: "rgba(5,7,13,0.86)", fontSize: 46, lineHeight: 1, padding: "18px 24px 12px", whiteSpace: "nowrap" };
const TopBar: NonNullable<Style["TopBar"]> = ({ sub, hideUntil }) => {
  const f = useCurrentFrame(), { fps, durationInFrames } = useVideoConfig(), SW = React.useContext(StageW), part = React.useContext(StoryContext)?.partLabel;
  return (
    <div style={{ position: "absolute", left: 60, width: SW - 120, top: 74, opacity: interpolate(f / fps, [hideUntil, hideUntil + 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
      <div style={{ height: 8, background: "rgba(255,255,255,0.16)" }}><div style={{ height: 8, width: `${(f / durationInFrames) * 100}%`, background: RED, boxShadow: `0 0 18px ${RED}` }} /></div>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 22 }}><div style={{ ...tag, color: "#dfe7f5" }}>{channelTag(sub)}</div>{part && <div style={{ ...tag, color: RED }}>{part}</div>}</div>
    </div>
  );
};

const TitleCard: NonNullable<Style["TitleCard"]> = ({ title, sub, part, end, lang }) => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), SW = React.useContext(StageW), t = f / fps;
  if (t > end) return null;
  const o = Math.min(1, t * 5) * interpolate(t, [end - 0.3, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) * (0.75 + 0.25 * flicker(t + 5, "title")), size = title.length > 90 ? 66 : title.length > 55 ? 76 : 94;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1000, height: 920, background: "linear-gradient(rgba(5,7,13,0), rgba(5,7,13,0.9) 26%, rgba(5,7,13,0.92))", opacity: o, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", gap: 22, marginBottom: 26 }}><div style={{ ...tag, color: "#fff", background: "#b3170f" }}>{channelTag(sub)}</div>{part && <div style={{ ...tag, color: RED, boxShadow: `inset 0 0 0 4px ${RED}` }}>{part}</div>}</div>
      <div style={{ ...COMIC, width: Math.min(SW - 130, 960), direction: isRtl(lang) ? "rtl" : "ltr", textAlign: "center", fontSize: size, lineHeight: "var(--comic-line, 1.1)" as any, color: "#f3f6ff", filter: `drop-shadow(0 0 22px ${shade(RED, -0.25)})` }}>{upper(title, lang)}</div>
    </div>
  );
};

const Overlay: React.FC = () => {
  const f = useCurrentFrame(), SW = React.useContext(StageW), k = Math.floor(f / 2);
  return (
    <>
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(ellipse ${SW * 0.72}px 1150px at 50% 43%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.78) 100%)` }} />
      <div style={{ position: "absolute", inset: 0, opacity: 0.6, backgroundImage: `url(${staticFile("shadow/grain.png")})`, backgroundSize: "512px", backgroundPosition: `${Math.floor(random(`gx${k}`) * 512)}px ${Math.floor(random(`gy${k}`) * 512)}px` }} />
    </>
  );
};

const S = (n: string) => `shadow/${n}.wav`;
const sounds = { music: S("music"), pop: S("pop"), boom: S("boom"), slap: S("boom"), boing: S("sting"), scratch: S("sting"), tada: S("sting"), sizzle: S("creak"), wahwah: S("creak"), ding: S("creak") };

export default { brush: dim(0.62, "#c9d4ea"), Scene, Captions, TitleCard, TopBar, Overlay, sounds, flash: false, expand: expandRooms } satisfies Style;
