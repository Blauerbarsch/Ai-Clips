// POV-Comic: Die Zuschauer sehen alles mit den Augen der Hauptfigur ("me"). Die anderen schauen in die Kamera, unten sind die
// eigenen Hände. Das eigene Gesicht erscheint im Handy (Selfie-Kamera) oder im Spiegel. Alles ist selbst gezeichnet.
import React from "react";
import { random, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Actor, AutoProps, BG, expand, Scene, SceneProps } from "../../Auto";
import { fitSize, upper, wordColor, wordShift } from "../../fonts";
import { Item } from "../../items";
import { Backdrop, Bubble, Comic, Particles, Pop, Punch, StageW, useMotion } from "../../kit";
import { poseOf } from "../../rig";
import { needsDome } from "../../space";
import type { Style } from "../types";
import { Grip, Hand, Shape } from "./hands";
import { Bust, Held, L, O, Person, personOf } from "./person";
import { Desk, Place } from "./places";

const none = (s?: string) => !s || s === "none";
const viewer = (cast: AutoProps["cast"]) => (cast.me ? "me" : Object.keys(cast)[0]);

// Mimik und Bewegung einer Figur in dieser Szene
const useActor = (a: Actor | undefined, beat: number, dur: number, from = 0) => {
  const m = useMotion({
    x: 0, face: a?.face ?? "Calm", faces: a && !none(a.face2) ? [[beat, a.face2]] : [], talk: a?.talk ? [[0.05, dur - 0.15]] : [],
    anim: (a?.anim ?? "idle") as any, anims: a && !none(a.anim2) ? [[beat, a.anim2 as any]] : [], enter: from,
    moveX: a?.enter === "left" || a?.enter === "right" ? [0, Math.min(0.9, dur * 0.4), a.enter === "left" ? -520 : 520, 0] : undefined,
  });
  return { ...m, pose: poseOf(a?.body ?? "Shirt", m.anim, m.t, m.talking) };
};
type Mood = ReturnType<typeof useActor>;

const Other: React.FC<{ a: Actor; p: Person; beat: number; dur: number; x: number; y: number; s: number }> = ({ a, p, beat, dur, x, y, s }) => {
  const m = useActor(a, beat, dur);
  return (
    <g transform={`translate(${x + m.x + m.dx} ${y + m.dy + (1 - m.pop) * 900}) rotate(${m.rot * 0.7}) scale(${s * m.sx} ${s * m.sy})`}>
      <Bust p={p} face={m.face} talking={m.talking} f={m.f} pose={m.pose} />
    </g>
  );
};

const ANGRY = /^(Angry|Rage|VeryAngry|Driven|Monster)$/, SCARED = /^(Fear|ConcernedFear|Hectic|Awe)$/, HAPPY = /^(Smile|SmileBig|Cute|LoveGrin|Cheeky)$/;
// Was machen die eigenen Hände? [Form, dx, dy, Drehung] für links und rechts
const gesture = (m: Mood): { l: [Shape, number, number, number]; r: [Shape, number, number, number] } => {
  const t = m.t * Math.PI * 2, w = (hz: number, ph = 0) => Math.sin(t * hz + ph);
  if (m.anim === "jump") return { l: ["fist", 20, -170 + w(3.2) * 70, 8], r: ["fist", -20, -170 + w(3.2, 1) * 70, -8] };
  if (m.anim === "walk" || m.anim === "sneak") return { l: ["relax", 0, w(1.3) * 110, 10], r: ["relax", 0, -w(1.3) * 110, -10] };
  if (m.anim === "laugh") return { l: ["open", 30, w(3) * 26, 24], r: ["point", -40, -90 + w(6) * 14, -22] };
  if (ANGRY.test(m.face)) return { l: ["fist", 40, -100 + w(m.anim === "shake" ? 9 : 2) * 12, 14 + w(8) * 2], r: ["fist", -40, -100 - w(m.anim === "shake" ? 10 : 2) * 12, -14 + w(9) * 2] };
  if (SCARED.test(m.face) || m.anim === "shake") return { l: ["open", 10 + w(9) * 5, -150 + w(7) * 6, -6], r: ["open", -10 + w(8) * 5, -150 + w(7.5) * 6, 6] };
  if (m.anim === "sob") return { l: ["relax", 70, -40 + w(4) * 8, 26], r: ["relax", -70, -40 + w(4, 1) * 8, -26] };
  if (m.pose.point) return { l: ["relax", 0, 40, 14], r: ["point", -70, -130 + w(2.4) * 18, -14] };
  if (HAPPY.test(m.face)) return { l: ["relax", 10, 20 + w(0.7) * 8, 16], r: ["thumb", -50, -100 + w(1.4) * 14, 6] };
  if (m.talking) return { l: ["open", 20, -30 + w(1.7) * 34, 10 + w(1.7) * 5], r: ["open", -20, -30 + w(1.5, 2) * 34, -10 + w(1.5) * 5] };
  return { l: ["relax", 30, 60 + w(0.6) * 6, 20], r: ["relax", -30, 60 + w(0.6, 1) * 6, -20] };
};
const sleeveOf = (m: Mood, p: Person) => (m.pose.outfit === "suit" ? "#3c4a73" : m.pose.outfit === "doctor" ? "#fbfdff" : p.color);

const MyHands: React.FC<{ m: Mood; p: Person; cx: number; only?: "l" }> = ({ m, p, cx, only }) => {
  const g = gesture(m), up = (1 - m.pop) * 500, sleeve = sleeveOf(m, p), prop = only ? undefined : m.pose.prop, me = { ...p, color: sleeve };
  const two = prop === "paper" || prop === "gamepad";
  const hand = (s: "l" | "r") => { const [shape, dx, dy, rot] = g[s]; return <Hand p={me} shape={shape} right={s === "r"} x={cx + (s === "l" ? -345 : 345) + dx + m.dx * 0.6} y={1800 + dy + up} rot={rot} />; };
  const sway = Math.sin(m.t * 4) * 10;
  return (
    <g>
      {!two && hand("l")}
      {!only && !prop && hand("r")}
      {two && <Grip p={me} x={cx - 40} y={1690 + up + sway} w={prop === "paper" ? 460 : 560} h={300} right={false}><g /></Grip>}
      {prop && <Grip p={me} right x={cx + (two ? 40 : 330)} y={1690 + up + sway} w={two ? 460 : prop === "phone" ? 190 : 190} h={260} at={0.1} rot={two ? 0 : -6}>
        <g transform={`translate(${two ? -40 : 0} 0) scale(${prop === "paper" ? 1.75 : 1.6})`}><Held kind={prop} /></g></Grip>}
    </g>
  );
};

// Eigenes Gesicht in der Selfie-Kamera
const Selfie: React.FC<{ m: Mood; p: Person; cx: number; c1: string; c2: string }> = ({ m, p, cx, c1, c2 }) => {
  const id = React.useId().replace(/:/g, ""), up = (1 - m.pop) * 1400, w = 700, h = 1080, sleeve = sleeveOf(m, p);
  return (
    <g>
      <Grip p={{ ...p, color: sleeve }} right x={cx + 20} y={840 + up + Math.sin(m.t * 3) * 7} w={w} h={h} rot={-2 + Math.sin(m.t * 2) * 0.8} at={0.3}>
        <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={76} fill="#23242e" {...L} strokeWidth={14} />
        <clipPath id={id}><rect x={-w / 2 + 30} y={-h / 2 + 30} width={w - 60} height={h - 60} rx={50} /></clipPath>
        <g clipPath={`url(#${id})`}>
          <rect x={-w / 2} y={-h / 2} width={w} height={h} fill={c1} />
          {Array.from({ length: 12 }).map((_, i) => <path key={i} transform={`rotate(${i * 30 + m.f * 0.25})`} d="M0 0 L-90 -900 H90Z" fill={c2} />)}
          <g transform={`translate(${m.dx} ${30 + m.dy * 0.8}) rotate(${m.rot}) scale(${1.38 * m.sx} ${1.38 * m.sy})`}><Bust p={p} face={m.face} talking={m.talking} f={m.f} pose={{ l: [0.2, 0.92], r: [0.2, 0.92], outfit: m.pose.outfit }} /></g>
          <rect x={-w / 2} y={h / 2 - 150} width={w} height={150} fill="#23242e" opacity={0.55} />
          <circle cy={h / 2 - 90} r={42} fill="#fff" {...L} strokeWidth={7} /><circle cy={h / 2 - 90} r={28} fill="#ff3b3b" />
        </g>
        <rect x={-70} y={-h / 2 + 46} width={140} height={34} rx={17} fill="#23242e" />
        {m.f % 30 < 20 && <circle cx={-w / 2 + 84} cy={-h / 2 + 90} r={16} fill="#ff3b3b" stroke="#fff" strokeWidth={5} />}
      </Grip>
      <MyHands m={m} p={p} cx={cx} only="l" />
    </g>
  );
};

// Eigenes Gesicht im Spiegel, davor eine Ablage
const Mirror: React.FC<{ m: Mood; p: Person; cx: number; W: number; c1: string }> = ({ m, p, cx, W, c1 }) => {
  const id = React.useId().replace(/:/g, ""), d = "M-400 560 V-260 C-400 -640 400 -640 400 -260 V560Z";
  return (
    <g>
      <g transform={`translate(${cx} 850)`}>
        <path d={d} transform="scale(1.07 1.05)" fill="#e0a94f" {...L} strokeWidth={13} /><clipPath id={id}><path d={d} /></clipPath>
        <path d={d} style={{ fill: `color-mix(in srgb, ${c1} 35%, #dff1f7)` }} />
        <g clipPath={`url(#${id})`}>
          <g transform={`translate(${m.dx} ${-60 + m.dy + (1 - m.pop) * 700}) rotate(${m.rot}) scale(${1.42 * m.sx} ${1.42 * m.sy})`}><Bust p={p} face={m.face} talking={m.talking} f={m.f} pose={m.pose} /></g>
          <path d="M-400 60 L-60 -640 H70 L-400 330Z M-400 480 L200 -640 H250 L-400 580Z" fill="#fff" opacity={0.2} />
        </g>
        <path d={d} fill="none" {...L} />
      </g>
      <Desk kind="none" W={W} y={1440} />
      <g transform={`translate(${cx - 380} 1370)`}><path d="M-6 -30 L-34 -190 M20 -30 L34 -170" {...L} strokeWidth={24} /><path d="M-6 -30 L-34 -190 M20 -30 L34 -170" {...L} stroke="#4dd0e1" strokeWidth={9} /><path d="M-62 -70 H72 L58 80 H-48Z" fill="#ff8a80" {...L} /></g>
      <g transform={`translate(${cx + 385} 1366)`}><rect x={-58} y={-120} width={116} height={204} rx={26} fill="#8fd3a8" {...L} /><rect x={-26} y={-164} width={52} height={46} fill="#fff" {...L} /><path d="M-24 -40 H24 M-24 -8 H24" {...L} stroke="#fff" /></g>
    </g>
  );
};

const PovScene: React.FC<SceneProps> = ({ sc, cast, idx, lang }) => {
  const SW = React.useContext(StageW), f = useCurrentFrame(), { fps } = useVideoConfig();
  const cx = SW / 2, dur = sc.end - sc.start, beat = Math.min(dur - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * dur));
  const [c1, c2] = BG[sc.bg] ?? BG.blue;
  const meId = viewer(cast), mine = sc.actors.find((a) => a.id === meId), others = sc.actors.filter((a) => a.id !== meId);
  const dome = (id: string) => needsDome(sc.setting, cast[id]?.species);
  const me = personOf(cast, meId, dome(meId)), m = useActor(mine, beat, dur, 0.05);
  const hasItem = !!sc.shown || !none(sc.item), alone = !!mine && !others.length;
  const own = alone && !hasItem ? (m.pose.prop !== "phone" && (sc.setting === "home" || (sc.setting === "none" && Math.floor(idx / 2) % 2 === 1)) ? "mirror" : "selfie") : null;
  const reaction = sc.setting === "none" && sc.burst; // Nahaufnahme am Gag
  const n = others.length, big = n === 1 ? (reaction ? 1.72 : 1.42) : 1.02;
  const spots = others.map((a, i) => ({ a, x: n === 1 ? cx + Math.max(-1, Math.min(1, a.x)) * (reaction ? 0 : 110) : cx + (i - (n - 1) / 2) * 520, y: n === 1 ? (reaction ? 880 : 840) : 860 }));
  const head = own === "mirror" ? { x: cx, y: 790, s: 1.42 } : own ? { x: cx + 20, y: 870, s: 1.38 } : null;
  const at = (id?: string) => { const o = spots.find((q) => q.a.id === id); return o ? { x: o.x, y: o.y, s: big } : id === meId || !spots.length ? head : { x: spots[0].x, y: spots[0].y, s: big }; };
  const pa = at(sc.particles_actor), low = { x: cx, y: 1560, s: 1 }, pt = pa ?? low;
  // Ist "me" im Plan nicht dabei, liegen die eigenen Hände trotzdem im Bild und reagieren auf das Gegenüber
  const them = useActor(others[0], beat, dur), guest: Mood | null = !mine && !reaction ? { ...m, dx: 0, face: ANGRY.test(them.face) ? "Awe" : "Calm", anim: "idle", talking: false, pose: poseOf("Shirt", "idle", m.t) } : null;
  const step = m.anim === "walk" && !own ? Math.abs(Math.sin(m.t * Math.PI * 2.6)) * 12 : 0;
  const itemScale = alone ? 1.5 : 0.95, ix = alone ? cx : cx + (sc.item_x && sc.item_x < 0 ? -1 : 1) * (n > 1 ? 0 : 250);
  const mineSpeaks = sc.bubble_actor === meId, face = at(sc.bubble_actor), tail = face && face.x > cx ? "right" : "left";
  const wsize = sc.word ? (sc.word.length > 7 ? Math.min(110, Math.floor(1150 / sc.word.length)) : 140) : 0;
  const left = random(`w${idx}`) > 0.5, wordIn = spring({ frame: f - beat * fps, fps, config: { damping: 9 } });
  const svg = (children: React.ReactNode) => <svg width={SW} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>{children}</svg>;
  return (
    <>
      <Punch at={sc.punch ? [beat] : []} amount={0.07}>
        {reaction ? <Backdrop c1={c1} c2={c2} burst spin={6} /> : svg(<g transform={`translate(0 ${step}) `}><Place kind={sc.setting} label={sc.setting_label} c1={c1} c2={c2} W={SW} bg={sc.bg} f={f} /></g>)}
        {svg(<>
          {spots.map(({ a, x, y }) => <Other key={a.id} a={a} p={personOf(cast, a.id, dome(a.id))} beat={beat} dur={dur} x={x} y={y} s={big} />)}
          {!own && !reaction && (hasItem || sc.setting !== "door") && <Desk kind={sc.setting} W={SW} />}
          {own === "mirror" && <Mirror m={m} p={me} cx={cx} W={SW} c1={c1} />}
          {own === "selfie" && <Selfie m={m} p={me} cx={cx} c1={c1} c2={c2} />}
        </>)}
        {hasItem && (
          <Pop at={0.2} x={ix} y={alone ? 1050 : 1240} wobble={2} damping={7}>
            <div style={{ scale: `${itemScale}` }}><Item kind={sc.item!} label={sc.item_label || undefined} /></div>
          </Pop>
        )}
        {mine && !own && svg(<MyHands m={m} p={me} cx={cx} />)}
        {guest && svg(<MyHands m={guest} p={me} cx={cx} />)}
        {!none(sc.particles) && (
          <Particles kind={sc.particles as any}
            x={sc.particles === "confetti" ? cx : sc.particles === "sweat" ? pt.x + 120 * pt.s : pt.x}
            y={sc.particles === "confetti" ? 700 : sc.particles === "steam" ? pt.y - 200 * pt.s : sc.particles === "crumbs" ? pt.y + 100 * pt.s : pt.y - (sc.particles === "sweat" ? 130 : 20) * pt.s}
            from={sc.particles === "confetti" ? beat : 0.1} count={sc.particles === "confetti" ? 60 : sc.particles === "tears" ? 30 : 10} spread={0.8} />
        )}
      </Punch>
      {sc.bubble && (
        <Pop at={0.3} x={Math.max(390, Math.min(SW - 390, mineSpeaks && !own ? cx : cx + (tail === "right" ? -60 : 60)))} y={mineSpeaks && !own && !hasItem ? 1230 : 345} rot={tail === "right" ? 2 : -2} wobble={1.5}>
          <Bubble w={700} h={210} tail={tail}>
            <Comic size={fitSize(sc.bubble, sc.bubble.length > 16 ? 60 : 78, 1100, lang)} color={O} stroke={0} style={{ textShadow: "none", whiteSpace: "normal", width: 620, lineHeight: 1.05 }}>{upper(sc.bubble, lang)}</Comic>
          </Bubble>
        </Pop>
      )}
      {sc.word && wordIn > 0 && (
        <Pop at={beat} x={cx + (left ? -1 : 1) * wordShift(upper(sc.word, lang), wsize, lang, SW, Math.min(250, SW * 0.23))} y={sc.bubble && !(mineSpeaks && !own && !hasItem) ? 1300 : 400} rot={left ? -10 : 10} wobble={6} damping={6}>
          <Comic size={wsize} color={wordColor(idx, sc.bg)}>{upper(sc.word, lang)}</Comic>
        </Pop>
      )}
    </>
  );
};

// Randabdunkelung wie beim Blick durch die eigenen Augen
const Overlay: React.FC = () => <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse 75% 65% at 50% 46%, transparent 60%, rgba(26,16,38,.34) 100%)" }} />;

// Ist "me" mit einem Gegenstand allein, folgt früher der Schnitt auf das eigene Gesicht, sonst fehlt die Mimik
const cuts = (scenes: Scene[]) => expand(scenes, (sc) => (sc.actors.length === 1 && sc.actors[0].id === "me" && (sc.shown || !none(sc.item)) ? 2.4 : 3.4));

const style: Style = { Scene: PovScene, Overlay, expand: cuts, viewer: true };
export default style;
