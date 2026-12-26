// Automatische Comic-Geschichte: rendert einen Szenenplan aus der Python-Pipeline (rvf/cartoon_plan.py).
import React from "react";
import { AbsoluteFill, CalculateMetadataFunction, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig, interpolate, random } from "remotion";
import { Audio } from "@remotion/media";
import { channelTag, comicFamily, fitSize, fontVars, isRtl, twoLines, upper, useFonts, wordColor, wordShift } from "./fonts";
import { ComicActor } from "./aliens";
import { Backdrop, Bubble, Comic, comic, INK, Particles, Pop, Punch, StageW } from "./kit";
import { Clock, Door, Fridge, MeetingTable, Plant, Stamp, Whiteboard } from "./props";
import { Item } from "./items";
import { outfits } from "./outfit";
import { isShared, sharedSet } from "./past";
import { needsDome } from "./space";
import { musicVolume, soundtrack } from "./sound";
import { getStyle, StyleContext } from "./styles";
import { StoryContext } from "./stage";
import { cutToThing } from "./cut";
import { Shown, ShownThing } from "./shown";
import { Clip, Clips } from "./clips";

export type Actor = {
  id: string; x: number; size: "full" | "close" | "medium"; // medium = ganze Figur, näher dran
  body: string; face: string; face2?: string; anim: string; anim2?: string;
  talk: boolean; flip?: boolean; enter?: "none" | "left" | "right";
};
export type Scene = {
  start: number; end: number; bg: string; burst: boolean; setting: string; setting_label?: string;
  actors: Actor[]; word?: string; item?: string; item_label?: string; item_x?: number;
  bubble_actor?: string; bubble?: string; particles?: string; particles_actor?: string;
  punch?: boolean; beat?: number; beat_sfx?: string;
  giant?: string; // Riese über der Stadt: ente, katze, baby, hamster, dahinter _schlaf oder _wach (rvf/stadt.py, Stil „In dieser Stadt“)
  shown?: Shown; // eigens gezeichnetes Ding (rvf/things.py)
};
// Titel in Inter, wo es die Buchstaben kann
const titleFont = (lang: string) => (comicFamily(lang) === "Luckiest" ? "Inter" : "var(--comic)");
export type AutoProps = {
  style?: string; width: number; height: number; duration: number; voice: string; music?: string; musicVolume?: number;
  subreddit: string; title: string; partLabel?: string; titleEnd: number; outroText?: string; outroStart?: number;
  cast: Record<string, { hair: string; color: string; accessory?: string; facialHair?: string; species?: string; outfit?: string }>;
  scenes: Scene[]; words: { s: number; e: number; w: string }[]; captions: boolean; hot?: string[]; lang?: string;
  choice?: { q: string; a: string; b: string }; choiceStart?: number; // Abstimmung am Ende (Stile mit "choice": true)
  clips?: Clip[]; // KI-Clips liegen über ihrer Szene (rvf/clips.py)
  plain?: boolean; // nur Figuren und Ort, ohne Titelkarte und Leiste: Startbild für einen KI-Clip
};

export const calcAuto: CalculateMetadataFunction<AutoProps> = ({ props }) => ({
  durationInFrames: Math.ceil(props.duration * 30),
  width: props.width,
  height: props.height,
  fps: 30,
});

export const BG: Record<string, [string, string, string]> = {
  blue: ["#4fc3f7", "#29b6f6", "#ffe0b2"], yellow: ["#ffd54f", "#ffca28", "#8d6e63"], green: ["#69f0ae", "#00e676", "#ffe0b2"],
  red: ["#ff5252", "#d50000", "#fff3e0"], purple: ["#b39ddb", "#9575cd", "#d7ccc8"], pink: ["#ff8a80", "#ff5252", "#fff3e0"],
  teal: ["#80deea", "#4dd0e1", "#ffe0b2"], orange: ["#ffab40", "#ff9100", "#fff3e0"], night: ["#283593", "#1a237e", "#5c6bc0"],
  gray: ["#b0bec5", "#90a4ae", "#eceff1"],
};

export const TALK: Record<string, string> = {
  Smile: "SmileTeeth", SmileBig: "SmileTeeth", Cute: "SmileTeeth", Cheeky: "SmileTeeth", LoveGrin: "LoveGrinTeeth", Calm: "Explaining",
  Angry: "VeryAngry", Rage: "VeryAngry", Serious: "Explaining", Contempt: "Explaining", Suspicious: "Explaining", Driven: "Explaining",
  Fear: "Hectic", ConcernedFear: "Hectic", Concerned: "Hectic", Awe: "Hectic", Tired: "Explaining", Solemn: "Explaining", Blank: "Explaining",
};

export const BUST = new Set(["ArmsCrossed", "BlazerBlackTee", "ButtonShirt", "Coffee", "Device", "DotJacket", "Dress", "Explaining", "FurJacket", "Gaming", "Geek", "Hoodie", "Killer", "Paper", "PocketShirt", "PointingUp", "PoloSweater", "Selena", "Shirt", "ShirtCoat", "ShirtFilled", "SportyShirt", "StripedShirt", "Sweater", "SweaterDots", "Thunder", "Turtleneck", "Whatever"]);

export const Setting: React.FC<{ bg: string; kind: string; label?: string; floorY: number }> = ({ bg, kind, label, floorY }) => {
  const SW = React.useContext(StageW);
  const cx = SW / 2;
  const t = useCurrentFrame() / 30;
  if (isShared(kind)) return <svg width={SW} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>{sharedSet(comic, comic, kind, { SW, floor: floorY, t, bg, label })}</svg>;
  switch (kind) {
    case "kitchen":
      return (<><Plant x={cx - 480} y={1150} /><Fridge x={cx + 60} y={740} /></>);
    case "office":
      return (<><Whiteboard x={cx - 60} y={360} /><Clock x={cx - 430} y={330} /><Plant x={cx + 280} y={1150} s={0.9} /></>);
    case "meeting":
      return (<><Whiteboard x={cx - 60} y={360} /><Clock x={cx - 430} y={330} speed={40} /></>);
    case "door":
      return <Door x={cx + 140} y={860} text={(label || "EXIT").slice(0, 4).toUpperCase()} />;
    case "home":
      return (<><Plant x={cx - 500} y={1150} /><Door x={cx + 160} y={860} text="" color="#a1887f" />
        <div style={{ position: "absolute", left: cx - 250, top: 420, width: 260, height: 200, background: "#fff59d", border: `10px solid ${INK}`, borderRadius: 12, boxShadow: "10px 12px 0 rgba(0,0,0,0.2)" }}>
          <svg width="240" height="180"><path d="M10 170 L 80 70 L 130 130 L 170 90 L 230 170 Z" fill="#81c784" stroke={INK} strokeWidth={7} strokeLinejoin="round" /><circle cx="185" cy="45" r="22" fill="#ffb300" stroke={INK} strokeWidth={6} /></svg>
        </div></>);
    case "outside": {
      const f = useCurrentFrame();
      return (<>
        <svg width={SW} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <circle cx={cx + 330} cy={360} r={110} fill="#ffeb3b" stroke={INK} strokeWidth={10} />
          {[0, 1].map((i) => (
            <g key={i} transform={`translate(${((f * (0.6 + i * 0.3) + i * 500) % (SW + 500)) - 300} ${470 + i * 180})`}>
              <path d="M0 60 Q 0 0 60 10 Q 100 -30 150 10 Q 210 0 210 60 Z" fill="#fff" stroke={INK} strokeWidth={9} strokeLinejoin="round" />
            </g>
          ))}
          <path d={`M${cx - 560} 1480 L ${cx - 560} 1000 L ${cx - 380} 1000 L ${cx - 380} 1480 Z M ${cx + 380} 1480 L ${cx + 380} 900 L ${cx + 560} 900 L ${cx + 560} 1480 Z`} fill="#90a4ae" stroke={INK} strokeWidth={10} strokeLinejoin="round" />
        </svg>
      </>);
    }
    case "party": {
      return (
        <svg width={SW} height={600} style={{ position: "absolute", left: 0, top: 220, overflow: "visible" }}>
          <path d={`M0 40 Q ${SW / 2} 200 ${SW} 40`} fill="none" stroke={INK} strokeWidth={8} />
          {Array.from({ length: 12 }).map((_, i) => {
            const x = ((i + 0.5) / 12) * SW, y = 40 + Math.sin(((i + 0.5) / 12) * Math.PI) * 120;
            const c = ["#ff5252", "#ffd740", "#69f0ae", "#40c4ff"][i % 4];
            return <path key={i} d={`M${x - 34} ${y} L ${x + 34} ${y} L ${x} ${y + 80} Z`} fill={c} stroke={INK} strokeWidth={7} strokeLinejoin="round" />;
          })}
        </svg>
      );
    }
    default:
      return null;
  }
};

export type SceneProps = { sc: Scene; cast: AutoProps["cast"]; idx: number; lang: string };
const AutoScene: React.FC<SceneProps> = ({ sc, cast, idx, lang }) => {
  const SW = React.useContext(StageW);
  const style = React.useContext(StyleContext);
  const Figure = style.Actor ?? ComicActor, Back = style.Backdrop ?? Backdrop, Place = style.Setting ?? Setting, Thing = style.Item ?? Item;
  const cx = SW / 2;
  const spread = Math.min(SW * 0.3, 700);
  const dur = sc.end - sc.start;
  const beat = Math.min(dur - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * dur));
  const [c1, c2, floor] = BG[sc.bg] ?? BG.blue;
  const hasFloor = !["none", "party"].includes(sc.setting) || true;
  const n = sc.actors.length;
  const pos: Record<string, { x: number; y: number; h: number }> = {};
  const toons = sc.actors.map((a, i) => {
    const look: AutoProps["cast"][string] = cast[a.id] ?? { hair: "Short", color: "#ffd54f" };
    const close = a.size === "close" || BUST.has(a.body);
    const sh = n >= 3 ? 0.86 : 1;
    const near = a.size === "medium" && n === 1;
    const h = (close ? 900 : near ? 1360 : 1060) * sh;
    const y = close ? 1470 : near ? 1880 : 1700;
    const x = cx + Math.max(-1, Math.min(1, a.x)) * spread;
    pos[a.id] = { x, y: y - h * (close ? 0.78 : 0.88), h };
    const faces: [number, any][] = a.face2 && a.face2 !== "none" ? [[beat, a.face2]] : [];
    const anims: [number, any][] = a.anim2 && a.anim2 !== "none" ? [[beat, a.anim2]] : [];
    const moveX: [number, number, number, number] | undefined =
      a.enter === "left" ? [0, Math.min(1.2, dur * 0.5), cx - SW * 0.46, x] : a.enter === "right" ? [0, Math.min(1.2, dur * 0.5), cx + SW * 0.46, x] : undefined;
    const anim = moveX && a.anim === "idle" ? "walk" : a.anim;
    if (moveX) anims.unshift([moveX[1], "idle"]);
    const tf = TALK[a.face] ?? "Explaining";
    return (
      <Figure key={a.id + i} {...(look as any)} id={a.id} dome={needsDome(sc.setting, look.species)} cast={cast} index={Object.keys(cast).indexOf(a.id)} body={a.body} face={a.face} faces={faces} talkFace={a.talk && tf !== a.face ? tf : undefined}
        talk={a.talk ? [[0.05, dur - 0.15]] : []} x={x} y={y} h={h} crop={close} anim={anim as any} anims={anims}
        flip={a.flip} moveX={moveX} enter={moveX ? undefined : 0} />
    );
  });
  const ix = cx + (sc.item_x ?? 0) * spread;
  const bubbleAt = pos[sc.bubble_actor ?? ""];
  const partAt = pos[sc.particles_actor ?? ""] ?? Object.values(pos)[0] ?? { x: cx, y: 900, h: 1000 };
  const wordLeft = random(`w${idx}`) > 0.5;
  const wsize = sc.word ? (sc.word.length > 7 ? Math.min(110, Math.floor(1150 / sc.word.length)) : 140) : 0;
  return (
    <>
      <Back bg={sc.bg} setting={sc.setting} c1={c1} c2={c2} floor={floor} floorY={1480} burst={sc.burst} spin={sc.burst ? 6 + random(`s${idx}`) * 14 : 0} />
      <Punch at={sc.punch ? [beat] : []} amount={0.08}>
        <Place bg={sc.bg} kind={sc.setting} label={sc.setting_label} floorY={1480} />
        {sc.setting === "meeting" && <MeetingTable x={cx - 540} />}
        {toons}
        {sc.item && sc.item !== "none" && (
          <Pop at={0.25} x={ix} y={style.itemY ?? 1130} wobble={3} damping={7}>
            {n ? <Thing kind={sc.item} label={sc.item_label || undefined} /> : <div style={{ scale: "1.6" }}><Thing kind={sc.item} label={sc.item_label || undefined} /></div>}
          </Pop>
        )}
        {sc.particles && sc.particles !== "none" && (
          <Particles kind={sc.particles as any}
            x={sc.particles === "confetti" ? cx : partAt.x + (sc.particles === "tears" ? 0 : 10)}
            y={sc.particles === "confetti" ? 700 : sc.particles === "steam" ? partAt.y - partAt.h * 0.08 : partAt.y + partAt.h * 0.1}
            from={sc.particles === "confetti" ? beat : 0.1} count={sc.particles === "confetti" ? 60 : sc.particles === "tears" ? 30 : 10} spread={0.8} />
        )}
      </Punch>
      {sc.bubble && bubbleAt && (
        <Pop at={0.3} x={Math.max(400, Math.min(SW - 400, bubbleAt.x + (bubbleAt.x > cx ? -120 : 120)))} y={430} rot={bubbleAt.x > cx ? 2 : -2} wobble={1.5}>
          <Bubble w={700} h={230} tail={bubbleAt.x > cx ? "right" : "left"}>
            <Comic size={fitSize(sc.bubble, sc.bubble.length > 16 ? 62 : 78, 1100, lang)} color={INK} stroke={0} style={{ textShadow: "none", whiteSpace: "normal", width: 620, lineHeight: 1.05 }}>
              {upper(sc.bubble, lang)}
            </Comic>
          </Bubble>
        </Pop>
      )}
      {sc.word && (
        <Pop at={beat} x={cx + (wordLeft ? -1 : 1) * wordShift(upper(sc.word, lang), wsize, lang, SW, Math.min(260, SW * 0.24))} y={sc.bubble ? 720 : 520} rot={wordLeft ? -10 : 10} wobble={6} damping={6}>
          <Comic size={wsize} color={wordColor(idx, sc.bg)}>{upper(sc.word, lang)}</Comic>
        </Pop>
      )}
    </>
  );
};

const Captions: React.FC<{ words: AutoProps["words"]; from: number; hot: RegExp | null; lang: string }> = ({ words, from, hot, lang }) => {
  const cjk = lang === "ja" || lang === "zh";
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const SW = React.useContext(StageW);
  const t = f / fps;
  const groups = React.useMemo(() => {
    const out: AutoProps["words"][] = [];
    let cur: AutoProps["words"] = [];
    for (const w of words) {
      if (w.s < from) continue;
      cur.push(w);
      if (cur.length >= 3 || (cjk && cur.reduce((n, x) => n + x.w.length, 0) >= 7) || /[.,:!?…。、，！？：؟،؛۔।]["“”«»」』]?$/.test(w.w)) { out.push(cur); cur = []; }
    }
    if (cur.length) out.push(cur);
    return out;
  }, [words, from]);
  const gi = groups.findIndex((g, i) => t >= g[0].s && t < (groups[i + 1]?.[0].s ?? g[g.length - 1].e + 0.4));
  if (gi < 0) return null;
  const g = groups[gi];
  const pop = spring({ frame: f - Math.round(g[0].s * fps), fps, config: { damping: 10, stiffness: 300 } });
  return (
    <div style={{ position: "absolute", left: 100, width: SW - 200, top: 1430, display: "flex", justifyContent: "center", flexWrap: "wrap", gap: cjk ? "0 4px" : "0 26px", direction: isRtl(lang) ? "rtl" : "ltr", scale: `${interpolate(pop, [0, 1], [0.6, 1])}` }}>
      {g.map((w, i) => {
        const clean = upper(w.w.replace(/[.,:;!?"“”„»«…¿¡。、，！？：；「」『』؟،؛۔।]/g, ""), lang);
        return (
          <Comic key={i} size={fitSize(clean, 118, SW - 240, lang)} stroke={18} color={hot && hot.test(clean) ? "#ffea00" : "#fff"}
            style={{ opacity: t >= w.s ? 1 : 0, textShadow: `0 9px 0 ${INK}` }}>
            {clean}
          </Comic>
        );
      })}
    </div>
  );
};

const TitleCard: React.FC<{ title: string; sub: string; part?: string; end: number; lang: string }> = ({ title, sub, part, end, lang }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const SW = React.useContext(StageW);
  const inn = spring({ frame: f, fps, config: { damping: 9, stiffness: 180 } });
  const out = interpolate(f / fps, [end - 0.25, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (f / fps > end) return null;
  const w = Math.min(SW - 100, 980);
  return (
    <div style={{ position: "absolute", left: SW / 2, top: 1420, translate: "-50% -50%", width: w, scale: `${inn * out}`, rotate: "-2deg", background: "#fff", border: `10px solid ${INK}`, borderRadius: 36, padding: "34px 40px 40px", boxShadow: "16px 18px 0 rgba(0,0,0,0.3)" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 18 }}>
        <div style={{ width: 56, height: 56, borderRadius: "50%", background: "#ff4500", border: `7px solid ${INK}` }} />
        <span style={{ fontFamily: "var(--comic)", fontSize: 46, color: INK }}>{channelTag(sub)}</span>
        {part && <span style={{ marginLeft: "auto", fontFamily: "var(--comic)", fontSize: 40, color: "#fff", background: "#ff4500", border: `6px solid ${INK}`, borderRadius: 20, padding: "6px 16px 2px" }}>{part}</span>}
      </div>
      <div style={{ fontFamily: titleFont(lang), fontWeight: 900, direction: isRtl(lang) ? "rtl" : "ltr", fontSize: title.length > 90 ? 50 : 60, lineHeight: 1.12, color: INK }}>{title}</div>
    </div>
  );
};

const TopBar: React.FC<{ sub: string; hideUntil: number }> = ({ sub, hideUntil }) => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const SW = React.useContext(StageW);
  const show = spring({ frame: f - Math.round(hideUntil * fps), fps, config: { damping: 12 } });
  return (
    <>
      <div style={{ position: "absolute", left: 60, width: SW - 120, top: 70, height: 18, background: "rgba(0,0,0,0.25)", borderRadius: 9 }}>
        <div style={{ width: `${(f / durationInFrames) * 100}%`, height: "100%", background: "#fff", borderRadius: 9 }} />
      </div>
      <div style={{ position: "absolute", left: 60, top: 110, scale: `${show}`, transformOrigin: "0 50%", display: "flex", alignItems: "center", gap: 18, padding: "14px 30px 10px", background: "#fff", border: `8px solid ${INK}`, borderRadius: 60, boxShadow: "8px 10px 0 rgba(0,0,0,0.25)", rotate: "-2deg" }}>
        <div style={{ width: 46, height: 46, borderRadius: "50%", background: "#ff4500", border: `6px solid ${INK}` }} />
        <span style={{ fontFamily: "var(--comic)", fontSize: 48, color: INK, letterSpacing: 1 }}>{channelTag(sub)}</span>
      </div>
    </>
  );
};

const CutFlash: React.FC<{ cuts: number[] }> = ({ cuts }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let o = 0;
  for (const c of cuts) {
    const k = f - Math.round(c * fps);
    if (k >= 0 && k < 4) o = Math.max(o, 1 - k / 4);
  }
  return o > 0 ? <AbsoluteFill style={{ background: "#fff", opacity: o * 0.6 }} /> : null;
};

const TO_CLOSE: Record<string, string> = {
  ShirtPantsWB: "Shirt", WalkingWB: "Shirt", PointingFingerWB: "PointingUp", CrossedArmsWB: "ArmsCrossed", BlazerPantsWB: "BlazerBlackTee",
  RestingWB: "Whatever", EasingWB: "Sweater", RoboDanceWB: "Hoodie", Doc: "ButtonShirt",
};
const NEXT_BG: Record<string, string> = { blue: "yellow", yellow: "pink", green: "purple", red: "yellow", purple: "green", pink: "teal", teal: "orange", orange: "blue", night: "red", gray: "yellow" };

// Lange Szenen bekommen am Gag-Moment einen Schnitt in eine Reaktions-Nahaufnahme -> Schnitte alle 2-3 s
export const expand = (scenes: Scene[], minDur: (sc: Scene) => number = () => 3.4): Scene[] => {
  const out: Scene[] = [];
  for (const sc of scenes) {
    const thing = cutToThing(sc);
    if (thing) { out.push(...thing); continue; }
    const dur = sc.end - sc.start;
    const main = sc.actors.find((a) => a.id === sc.particles_actor) ?? sc.actors.find((a) => a.face2 && a.face2 !== "none") ?? sc.actors[0];
    if (dur < minDur(sc) || !main) { out.push(sc); continue; }
    const cut = sc.start + Math.min(dur - 1.2, Math.max(1.4, (sc.beat ?? 0.5) * dur));
    out.push({ ...sc, end: cut, word: "", beat_sfx: "none", particles: "none", punch: false,
      actors: sc.actors.map((a) => ({ ...a, face2: "none", anim2: "none" })) });
    out.push({
      start: cut, end: sc.end, bg: NEXT_BG[sc.bg] ?? "yellow", burst: true, setting: "none",
      actors: [{ ...main, x: 0, size: "close", body: TO_CLOSE[main.body] ?? main.body, face: main.face2 && main.face2 !== "none" ? main.face2 : main.face,
        face2: "none", anim: main.anim2 && main.anim2 !== "none" ? main.anim2 : main.anim, anim2: "none", enter: "none", flip: false }],
      word: sc.word, item: "none", particles: sc.particles, particles_actor: main.id, punch: true, beat: 0.1,
      beat_sfx: sc.beat_sfx && sc.beat_sfx !== "none" ? sc.beat_sfx : sc.word ? "boing" : "none",
    });
  }
  return out;
};

// Am Ende steht der Hinweis auf den nächsten Teil dort, wo sonst Comic-Wort und Sprechblase sind.
// Darum kommt der Gag der letzten Szene vor dem Hinweis, und danach machen Wort und Blase Platz.
const beforeOutro = ({ scenes, outroText, outroStart: at }: AutoProps): Scene[] => (!outroText || at == null ? scenes
  : scenes.map((sc) => (sc.start < at && sc.end > at ? { ...sc, beat: ((sc.beat ?? 0.5) * (at - sc.start)) / (sc.end - sc.start) } : sc)));
const UntilOutro: React.FC<{ sc: Scene; at?: number; children: (sc: Scene) => React.ReactElement }> = ({ sc, at, children }) => {
  const f = useCurrentFrame(), { fps } = useVideoConfig();
  return children(at != null && Math.round(sc.start * fps) + f >= Math.round(at * fps) ? { ...sc, word: "", bubble: "", bubble_actor: "" } : sc);
};

export const AutoStory: React.FC<AutoProps> = (raw) => {
  const lang = raw.lang || "en";
  const ready = useFonts(lang, [raw.title, raw.partLabel, raw.outroText, raw.subreddit, raw.words, raw.scenes, raw.choice]);
  const style = getStyle(raw.style);
  const p = { ...raw, cast: React.useMemo(() => outfits(raw.cast), [raw.cast]),
    scenes: React.useMemo(() => (style.expand ?? expand)(beforeOutro(raw)), [raw, style]) };
  const SceneView = style.Scene ?? AutoScene, Caps = style.Captions ?? Captions, Card = style.TitleCard ?? TitleCard, Bar = style.TopBar ?? TopBar;
  const { fps, width, height } = useVideoConfig();
  const SW = Math.round((1920 * width) / height);
  const k = height / 1920;
  const file = (n: string) => style.sounds?.[n] ?? `sfx_${n}.wav`;
  const hits = soundtrack(p, file);
  const hot = p.hot && p.hot.length ? new RegExp(`^(${p.hot.map((h) => upper(h.replace(/[^\p{L}\p{M}\p{N}']/gu, ""), lang)).filter(Boolean).join("|")})$`) : null;
  const outro = twoLines(p.outroText || "", 22);
  if (!ready) return null;
  return (
    <AbsoluteFill lang={lang} style={{ background: "#000", overflow: "hidden", ...fontVars(lang) }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: SW, height: 1920, scale: `${k}`, transformOrigin: "0 0", overflow: "hidden" }}>
        <StoryContext.Provider value={p}><StageW.Provider value={SW}><StyleContext.Provider value={style}>
          {p.scenes.map((sc, i) => {
            const from = Math.round(sc.start * fps);
            const to = Math.round(sc.end * fps);
            return (
              <Sequence key={i} from={from} durationInFrames={Math.max(1, to - from)} name={`Szene ${i + 1}`}>
                <UntilOutro sc={sc.shown ? { ...sc, item_label: "", word: sc.actors.length ? sc.word : "" } : sc} at={p.outroText ? p.outroStart : undefined}>
                  {(now) => <SceneView sc={now} cast={p.cast} idx={i} lang={lang} />}
                </UntilOutro>
                {sc.shown && <ShownThing sc={sc} cast={p.cast} idx={i} lang={lang} />}
              </Sequence>
            );
          })}
          {p.clips && <Clips clips={p.clips} scenes={raw.scenes} lang={lang} until={p.outroText ? p.outroStart : undefined} />}
          {style.Overlay && !p.plain && <style.Overlay />}
          {style.flash !== false && !p.plain && <CutFlash cuts={p.scenes.slice(1).map((s) => s.start).filter((at) => !p.clips?.some((c) => at > c.start + 0.05 && at < c.end - 0.05))} />}
          {!p.plain && <Bar sub={p.subreddit} hideUntil={p.titleEnd} />}
          {!p.plain && <Card title={p.title} sub={p.subreddit} part={p.partLabel} end={p.titleEnd} lang={lang} />}
          {p.captions && <Caps words={p.words} from={p.titleEnd - 0.05} hot={hot} lang={lang} />}
          {p.outroText && p.outroStart != null && (
            <Sequence from={Math.round(p.outroStart * fps)} layout="none">
              <Pop x={SW / 2} y={430} rot={-5} damping={6}><Stamp text={outro} size={fitSize(outro, 130, SW - 240, lang)} color="#ff4500" /></Pop>
            </Sequence>
          )}
        </StyleContext.Provider></StageW.Provider></StoryContext.Provider>
      </div>
      <Audio src={staticFile(p.voice)} />
      {p.music && <Audio src={staticFile(style.sounds?.music ?? p.music)} volume={(f) => musicVolume(p.musicVolume ?? 0.13, f / fps, p.duration)} loop loopVolumeCurveBehavior="extend" />}
      {hits.map((h, i) => (
        <Sequence key={`s${i}`} from={Math.round(h.at * fps)} layout="none" name={`SFX ${h.name}`}>
          <Audio src={staticFile(file(h.name))} volume={h.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
