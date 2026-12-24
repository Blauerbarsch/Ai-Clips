// Gemeinsames Gerüst für Stile mit Gelenkpuppen: Aufstellung, Sprechen im Takt der Stimme, Untertitel-Gruppen.
import React from "react";
import { random, useCurrentFrame, useVideoConfig } from "remotion";
import { StageW } from "./kit";
import { upper } from "./fonts";
import { cutToThing } from "./cut";
import { act } from "./puppet";
import { needsDome } from "./space";

import type { AutoProps, Scene, SceneProps } from "./Auto";

export type Word = { s: number; e: number; w: string };
/** Alle Angaben zum Video (Wortzeiten, Part, Abstimmung ...), für Stile, die mehr als ihre Szene brauchen. */
export const StoryContext = React.createContext<AutoProps | null>(null);
// Schnittfolge für Stile mit Räumen: lange Szenen bekommen am Gag-Moment eine Nahaufnahme, der Ort bleibt erhalten.
export const expandRooms = (scenes: Scene[]): Scene[] => {
  const place = (i: number) => {
    for (let k = i; k >= 0; k--) if (scenes[k].setting !== "none") return scenes[k];
    return scenes.find((s) => s.setting !== "none");
  };
  const out: Scene[] = [];
  scenes.forEach((raw, i) => {
    const at = raw.setting === "none" ? place(i) : raw;
    const sc = at ? { ...raw, setting: at.setting, setting_label: at.setting_label } : raw;
    const thing = cutToThing(sc);
    if (thing) { out.push(...thing); return; }
    const dur = sc.end - sc.start;
    const main = sc.actors.find((a) => a.id === sc.particles_actor) ?? sc.actors.find((a) => a.face2 && a.face2 !== "none") ?? sc.actors[0];
    if (dur < 3.4 || !main) { out.push(sc); return; }
    const cut = sc.start + Math.min(dur - 1.2, Math.max(1.4, (sc.beat ?? 0.5) * dur));
    const keep = (v?: string) => !!v && v !== "none";
    out.push({ ...sc, end: cut, word: "", beat_sfx: "none", particles: "none", punch: false, burst: false, actors: sc.actors.map((a) => ({ ...a, face2: "none", anim2: "none" })) });
    out.push({ ...sc, start: cut, burst: sc.burst || !!sc.word, item: "none", shown: undefined, item_label: "", bubble: "", bubble_actor: "", punch: true, beat: 0.1, particles_actor: main.id,
      beat_sfx: keep(sc.beat_sfx) ? sc.beat_sfx : sc.word ? "boing" : "none",
      actors: [{ ...main, x: 0, size: "close", face: keep(main.face2) ? main.face2! : main.face, face2: "none", anim: keep(main.anim2) ? main.anim2! : main.anim, anim2: "none", enter: "none", flip: false }] });
  });
  return out;
};

export const beatOf = (sc: Scene) => { const d = sc.end - sc.start; return Math.min(d - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * d)); };

// Wie weit der Mund gerade offen ist: folgt den Wortzeiten der Stimme
export const talkAt = (words: Word[], t: number) => {
  const w = words.find((x) => t >= x.s - 0.02 && t < x.e + 0.03);
  if (!w) return 0;
  const n = Math.max(1, Math.round(w.w.length / 3)), u = (t - w.s) / Math.max(0.08, w.e - w.s);
  return 0.35 + 0.65 * Math.abs(Math.sin(u * n * Math.PI));
};
export const isSpeaking = (words: Word[], t: number) => words.some((x) => t >= x.s - 0.1 && t < x.e + 0.25);

/** Wer steht wo, in welcher Haltung, mit welchem Blick. fps: Bilder pro Sekunde der Bewegung (Papier läuft in 12er-Schritten). */
export const useStage = ({ sc, cast, idx }: SceneProps, step = 0) => {
  const words = React.useContext(StoryContext)?.words ?? [];
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const SW = React.useContext(StageW);
  const real = f / fps;
  const t = step ? Math.floor(real * step + 0.001) / step : real;
  const cx = SW / 2, spread = Math.min(SW * 0.3, 700), dur = sc.end - sc.start, beat = beatOf(sc);
  const mouth = talkAt(words, sc.start + t), speaking = isSpeaking(words, sc.start + t) ? 1 : 0;
  const many = sc.actors.length > 1;
  const ix = sc.actors.length !== 1 ? cx : cx + (sc.item_x ?? 0) * spread;   // mehrere Figuren: Gegenstand steht zwischen ihnen
  const alone = sc.actors.length === 1;
  const hasItem = !!sc.shown || (!!sc.item && sc.item !== "none");
  const actors = sc.actors.map((a, i) => {
    const close = alone && !hasItem && (a.size === "close");
    // Allein mit Gegenstand: Figur und Gegenstand teilen sich das Bild
    let ax = Math.max(-1, Math.min(1, a.x));
    if (alone && hasItem && Math.abs(ax - (sc.item_x ?? 0)) < 0.7) ax = (sc.item_x ?? 0) > 0 ? -0.7 : 0.7;
    const x = cx + ax * spread;
    const seed = `${idx}${a.id}`;
    const st = act(a as any, t, dur, beat, seed, speaking, x, SW, cx);
    const others = sc.actors.filter((o) => o.id !== a.id);
    const goal = st.walking ? cx : others.length ? cx + others[0].x * spread : hasItem ? ix : cx;
    const roam = Math.sin(t * 0.9 + i * 2 + random(seed) * 5) * 0.35;
    const look: [number, number] = Math.abs(goal - st.x) < 60 ? [roam, 0] : [Math.sign(goal - st.x) * 0.75 + roam * 0.2, t > beat && hasItem && alone ? 0.35 : 0];
    const bl = (t + random(`${seed}b`) * 2.6) % 2.7;
    // Figuren schauen sich an, auch wenn der Plan es vergessen hat
    const flip = st.walking || !others.length ? st.flip : goal < st.x;
    return { ...st, a, seed, close, flip, look, blink: bl < 0.13, open: a.talk ? mouth : 0, cast: { ...(cast[a.id] ?? { hair: "Short", color: "#ffd54f" }), dome: needsDome(sc.setting, cast[a.id]?.species) }, pop: st.since > 0 ? Math.exp(-st.since * 7) : 0 };
  });
  return { t, real, f, fps, SW, cx, dur, beat, spread, ix, many, hasItem, actors };
};
export type Staged = ReturnType<typeof useStage>["actors"][number];

export const useCaptionGroup = (words: Word[], from: number, size = 3) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const groups = React.useMemo(() => {
    const out: Word[][] = [];
    let cur: Word[] = [], len = 0;
    for (const w of words) {
      if (w.s < from) continue;
      if (cur.length && len + w.w.length > 17) { out.push(cur); cur = []; len = 0; }
      cur.push(w); len += w.w.length + 1;
      if (cur.length >= size || /[.,:!?。、！？؟،।]["“”«]?$/.test(w.w)) { out.push(cur); cur = []; len = 0; }
    }
    if (cur.length) out.push(cur);
    return out;
  }, [words, from, size]);
  const i = groups.findIndex((q, k) => t >= q[0].s && t < (groups[k + 1]?.[0].s ?? q[q.length - 1].e + 0.4));
  return i < 0 ? null : { t, f, fps, i, group: groups[i] };
};
export const cleanWord = (w: string, lang: string) => upper(w.replace(/[.,:;!?"“”„»«…¿¡。、，！？：；「」『』؟،؛۔।]/g, ""), lang);
// Zeilenumbruch nach n Zeichen, bei Schriften ohne Leerzeichen (Japanisch, Chinesisch) mitten im Text
export const wrap = (s: string, n: number) => (/[\u3040-\u30ff\u4e00-\u9fff]/.test(s) ? s.match(new RegExp(`.{1,${Math.ceil(n * 0.6)}}`, "gu")) ?? [s]
  : s.split(/\s+/).reduce<string[]>((o, w) => {
    const l = o[o.length - 1];
    if (l !== undefined && (l + " " + w).length <= n) o[o.length - 1] = l + " " + w; else o.push(w);
    return o;
  }, []));
/** Schrift für Texte in SVG, passend zur Sprache */
export const COMIC: React.CSSProperties = { fontFamily: "var(--comic, Luckiest)", fontWeight: "var(--comic-weight, 400)" as any };

// Partikel mit eigener Zeichnung je Stil. draw bekommt Ort, Drehung, Alter (0..1) und Nummer.
type Bit = { x: number; y: number; rot: number; age: number; i: number; r: number };
export const bits = (kind: string, x: number, y: number, t: number, SW: number, draw: (b: Bit) => React.ReactNode): React.ReactNode[] => {
  const conf = kind === "confetti", n = conf ? Math.round(56 * Math.min(2, SW / 1080)) : kind === "tears" ? 16 : 9, life = conf ? 3 : kind === "steam" ? 1.3 : 0.85;
  if (t < 0 || kind === "none") return [];
  return [...Array(n)].map((_, i) => {
    const r1 = random(`${kind}p${i}`), r2 = random(`${kind}q${i}`), r3 = random(`${kind}r${i}`), born = (i / n) * (conf ? 0.2 : life);
    const age = conf ? t - born : (((t - born) % life) + life) % life;
    if (age < 0 || age > life) return null;
    const s = i % 2 ? 1 : -1;
    const [px, py] = conf ? [x + (r1 - 0.5) * 1500 * (SW / 1080) * (1 - Math.exp(-age * 2)), y - (900 + r2 * 900) * (1 - Math.exp(-age * 2.2)) * 0.62 + 300 * age * age]
      : kind === "tears" ? [x + s * (70 + (240 + r1 * 240) * age), y - (380 + r2 * 200) * age + 1050 * age * age]
      : kind === "steam" ? [x + s * (60 + r1 * 90) + s * age * 60, y - 110 - age * 240]
      : kind === "sweat" ? [x + s * (120 + r1 * 40 + age * 70), y - 70 - 110 * age + 520 * age * age]
      : [x + (r1 - 0.5) * 420 * age * 1.6, y + 60 - (260 + r2 * 260) * age + 1500 * age * age];
    return <React.Fragment key={i}>{draw({ x: px, y: py, rot: conf ? age * 420 * (r3 - 0.5) + r1 * 360 : (r3 - 0.5) * 40, age: age / life, i, r: r3 })}</React.Fragment>;
  });
};
