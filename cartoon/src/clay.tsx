// Knete: Figuren, Räume und Gegenstände sind fertig gerechnete Bilder aus clay/ (Blender). Hier werden sie wie im
// Trickfilm gewechselt: ganzer Körper je Haltung mit Zwischenbildern, Kopf je Mimik mit drei Mündern, 12 Bilder pro Sekunde.
import React from "react";
import { Img, random, staticFile } from "remotion";
import raw from "../public/knete/kit.json";
import { StageW } from "./kit";
import { fitSize, upper } from "./fonts";
import { FEAR, HairKind, RAGE } from "./puppet";
import { isViking } from "./outfit";
import { isSpace } from "./space";
import { FigureProps, Kit, makeStyle3D, Mood, mouthOf, moodOf, Part, RoomProps, Shadow, Sprite } from "./sprite3d";
import type { Staged } from "./stage";
import type { Style } from "./styles/types";

const K = raw as unknown as Record<string, number[]>;
const part = (name: string, ppu: number): Part | undefined => {
  const v = K[name];
  return v && { file: `knete/${name}.webp`, w: v[0], h: v[1], px: v[2], py: v[3], ppu, neck: v.length > 4 ? [v[4], v[5]] : undefined };
};
// Pixel je Einheit, wie in clay/kit.py und clay/things.py
const body = (fig: string, pose: string) => part(`${fig}/${pose}`, 440);
const head = (fig: string, view: string, name: string) => part(`${fig}/${view}_${name}`, 600) ?? part(`${fig}/seite_${name}`, 600) ?? part(`${fig}/seite_ruhig_${name.slice(-1)}`, 600);

const FACE: Record<Mood, string> = {
  ruhig: "ruhig", froh: "froh", lacht: "lachen", wuetend: "sauer", tobt: "wut", ernst: "ruhig", skeptisch: "skeptisch",
  angst: "schreck", traurig: "traurig", schock: "schreck", frech: "frech", muede: "muede",
};

// ---------------------------------------------------------------- Haltung
const POSE: Record<string, string> = {
  PointingFingerWB: "point", CrossedArmsWB: "cross", ArmsCrossed: "cross", RestingWB: "hips", EasingWB: "hips", BlazerPantsWB: "hips",
  RoboDanceWB: "both", Doc: "paper", Coffee: "mug", Device: "phone", Explaining: "explain", PointingUp: "up", Paper: "paper", Gaming: "pad",
  Whatever: "shrug", Killer: "fists",
};
const BUSY = new Set(["paper", "mug", "phone", "pad"]);   // hält etwas fest
const GAIT = ["pose_walk1", "pose_walk1", "pose_stand", "pose_walk2", "pose_walk2", "pose_stand"];

/** Haltung zum Zeitpunkt t, ohne Übergang. */
const poseName = (st: Staged, t: number, now: number): string => {
  const a = st.a, late = st.since + t - now > 0, face = late && a.face2 && a.face2 !== "none" ? a.face2 : a.face;
  const anim = late && a.anim2 && a.anim2 !== "none" ? a.anim2 : a.anim, base = POSE[a.body] ?? "stand", slot = (n: number) => random(`${st.seed}k${Math.floor(t * n)}`);
  if (BUSY.has(base)) return base;
  if (anim === "jump") return "cheer";
  if (anim === "sob") return "fear";
  if (anim === "shake") return RAGE.has(face) ? "fists" : "fear";
  if (anim === "laugh") return slot(1.1) > 0.45 ? "hips" : "both";
  if (base !== "stand" && base !== "hips" && base !== "explain") return base;
  if (face === "Awe" || FEAR.has(face)) return "fear";
  if (RAGE.has(face)) return slot(0.8) > 0.35 ? "fists" : "point";
  if (a.talk) { const r = slot(1.25); return r < 0.34 ? "explain" : r < 0.55 ? "both" : r < 0.8 ? base : r < 0.9 ? "up" : "hips"; }   // beim Reden gestikulieren
  return base;
};
/** Haltung mit Zwischenbildern: alte Haltung halb zurück, neue halb hin, dann ganz. */
const frameOf = (st: Staged, t: number): string => {
  if (st.walking || (["walk", "sneak"].includes(st.a.anim) && !BUSY.has(POSE[st.a.body] ?? ""))) return GAIT[Math.floor(t * (st.a.anim === "sneak" ? 8 : 12)) % GAIT.length];
  if (st.a.anim === "jump" && st.pose.lift > 30) return "pose_jump";
  const d = 1 / 12, now = poseName(st, t, t), one = poseName(st, Math.max(0, t - d), t), two = poseName(st, Math.max(0, t - 2 * d), t);
  if (now !== one) return one === "stand" ? `mid_${now}` : `mid_${one}`;
  if (now !== two && two !== "stand") return `mid_${now}`;
  return `pose_${now}`;
};

const ALIEN: Record<string, string> = { alien_green: "gruen", alien_squid: "krake", alien_lizard: "echse", alien_horned: "horn", robot: "roboter" };
const RAD = Math.PI / 180;

/** Glashelm: Rand aus Knete steckt schon am Anzug, hier nur das Glas mit Spiegelungen. */
const Glass: React.FC<{ r: number; id: string }> = ({ r, id }) => (
  <svg width={2 * r} height={2 * r} viewBox="-100 -100 200 200" style={{ position: "absolute", left: -r, top: -r, overflow: "visible" }}>
    <defs>
      <radialGradient id={`${id}g`} cx="46%" cy="42%" r="56%"><stop offset="0.55" stopColor="#dff4ff" stopOpacity="0.03" /><stop offset="0.86" stopColor="#bfe6ff" stopOpacity="0.17" /><stop offset="1" stopColor="#eafaff" stopOpacity="0.62" /></radialGradient>
      <filter id={`${id}f`} x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" /></filter>
    </defs>
    <ellipse rx={98} ry={97} fill={`url(#${id}g)`} />
    <path d="M-78 -28 C -70 -62 -42 -82 -14 -85 C -40 -72 -58 -50 -64 -22 Z" fill="#fff" opacity={0.62} filter={`url(#${id}f)`} />
    <ellipse cx={-70} cy={2} rx={5} ry={9} fill="#fff" opacity={0.5} filter={`url(#${id}f)`} />
    <path d="M42 80 C 66 66 82 42 86 14 C 90 46 70 76 42 80 Z" fill="#fff" opacity={0.34} filter={`url(#${id}f)`} />
  </svg>
);

// Licht der Kulisse auf den Figuren, damit sie nicht wie aufgeklebt wirken
const LIGHT: Record<string, string> = {
  keller: "brightness(0.86) sepia(0.16) saturate(1.1)", space: "brightness(0.9) saturate(0.95) hue-rotate(-4deg)", planet: "brightness(0.93) sepia(0.1)", engine: "brightness(0.88) saturate(1.05)",
  outside: "brightness(1.05)", village: "brightness(1.05)", market: "brightness(1.04) sepia(0.05)", party: "brightness(0.96) saturate(1.06)", night: "brightness(0.8) saturate(0.88) hue-rotate(6deg)",
};
const PlaceContext = React.createContext("none");

const Clay: React.FC<FigureProps> = ({ fig, st, x, y, unit, t }) => {
  const place = React.useContext(PlaceContext), sp = isViking(st.cast.species) ? "human" : st.cast.species ?? "human", q = st.pose, k = unit / 400;
  const who = ALIEN[sp] ?? fig, suit = sp !== "robot" && (sp !== "human" || st.cast.dome), frame = frameOf(st, t);
  const b = body(suit ? "raumanzug" : who, frame) ?? body(suit ? "raumanzug" : who, "pose_stand");
  // Wer jemanden ansieht, dreht sich dorthin, sonst Blick nach vorn in die Kamera
  const aside = st.walking || Math.abs(st.look[0]) > 0.45, back = st.walking ? st.flip : aside ? st.look[0] < 0 : st.flip, view = aside ? "seite" : "vorn";
  const face = FACE[moodOf(st.face)], n = b?.neck ?? [0, -629], hx = (n[0] * unit) / 440, hy = (n[1] * unit) / 440;
  const step = frame.startsWith("pose_walk") ? -0.045 * unit : 0, breath = Math.sin(t * 3.1 + st.x) * 0.004;
  const low = 1 - Math.min(0.09, q.crouch * 0.0022) + breath, sy = low + st.squash * 0.5, lean = Math.max(-7, Math.min(7, q.lean * 0.45));
  const nod = Math.max(-13, Math.min(13, q.head * 0.75 + lean * 0.3 - st.open * 2.2)), h = { x: hx, y: hy, unit };
  const pop = 1 + 0.05 * st.pop + st.squash;
  const lid = st.blink && !["lachen", "schreck"].includes(face);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, filter: LIGHT[place] }}>
      <Shadow x={0.06 * unit} y={0} r={unit * 1.05} k={1 - Math.min(0.5, q.lift / 300)} />
      <div style={{ position: "absolute", left: q.dx * k, top: -q.lift * k * 0.9 + step, transformOrigin: "0 0", transform: `scaleX(${back ? -1 : 1}) rotate(${lean}deg) scale(${2 - sy}, ${sy})` }}>
        <Sprite p={b} x={0} y={0} unit={unit} />
        <Sprite p={head(who, view, `${face}_${mouthOf(st.open)}`)} {...h} rot={nod} sx={2 - pop} sy={pop} />
        {lid && <Sprite p={part(`${who}/lid_${view}`, 600) ?? part(`${who}/lid_seite`, 600)} {...h} rot={nod} sx={2 - pop} sy={pop} />}
        {st.cast.dome && <div style={{ position: "absolute", left: hx - Math.sin(-nod * 0.3 * RAD) * unit * 0.6, top: hy - 0.62 * unit }}><Glass r={0.93 * unit} id={`h${st.a.id}`} /></div>}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- Kulisse
const SIGN: Record<string, [number, number, number]> = { door: [0.1, 2.2, 0.66], corridor: [0, 2.35, 0.9] };   // leere Schilder: Mitte (x, Höhe) und Breite in Einheiten
// Orte ohne eigene Knetkulisse
const CLAY_PLACE: Record<string, string> = { fjord: "village", sea: "outside", quarry: "outside", forest: "outside", mountains: "outside" };
const ClayRoom: React.FC<RoomProps> = ({ sc, lang, SW, t, floorY, solo }) => {
  const night = sc.bg === "night", place = CLAY_PLACE[sc.setting] ?? sc.setting, name = place === "none" && night ? "keller" : K[`kulissen/${place}`] ? place : "none";
  const v = K[`kulissen/${name}`];
  if (!v) return null;
  const s = Math.max((solo ? 2600 : 2000) / v[1], (SW + 40) / v[0]), unit = (v[1] * s) / 5, sign = SIGN[name];
  return (
    <>
      <Img src={staticFile(`knete/kulissen/${name}.webp`)} style={{ position: "absolute", left: SW / 2 - v[2] * s, top: floorY - v[3] * s, width: v[0] * s, height: v[1] * s, maxWidth: "none", filter: solo ? "blur(5px)" : undefined }} />
      {sign && sc.setting_label && (
        <div style={{ position: "absolute", left: SW / 2 + sign[0] * unit, top: floorY - sign[1] * unit, translate: "-50% -50%", fontFamily: "var(--comic)", fontSize: fitSize(upper(sc.setting_label, lang), 0.2 * unit, sign[2] * unit * 0.85, lang),
          color: "#3b2a1e", whiteSpace: "nowrap", textShadow: "0 -2px 1px rgba(0,0,0,0.45), 0 3px 1px rgba(255,255,255,0.4)", filter: solo ? "blur(3px)" : undefined }}>{upper(sc.setting_label, lang)}</div>
      )}
      {night && name !== "keller" && !isSpace(name) && <div style={{ position: "absolute", inset: 0, background: "#1b2463", opacity: 0.4, mixBlendMode: "multiply" }} />}
      {sc.burst && <div style={{ position: "absolute", left: SW / 2 - 2400, top: floorY - (solo ? 1250 : 800) - 2400, width: 4800, height: 4800, borderRadius: "50%", rotate: `${t * 8}deg`, mixBlendMode: "soft-light",
        background: "repeating-conic-gradient(rgba(255,240,200,0.42) 0deg 8deg, rgba(255,246,214,0) 11deg 17deg, rgba(255,240,200,0.42) 20deg)", maskImage: "radial-gradient(circle, #000 14%, transparent 50%)" }} />}
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(ellipse 78% 62% at 50% 46%, rgba(18,10,20,0) 55%, rgba(18,10,20,${solo ? 0.5 : 0.38}) 100%)` }} />
    </>
  );
};

const kit: Kit = { head: () => undefined, blink: () => undefined, limb: () => undefined, set: () => undefined, ledge: () => undefined, item: (kind) => part(`dinge/${kind}`, 440) };

/** Stil aus Knetfiguren. figures = Namen aus clay/figure.py oder clay/fruits.py mit passenden Frisuren. */
export const clayStyle = (figures: { name: string; hair: HairKind[] }[]): Style => {
  const style = makeStyle3D({
    kit, figures, Figure: Clay, Room: ClayRoom, dome: false, height: 0, headTop: 1.95, step: 12,
    floor: { solo: 2030, stand: 1530 }, units: { solo: 640, one: 420, two: 350, three: 290 },
    build: { shoulder: [0, 0], arm: 0, fore: 0, neck: 0 },
  });
  const Scene = style.Scene!;
  return { ...style, Scene: (p) => {
    const at = p.sc.bg === "night" && !isSpace(p.sc.setting) ? (p.sc.setting === "none" ? "keller" : "night") : p.sc.setting;
    // Knetfiguren sind breit: allein etwas näher zur Mitte, damit die Arme im Bild bleiben
    const thing = !!p.sc.shown || (!!p.sc.item && p.sc.item !== "none"), alone = p.sc.actors.length === 1, wide = React.useContext(StageW) > 1400, lim = thing ? (wide ? 0.7 : 0.56) : 0.35;
    const sc = alone ? { ...p.sc, item_x: Math.sign(p.sc.item_x || 1) * lim, actors: p.sc.actors.map((a) => ({ ...a, x: thing ? -Math.sign(p.sc.item_x || 1) * lim : a.body === "PointingFingerWB" && a.size !== "close" ? -lim : Math.max(-lim, Math.min(lim, a.x)) })) } : p.sc.actors.length === 2 && !wide ? { ...p.sc, actors: p.sc.actors.map((a) => ({ ...a, x: Math.abs(a.x) > 0.5 ? Math.sign(a.x) * 0.95 : a.x })) } : p.sc;
    return <PlaceContext.Provider value={at}><Scene {...p} sc={sc} /></PlaceContext.Provider>;
  } };
};
