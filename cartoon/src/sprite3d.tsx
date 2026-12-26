// Gemeinsames Gerüst für Stile aus vorgerechneten 3D-Bildern (Blender, Ordner blender/ und clay/).
// Die Figuren kommen als freigestellte Einzelteile aus kit.json, hier werden sie nur noch aufgestellt und bewegt.
// Dadurch braucht der PC kein Blender, und ein Video rechnet ungefähr so schnell wie der 2D-Comic.
import React from "react";
import { Img, random, staticFile } from "remotion";
import type { SceneProps } from "./Auto";
import { fitSize, upper } from "./fonts";
import { Bubble, Comic, comic, INK, Pop } from "./kit";
import { isShared, sharedSet } from "./past";
import { HairKind, HELD, hairKind, RAGE, shade, snap } from "./puppet";
import { bits, expandRooms, Staged, useStage } from "./stage";
import type { Style } from "./styles/types";

/** Ein Bildteil. px, py = Drehpunkt in Pixeln des Bildes, ppu = Pixel pro Figuren-Einheit. */
export type Part = { file: string; w: number; h: number; px: number; py: number; ppu: number; neck?: [number, number] };
export type Mood = "ruhig" | "froh" | "lacht" | "wuetend" | "tobt" | "ernst" | "skeptisch" | "angst" | "traurig" | "schock" | "frech" | "muede";
export type View = "front" | "side";
/** Was ein Bausatz liefern muss. Fehlt etwas, wird es weggelassen. */
export type Kit = {
  head: (fig: string, mood: Mood, mouth: 0 | 1 | 2, view: View) => Part | undefined;
  blink: (fig: string, view: View) => Part | undefined;
  body?: (fig: string, pose: string) => Part | undefined; // ganzer Körper je Haltung (Knete), sonst Gelenkteile
  limb: (fig: string, name: string) => Part | undefined;
  set: (setting: string) => Part | undefined;
  ledge: (setting: string) => Part | undefined;
  item: (kind: string) => Part | undefined;
};

type Flat = Record<string, number[]>;
/** Bausatz aus blender/teile.py: kit.json = { "mia/froh1": [Breite, Höhe, px, py], ... } */
export const flatKit = (dir: string, fig: Flat, ppu: number, rooms: Flat, roomDir = "raum3d"): Kit => {
  const get = (d: string, k: Flat, n: string, p: number): Part | undefined => { const v = k[n]; return v && { file: `${d}/${n}.webp`, w: v[0], h: v[1], px: v[2], py: v[3], ppu: p }; };
  const either = (n: string, p: number) => get(dir, fig, n, p) ?? get(roomDir, rooms, n, p);
  return {
    head: (f, m, i) => get(dir, fig, `${f}/${m}${i}`, ppu), blink: (f) => get(dir, fig, `${f}/blink`, ppu), limb: (f, n) => get(dir, fig, `${f}/${n}`, ppu),
    set: (s) => either(`raum/${s}`, 200), ledge: (s) => get(dir, fig, `theke/${s}`, 200) ?? get(dir, fig, "theke/none", 200) ?? either(`theke/${s}`, 200) ?? either("theke/none", 200), item: (k) => either(`ding/${k}`, 440),
  };
};

const MOOD: Record<string, Mood> = {
  Calm: "ruhig", Smile: "froh", SmileBig: "froh", SmileLol: "lacht", Cute: "froh", Cheeky: "frech", LoveGrin: "froh", EatingHappy: "lacht",
  Angry: "wuetend", Rage: "tobt", VeryAngry: "tobt", Serious: "ernst", Contempt: "skeptisch", Suspicious: "skeptisch", Fear: "angst",
  ConcernedFear: "angst", Concerned: "traurig", Awe: "schock", Hectic: "angst", Tired: "muede", Solemn: "traurig", Blank: "ernst",
  EyesClosed: "muede", Driven: "frech", Monster: "tobt",
};
export const moodOf = (face: string): Mood => MOOD[face] ?? "ruhig";

/** Zeigt ein Teil so, dass sein Drehpunkt auf (x, y) liegt. rot in Grad, unit = Pixel pro Einheit auf der Bühne. */
export const Sprite: React.FC<{ p?: Part; x: number; y: number; unit: number; rot?: number; flip?: boolean; sx?: number; sy?: number; style?: React.CSSProperties }> = ({ p, x, y, unit, rot = 0, flip, sx = 1, sy = 1, style }) => {
  if (!p) return null;
  const k = unit / p.ppu;
  return <Img src={staticFile(p.file)} style={{ position: "absolute", left: x - p.px * k, top: y - p.py * k, width: p.w * k, height: p.h * k, maxWidth: "none",
    transformOrigin: `${p.px * k}px ${p.py * k}px`, transform: `rotate(${rot}deg) scale(${(flip ? -1 : 1) * sx}, ${sy})`, ...style }} />;
};

/** Maße der Gelenkpuppe in Einheiten. shoulder = [seitlich, unter dem Hals], neck = Halspunkt des Kopfs über dem Körperpunkt, talk = ab wann der Mund halb und ganz offen ist. */
export type Build3D = { shoulder: [number, number]; arm: number; fore: number; neck: number; talk?: [number, number]; legs?: { hip: [number, number]; thigh: number; shin: number } };
export type FigureProps = { kit: Kit; fig: string; st: Staged; x: number; y: number; unit: number; t: number; build: Build3D };

export const mouthOf = (open: number, [half, full] = [0.3, 0.72]): 0 | 1 | 2 => (open < half ? 0 : open < full ? 1 : 2);
const RAD = Math.PI / 180;

const NO_BLINK = new Set<Mood>(["lacht", "wuetend", "tobt"]);   // das Lid-Bild hat die ruhige Hautfarbe, rot vor Wut sähe man seinen Rand
/** Kopf mit Mimik, Mund und Blinzeln. */
export const Head: React.FC<{ kit: Kit; fig: string; st: Staged; x: number; y: number; unit: number; rot: number; view?: View; talk?: [number, number] }> = ({ kit, fig, st, x, y, unit, rot, view = "side", talk }) => {
  const mood = moodOf(st.face), pop = 1 + 0.07 * st.pop + st.squash;
  const p = { x, y, unit, rot, sx: 2 - pop, sy: pop };
  return <><Sprite p={kit.head(fig, mood, mouthOf(st.open, talk), view)} {...p} />{st.blink && !NO_BLINK.has(mood) && <Sprite p={kit.blink(fig, view)} {...p} />}</>;
};

/** Figur aus Gelenkteilen: Körper, Kopf, Arme mit Händen, auf Wunsch Beine. (x, y) = Halspunkt des Körpers. */
export const Jointed: React.FC<FigureProps> = ({ kit, fig, st, x, y, unit, t, build: b }) => {
  const q = st.pose, k = unit / 340, held = HELD[st.a.body], rage = RAGE.has(st.face);
  const cx = q.dx * k, cy = (q.crouch * 1.3 - q.lift) * k, L = q.lean * 0.7;
  const arm = (s: -1 | 1, up: number, el: number) => {
    const sx = cx + s * b.shoulder[0] * unit, sy = cy + (b.shoulder[1] - (q.shrug / 100) * 0.35) * unit, a = up - L * 0.5;
    const ex = sx + Math.sin(a * RAD) * b.arm * unit, ey = sy + Math.cos(a * RAD) * b.arm * unit, r = a + el;
    const point = s > 0 && (st.a.body === "PointingFingerWB" || st.a.body === "PointingUp");
    const hand = point ? "hand_zeigen" : rage || (s > 0 && held) ? "hand_faust" : "hand_offen";
    const h = b.fore + 0.12, item = s > 0 && held ? kit.item({ mug: "coffee", phone: "phone", paper: "letter", pad: "phone", knife: "key", board: "letter" }[held]) : undefined;
    return { upper: <Sprite key={`u${s}`} p={kit.limb(fig, "oberarm")} x={sx} y={sy} unit={unit} rot={-a} flip={s < 0} />,
      lower: <React.Fragment key={`l${s}`}>
        {item && <Sprite p={item} x={ex + Math.sin(r * RAD) * h * unit} y={ey + (Math.cos(r * RAD) * h - 0.14) * unit} unit={unit * 0.5} rot={(180 - r) * 0.12} />}
        <Sprite p={kit.limb(fig, "unterarm")} x={ex} y={ey} unit={unit} rot={-r} flip={s < 0} /><Sprite p={kit.limb(fig, hand)} x={ex} y={ey} unit={unit} rot={-r} flip={s < 0} />
      </React.Fragment> };
  };
  const l = arm(-1, q.aL, q.eL), r = arm(1, q.aR, q.eR), g = b.legs;
  const leg = (s: -1 | 1, h: number, kn: number) => {
    if (!g) return null;
    const hx = cx * 0.5 + s * g.hip[0] * unit, hy = cy + g.hip[1] * unit, a = h + s * q.crouch * 0.6, kx = hx + Math.sin(a * RAD) * g.thigh * unit, ky = hy + Math.cos(a * RAD) * g.thigh * unit;
    return <React.Fragment key={`b${s}`}><Sprite p={kit.limb(fig, "schenkel")} x={hx} y={hy} unit={unit} rot={-a} flip={s < 0} /><Sprite p={kit.limb(fig, "wade")} x={kx} y={ky} unit={unit} rot={-(a + kn)} /></React.Fragment>;
  };
  // „hinten“ = langes Haar, das hinter den Schultern hängt und sich mit dem Kopf bewegt
  const headAt = { x: cx + Math.sin(L * RAD) * b.neck * unit, y: cy - (b.neck - (q.shrug / 100) * 0.1) * unit, unit, rot: q.head * 0.8 + L * 0.6 - st.open * 3 };
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, transform: st.flip ? "scaleX(-1)" : undefined }}>
      <Sprite p={kit.limb(fig, "hinten")} {...headAt} />
      {leg(1, q.hR, q.kR)}{leg(-1, q.hL, q.kL)}
      {r.upper}
      <Sprite p={kit.limb(fig, "koerper")} x={cx} y={cy} unit={unit} rot={L} sy={1 + Math.sin(t * 3 + st.x) * 0.006} />
      {l.upper}
      <Head kit={kit} fig={fig} st={st} talk={b.talk} {...headAt} />
      {r.lower}{l.lower}
    </div>
  );
};

/** Maße der Leute aus blender/leute.py (Comic in 3D und Ballonfiguren) mit Beinen. */
export const PEOPLE = {
  build: { shoulder: [0.34, 0.16], arm: 0.4, fore: 0.38, neck: -0.05, legs: { hip: [0.2, 0.84], thigh: 0.34, shin: 0.34 } } as Build3D,
  height: 1.67, headTop: 0.9, units: { solo: 500, one: 370, two: 320, three: 265 },
};
export const ALIENS = ["alien_green", "alien_squid", "alien_lizard", "alien_horned", "robot"];
/** Eine grüne Figur wird durch Umfärben zu allen Alien-Arten und zum Roboter. */
const TINT: Record<string, string> = { alien_squid: "hue-rotate(165deg)", alien_lizard: "hue-rotate(65deg)", alien_horned: "hue-rotate(-75deg) saturate(1.4)", robot: "saturate(0.12) brightness(1.12)" };

/** Glashelm für Szenen im Weltraum und auf fremden Planeten. */
export const Glass: React.FC<{ x: number; y: number; r: number }> = ({ x, y, r }) => (
  <svg width={2} height={2} style={{ position: "absolute", left: x, top: y, overflow: "visible" }}>
    <defs><radialGradient id="glas" cx="38%" cy="30%"><stop offset="0" stopColor="#fff" stopOpacity="0.32" /><stop offset="0.62" stopColor="#bfe9ff" stopOpacity="0.08" /><stop offset="1" stopColor="#d8f3ff" stopOpacity="0.62" /></radialGradient></defs>
    <circle r={r} fill="url(#glas)" stroke="#fff" strokeOpacity={0.75} strokeWidth={r * 0.028} />
    <path d={`M${-r * 0.74} ${-r * 0.28} A ${r * 0.8} ${r * 0.8} 0 0 1 ${-r * 0.24} ${-r * 0.75}`} fill="none" stroke="#fff" strokeOpacity={0.9} strokeWidth={r * 0.07} strokeLinecap="round" />
    <ellipse cy={r * 0.93} rx={r * 0.62} ry={r * 0.13} fill="#e4ebf4" stroke="#9fb0c6" strokeWidth={r * 0.03} />
  </svg>
);

/** Verteilt die Besetzung einer Story auf die festen Figuren eines Stils: erst passend zur Frisur, keine doppelt, solange welche frei sind. */
export type Figure3D = { name: string; hair: HairKind[]; gray?: HairKind[]; species?: string[] }; // gray = spielt graue Haare in diesen Frisuren, species = spielt diese Arten, ohne hair nur diese
export const castFigures = (cast: SceneProps["cast"], figs: Figure3D[]): Record<string, string> => {
  const out: Record<string, string> = {}, used = new Set<string>();
  for (const id of Object.keys(cast)) {
    const h = hairKind(cast[id].hair), gray = /Gray/.test(cast[id].hair);
    const sp = cast[id].species ?? "", alien = figs.filter((f) => f.species?.includes(sp)), all = alien.length ? alien : figs.filter((f) => f.hair.length);
    const free = all.filter((f) => !used.has(f.name)), pool = free.length ? free : all;
    const old = gray ? pool.filter((f) => f.gray?.includes(h)) : [], fit = old.length ? old : pool.filter((f) => f.hair.includes(gray ? "rim" : h)), both = gray ? fit.filter((f) => f.hair.includes(h)) : [], list = both.length ? both : fit.length ? fit : pool;
    const f = list[Math.floor(random(`fig${id}${cast[id].hair}${cast[id].color}`) * list.length)];
    out[id] = f.name;
    used.add(f.name);
  }
  return out;
};

export const WALL: Record<string, string> = { blue: "#58a9cf", yellow: "#f0bf55", green: "#7cc08a", red: "#dd6f62", purple: "#a18bd6", pink: "#ef97b3", teal: "#55b3ab", orange: "#ee9a5b", night: "#3d4a8c", gray: "#9fabb8" };
const FLOOR: Record<string, string> = { none: "", kitchen: "#d9b98c", office: "#a9b7c4", meeting: "#a9b7c4", door: "#c9a27a", home: "#c9a27a", outside: "#8fce74", party: "#d9a0c0", bridge: "#6a7390", corridor: "#6a7390", engine: "#6a7390", station: "#6a7390", planet: "#c47ba0", space: "#a59bab" };

/** Wand mit Lichtfleck, Strahlen, Kulisse und Boden. floorY = Höhe der Bodenlinie auf der Bühne. */
export const Room: React.FC<{ kit: Kit; bg: string; setting: string; SW: number; t: number; floorY: number; zoom?: number; burst?: boolean; floor?: boolean }> = ({ kit, bg, setting, SW, t, floorY, zoom = 1, burst, floor }) => {
  const c = setting === "outside" && bg !== "night" ? mixHex(WALL[bg] ?? WALL.blue, "#8fd3f5", 0.55) : WALL[bg] ?? WALL.blue, set = kit.set(setting);
  const unit = Math.max(1920 / 6.75, SW / 12) * zoom, fc = FLOOR[setting] || shade(c, -0.25);
  return (
    <>
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(circle at 30% 26%, ${shade(c, 0.34)}, ${c} 46%, ${shade(c, -0.3)} 100%)` }} />
      {burst && <div style={{ position: "absolute", left: SW / 2 - 2200, top: 820 - 2200, width: 4400, height: 4400, borderRadius: "50%", rotate: `${t * 9}deg`,
        background: "repeating-conic-gradient(rgba(255,255,255,0.26) 0deg 9deg, rgba(255,255,255,0) 9deg 18deg)", maskImage: "radial-gradient(circle, #000 12%, transparent 46%)" }} />}
      {floor && <div style={{ position: "absolute", left: 0, width: SW, top: floorY, bottom: 0, background: `linear-gradient(${shade(fc, -0.22)}, ${fc} 22%, ${shade(fc, 0.12)} 60%, ${shade(fc, -0.12)})` }} />}
      {!set && isShared(setting) ? <svg width={SW} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>{sharedSet(comic, comic, setting, { SW, floor: floorY, t, bg })}</svg> : <Sprite p={set} x={SW / 2} y={floorY} unit={unit} />}
      {bg === "night" && <div style={{ position: "absolute", inset: 0, background: "#1b2463", opacity: 0.45, mixBlendMode: "multiply" }} />}
    </>
  );
};
const mixHex = (a: string, b: string, k: number) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, "0")).join("");

const CONF = ["#ff5a5f", "#ffd15a", "#58b868", "#4aa3df", "#ff8fc0", "#ffffff", "#a26be0"];
/** Tränen, Schweiß, Dampf, Konfetti und Krümel mit etwas Glanz, damit sie zu den 3D-Bildern passen. */
export const Particles3D: React.FC<{ kind: string; x: number; y: number; t: number; SW: number; id: string }> = ({ kind, x, y, t, SW, id }) => (
  <svg width={SW} height={1920} style={{ position: "absolute", inset: 0 }}>
    <defs>
      <radialGradient id={`${id}d`} cx="35%" cy="60%"><stop offset="0" stopColor="#eafaff" /><stop offset="0.5" stopColor="#7fd3f7" /><stop offset="1" stopColor="#3f9fd6" /></radialGradient>
      <radialGradient id={`${id}s`}><stop offset="0" stopColor="#fff" stopOpacity="0.95" /><stop offset="0.6" stopColor="#fff" stopOpacity="0.6" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></radialGradient>
    </defs>
    {bits(kind, x, y, t, SW, ({ x: a, y: b, rot, age, i, r }) =>
      kind === "confetti" ? <g transform={`translate(${a} ${b}) rotate(${rot}) scale(1 ${0.35 + 0.65 * Math.abs(Math.sin(rot * 0.05 + i))})`}><rect x={-15} y={-10} width={30} height={20} rx={3} fill={CONF[i % 7]} /><rect x={-15} y={-10} width={30} height={7} rx={3} fill="#fff" opacity={0.3} /></g>
        : kind === "steam" ? <circle cx={a} cy={b} r={34 + age * 62} fill={`url(#${id}s)`} opacity={1 - age} />
          : kind === "crumbs" ? <circle cx={a} cy={b} r={7 + r * 6} fill="#b5743a" stroke="#8a5224" strokeWidth={2} />
            : <path transform={`translate(${a} ${b}) rotate(${rot * 0.3})`} d="M0 -30 C 14 -4 17 6 14 15 A 14 13 0 0 1 -14 15 C -17 6 -14 -4 0 -30 Z" fill={`url(#${id}d)`} />)}
  </svg>
);

/** Sprechblase und Comic-Wort wie im 2D-Comic. */
export const Words: React.FC<SceneProps & { SW: number; at?: number; beat: number }> = ({ sc, idx, lang, SW, at, beat }) => {
  const cx = SW / 2, left = random(`w${idx}`) > 0.5, same = (s?: string) => upper(s ?? "", lang).replace(/[^\p{L}\p{N}]/gu, "");
  const word = sc.bubble && same(sc.bubble) === same(sc.word) ? "" : upper(sc.word ?? "", lang);
  // Platz halten: Beim Aufploppen ist das Wort kurz um gut ein Drittel größer und schwingt schräg.
  const size = fitSize(word, 150, 560, lang), room = word ? (size / fitSize(word, 9999, 100, lang)) * 100 * 0.68 + 50 : 0, off = Math.max(0, Math.min(230, SW * 0.22, cx - room));
  return (
    <>
      {sc.bubble && at !== undefined && (
        <Pop at={0.3} x={Math.max(400, Math.min(SW - 400, at + (at > cx ? -120 : 120)))} y={400} rot={at > cx ? 2 : -2} wobble={1.5}>
          <Bubble w={700} h={230} tail={at > cx ? "right" : "left"}>
            <Comic size={fitSize(sc.bubble, sc.bubble.length > 16 ? 62 : 78, 1100, lang)} color={INK} stroke={0} style={{ textShadow: "none", whiteSpace: "normal", width: 620, lineHeight: 1.05 }}>{upper(sc.bubble, lang)}</Comic>
          </Bubble>
        </Pop>
      )}
      {word && (
        <Pop at={beat} x={left ? cx - off : cx + off} y={sc.bubble ? 650 : 360} rot={left ? -8 : 8} wobble={6} damping={9}>
          <Comic size={size} color={["#ffea00", "#fff", "#ff6b6b", "#5ec8ff"][idx % 4]}>{word}</Comic>
        </Pop>
      )}
    </>
  );
};

export type RoomProps = { sc: SceneProps["sc"]; lang: string; SW: number; t: number; floorY: number; solo: boolean; idx: number; figures: string[] }; // figures = Figuren, die in der Story mitspielen
/** Kompletter Stil: Figuren spielen hinter einer Theke (Handpuppen) oder stehen frei auf dem Boden. */
export type Stage3D = {
  kit: Kit; figures: Figure3D[]; build: Build3D;
  ledge?: "front" | "table"; // front = Theke im Vordergrund, verdeckt alles unterhalb; table = die Figuren stehen auf dem Tisch
  units?: { solo: number; one: number; two: number; three: number }; // Größe der Figuren in Pixeln pro Einheit
  height: number; // Halspunkt über dem Boden bzw. über der Thekenkante, in Einheiten
  Figure?: React.FC<FigureProps>; step?: number; headTop?: number; glass?: number; // glass = Radius des Glashelms in Einheiten
  dome?: false; // Glashelm zeichnet der Stil selbst
  floor?: { solo: number; stand: number }; // Bodenlinie der Figuren, wenn sie frei stehen
  Room?: React.FC<RoomProps>;              // eigene Kulisse statt Wand, Boden und kit.set
};
export const makeStyle3D = (cfg: Stage3D, extra: Partial<Style> = {}): Style => {
  const U = cfg.units ?? { solo: 520, one: 400, two: 345, three: 285 }, Fig = cfg.Figure ?? Jointed;
  const Scene: React.FC<SceneProps> = (p) => {
    const { sc, idx } = p, { t, real, SW, cx, dur, beat, ix, many, hasItem, actors } = useStage(p, cfg.step ?? 12);
    const names = React.useMemo(() => castFigures(p.cast, cfg.figures), [p.cast]);
    const n = actors.length, solo = !!actors[0]?.close, unit = solo ? U.solo : n >= 3 ? U.three : many ? U.two : U.one;
    const front = cfg.ledge === "front", table = cfg.ledge === "table", base = front ? (solo ? 1520 : 1400) : table ? (solo ? 1440 : 1360) : solo ? cfg.floor?.solo ?? 1980 : cfg.floor?.stand ?? 1500, neckY = base - cfg.height * unit;
    const zoom = 1 + (real / dur) * 0.03 + (sc.punch && t > beat ? 0.08 * Math.exp(-(t - beat) * 4.5) : 0);
    const pos = actors.map((a, i) => {
      const come = a.walking || (a.a.enter && a.a.enter !== "none") ? 1 : snap(t + 0.12 - i * 0.05, 2.2, 10);   // kommen beim Schnitt kurz hoch
      const bob = a.walking ? Math.abs(Math.sin(t * 9)) * 0.12 * unit : 0;
      return { a, x: a.x + (solo ? 0 : 0), y: neckY + (1 - come) * unit * (front ? 0.9 : 0.12) - bob };
    });
    const headAt = (id?: string) => { const q = pos.find((r) => r.a.a.id === id) ?? pos[0]; return q ? { x: q.x, y: q.y - (cfg.headTop ?? 0.75) * unit } : { x: cx, y: 700 }; };
    const part = headAt(sc.particles_actor), item = hasItem ? kit.item(sc.item!) : undefined, iu = many ? (n > 2 ? 250 : 290) : 460, ik = snap(t - 0.2);
    const itemY = front ? base + 34 : many ? base + 90 : base + 20, kind = sc.particles ?? "none", label = sc.item_label ? upper(sc.item_label, p.lang) : "";
    return (
      <>
        <div style={{ position: "absolute", inset: 0, scale: `${zoom}`, transformOrigin: "50% 45%" }}>
          {cfg.Room ? <cfg.Room sc={sc} lang={p.lang} SW={SW} t={t} floorY={base} solo={solo} idx={idx} figures={Object.values(names)} /> : <Room kit={kit} bg={sc.bg} setting={sc.setting} SW={SW} t={t} floorY={table ? 1330 : solo ? 1690 : 1440} zoom={solo ? 1.25 : 1} burst={sc.burst} floor={!cfg.ledge} />}
          {table && <Sprite p={kit.ledge(sc.setting)} x={cx} y={base} unit={Math.max(284, SW / 12) * (solo ? 1.25 : 1)} />}
          {!front && pos.map(({ a, x }) => <Shadow key={a.a.id} x={x} y={base} r={unit * 0.62} k={1 - Math.min(0.6, a.pose.lift / 260)} />)}
          {front && pos.map(({ a, x, y }) => <WallShadow key={a.a.id} x={x + a.pose.dx * (unit / 340) - 0.1 * unit} y={y + 0.1 * unit} unit={unit} />)}
          {pos.map(({ a, x, y }, i) => (
            <div key={a.a.id + i} style={{ position: "absolute", inset: 0, filter: (cfg.figures.some((f) => f.species) && TINT[a.cast.species ?? ""]) || undefined }}>
              <Fig kit={kit} fig={names[a.a.id] ?? cfg.figures[0].name} st={a} x={x} y={y} unit={unit} t={t} build={cfg.build} />
              {a.cast.dome && cfg.dome !== false && <Glass x={x} y={y - ((cfg.headTop ?? 0.75) - 0.12) * unit} r={(cfg.glass ?? 1) * unit} />}
            </div>
          ))}
          {front && <Sprite p={kit.ledge(sc.setting)} x={cx} y={base} unit={Math.max(284, SW / 12) * (solo ? 1.25 : 1)} />}
          {item && t > 0.18 && (
            <div style={{ position: "absolute", left: ix, top: itemY, scale: `${Math.max(0, ik)}`, rotate: `${Math.sin(t * 2.6) * 3}deg` }}>
              <div style={{ position: "absolute", left: -iu * 0.55, top: -iu * 0.08, width: iu * 1.1, height: iu * 0.18, borderRadius: "50%", background: "radial-gradient(rgba(20,12,30,0.5), rgba(20,12,30,0) 70%)" }} />
              <Sprite p={item} x={0} y={-((item.h - item.py) / item.ppu) * iu} unit={iu} />
              {label && <div style={{ position: "absolute", left: 0, top: -iu * 0.02, translate: "-50% 0", rotate: "-3deg", background: "#ffe14d", border: `7px solid ${INK}`, borderRadius: 18, padding: "10px 24px 4px", whiteSpace: "nowrap" }}>
                <span style={{ fontFamily: "var(--comic)", fontSize: fitSize(label, 50, 380, p.lang), color: INK }}>{label}</span></div>}
            </div>
          )}
          <Particles3D id={`p${idx}`} kind={kind} x={kind === "confetti" ? cx : part.x} y={kind === "confetti" ? 900 : part.y} t={kind === "confetti" ? t - beat : t - 0.1} SW={SW} />
        </div>
        <Words {...p} SW={SW} beat={beat} at={sc.bubble ? headAt(sc.bubble_actor).x : undefined} />
      </>
    );
  };
  const kit = cfg.kit;
  return { Scene, expand: expandRooms, ...extra };
};

export const Shadow: React.FC<{ x: number; y: number; r: number; k?: number }> = ({ x, y, r, k = 1 }) => (
  <div style={{ position: "absolute", left: x - r * k, top: y - r * 0.17 * k, width: 2 * r * k, height: r * 0.34 * k, borderRadius: "50%", background: "radial-gradient(rgba(20,12,30,0.55), rgba(20,12,30,0) 70%)" }} />
);

/** Weicher Schatten der Figur auf der Wand hinter ihr. Als Verlauf statt als drop-shadow: der Filter hat jedes Bild viermal so lange rechnen lassen. */
const WallShadow: React.FC<{ x: number; y: number; unit: number }> = ({ x, y, unit }) => (
  <>
    {[[-0.6, 0.98, 0.92, 0.42], [0.75, 0.72, 1.1, 0.34]].map(([dy, rx, ry, o]) => (
      <div key={dy} style={{ position: "absolute", left: x - rx * unit, top: y + (dy - ry) * unit, width: 2 * rx * unit, height: 2 * ry * unit, borderRadius: "50%", background: `radial-gradient(closest-side, rgba(10,14,40,${o}) 58%, rgba(10,14,40,0) 100%)` }} />
    ))}
  </>
);
