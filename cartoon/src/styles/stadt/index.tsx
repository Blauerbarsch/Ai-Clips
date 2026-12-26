// In dieser Stadt: runde Klötzchen-Leute in einer bunten Stadt mit einer verrückten Regel. Bilder: blender/stadt.py, alles selbst entworfen.
import React from "react";
import { Img, random, staticFile } from "remotion";
import type { Actor, Scene } from "../../Auto";
import fig from "../../../public/stadt/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { fitSize, upper } from "../../fonts";
import { snap } from "../../puppet";
import { ALIENS, flatKit, makeStyle3D, moodOf, Part, Room, RoomProps, Shadow, Sprite } from "../../sprite3d";
import { expandRooms, StoryContext, wrap } from "../../stage";

const flat = fig as Record<string, number[]>;
const part = (n: string, ppu: number): Part | undefined => { const v = flat[n]; return v && { file: `stadt/${n}.webp`, w: v[0], h: v[1], px: v[2], py: v[3], ppu }; };
const kit = flatKit("stadt", fig, 520, raum);
const CROWD = ["tim", "bert", "lotte", "mira", "bea", "locke", "kalle", "iro", "opa", "amina"];

// Kamera der Kulissen (ort() in blender/stadt.py): Höhe des Horizonts auf der Bühne und Augenhöhe in Einheiten.
// Daraus folgt, wie groß jemand ist, der bei y auf der Straße steht.
const HORIZON = 908, EYE = 1.7, GROUND = 1016;   // GROUND: dort steht der Riese
const sizeAt = (y: number) => (y - HORIZON) / EYE;

const TOWN = new Set(["none", "outside", "party", "market"]);
const inTown = (sc: Scene) => TOWN.has(sc.setting) || (!!sc.giant && sc.setting !== "space");
const HAPPY = new Set(["froh", "lacht"]), SCARED = new Set(["angst", "schock"]);
const DANCE = /\b(tanz|danc|hüpf|jump|feier|part(y|ies)|celebrat)/i, NOT = /\b(nicht|niemand|kein|nie|nobody|not|never|no one|don't|can't)/i;

/** Regel aus dem Titel: „In dieser Stadt darf niemand niesen“ -> „darf niemand niesen“ */
export const ruleOf = (title: string) => /^\W*(?:in dieser stadt|in this town)\b[\s,:…-]*(.{4,60}?)[.!?…]*$/i.exec(title.split(/[.!?] /)[0])?.[1] ?? "";

const Cloud: React.FC<{ x: number; y: number; s: number }> = ({ x, y, s }) => (
  <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, scale: `${s}` }}>
    {[[-150, 10, 70], [-70, -25, 95], [30, -45, 115], [125, -10, 85], [195, 15, 55]].map(([a, b, r]) => (
      <div key={a} style={{ position: "absolute", left: a - r, top: b - r * 0.85, width: 2 * r, height: 1.7 * r, borderRadius: "50%", background: "radial-gradient(circle at 38% 26%, #fff 45%, #dcefff 78%, #bfdcf5 100%)" }} />
    ))}
  </div>
);

const Sky: React.FC<{ night: boolean; SW: number; at: number }> = ({ night, SW, at }) => (
  <div style={{ position: "absolute", inset: 0, background: night ? "linear-gradient(#0d1440, #26357e 38%, #5a5fae 50%)" : "linear-gradient(#2f93ee, #7cc6fb 34%, #dff3ff 50%)" }}>
    {night ? <>
      {[...Array(46)].map((_, i) => <div key={i} style={{ position: "absolute", left: random(`sx${i}`) * SW, top: random(`sy${i}`) * 760, width: 5 + random(`sr${i}`) * 6, aspectRatio: 1, borderRadius: "50%", background: "#fff", opacity: 0.55 + 0.45 * Math.sin(at * 2 + i) }} />)}
      <div style={{ position: "absolute", left: SW / 2 + 210, top: 250, width: 190, height: 190, borderRadius: "50%", background: "radial-gradient(circle at 36% 32%, #fffbe6, #ffe9a6 70%, #f3cf7a)" }} />
    </> : [...Array(Math.ceil(SW / 520) + 1)].map((_, i) => <Cloud key={i} x={((i * 560 + at * (9 + (i % 3) * 5) + 180) % (SW + 700)) - 300} y={250 + random(`cy${i}`) * 330} s={0.7 + random(`cs${i}`) * 0.6} />)}
  </div>
);

/** Riese hinten auf der Straße: schläft und schnauft, oder ist wach und schaut sich um. */
const Giant: React.FC<{ kind: string; x: number; unit: number; t: number; at: number }> = ({ kind, x, unit, t, at }) => {
  const asleep = kind.endsWith("_schlaf"), p = part(`riese/${kind}`, 300) ?? part(`riese/${kind.replace("_froh", "_wach")}`, 300), breath = Math.sin(at * (asleep ? 1.7 : 3)) * (asleep ? 0.022 : 0.01), up = snap(t, 1.6, 5);
  if (!p) return null;
  return (
    <>
      <Shadow x={x} y={GROUND} r={unit * 1.7} />
      <Sprite p={p} x={x} y={GROUND - (asleep ? 0 : (1 - up) * unit * 0.25)} unit={unit} rot={asleep ? Math.sin(at * 0.85) * 1.2 : Math.sin(at * 1.9) * 3} sx={1 - breath * 0.6} sy={1 + breath} />
      {asleep && [0, 1, 2].map((i) => {
        const age = (at * 0.42 + i / 3) % 1;
        return <div key={i} style={{ position: "absolute", left: x + unit * (0.95 + age * 0.35 + 0.08 * Math.sin(age * 9)), top: GROUND - unit * (2.95 + age * 0.95), fontFamily: "Luckiest", fontSize: unit * (0.2 + age * 0.3), color: "#fff", WebkitTextStroke: "3px #7fa8dc", opacity: Math.min(1, age * 5, (1 - age) * 4), rotate: `${-12 + age * 24}deg` }}>Z</div>;
      })}
    </>
  );
};

/** Die Leute der Stadt: hinten auf der Straße, tanzen, erschrecken oder schauen zu. */
const Crowd: React.FC<{ sc: Scene; SW: number; t: number; at: number; busy: string[]; seed: string; dance: boolean; calm: boolean }> = ({ sc, SW, t, at, busy, seed, dance, calm }) => {
  const main = sc.actors[0], dur = sc.end - sc.start, later = t > (sc.beat ?? 0.5) * dur && main?.face2 && main.face2 !== "none", mood = moodOf(later ? main!.face2! : main?.face ?? "Calm");
  const joy = dance || HAPPY.has(mood) || sc.particles === "confetti" || !!sc.giant?.endsWith("_froh"), scared = !joy && (SCARED.has(mood) || !!sc.giant?.endsWith("_wach")), party = joy || (sc.setting === "party" && !scared);
  const free = CROWD.filter((n) => !busy.includes(n)), n = Math.round((calm ? 4 : party ? 11 : 7) * Math.min(2.4, SW / 1080));
  const people = [...Array(n)].map((_, i) => {
    const r = (k: string) => random(`${seed}${k}${i}`), y = 1010 + Math.pow((i + 0.5) / n, 1.4) * 260, side = i % 2 ? 1 : -1;
    // hinten schmal wie die Straße, vorn über die ganze Breite
    const wide = Math.min(SW * 0.48, sizeAt(y) * 3.1);
    return { y, x: SW / 2 + side * wide * (0.18 + 0.8 * r("x")), who: free[(i * 3 + Math.floor(random(seed) * 10)) % free.length], r: r("p"), flip: r("f") > 0.5 };
  });
  return (
    <>
      {people.map(({ x, y, who, r, flip }, i) => {
        const beat = at * 2.1 + r * 2, hop = party ? Math.abs(Math.sin(beat * Math.PI)) * 0.26 : scared ? Math.abs(Math.sin(at * 17 + r * 9)) * 0.03 : 0, u = sizeAt(y);
        const pose = party ? (Math.floor(beat) % 2 ? "jubel1" : "jubel2") : scared ? "schreck" : "steht";
        return <React.Fragment key={i}>
          <Shadow x={x} y={y} r={u * 0.62} k={1 - hop} />
          <Sprite p={part(`${who}/${pose}`, 260)} x={x} y={y - hop * u} unit={u} flip={flip} rot={party ? Math.sin(beat * Math.PI) * 5 : scared ? Math.sin(at * 23 + r * 9) * 1.4 : Math.sin(at * 1.4 + r * 6) * 1.1} />
        </React.Fragment>;
      })}
    </>
  );
};

/** Straßenschild mit der Regel der Stadt. */
const Sign: React.FC<{ rule: string; lang: string; x: number; y: number; unit: number; t: number }> = ({ rule, lang, x, y, unit, t }) => {
  const lines = wrap(upper(rule, lang), 15).slice(0, 4), long = lines.reduce((a, b) => (b.length > a.length ? b : a), "");
  const size = Math.min(fitSize(long, 200, 2.3 * unit, lang), (1.45 * unit) / lines.length);
  const css: React.CSSProperties = { position: "absolute", left: -1.3 * unit, width: 2.6 * unit, textAlign: "center", fontFamily: "var(--comic)", whiteSpace: "nowrap" };
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, transformOrigin: "0 0", rotate: `${-3 + (1 - snap(t, 1.8, 6)) * 16}deg` }}>
      <Sprite p={part("riese/schild", 300)} x={0} y={0} unit={unit} />
      <div style={{ ...css, top: -3.06 * unit, fontSize: 0.27 * unit, lineHeight: 1, color: "#fff" }}>{lang === "de" ? "IN DIESER STADT" : "IN THIS TOWN"}</div>
      <div style={{ ...css, top: -2.65 * unit, height: 1.42 * unit, display: "flex", flexDirection: "column", justifyContent: "center", fontSize: size, lineHeight: 1.06, color: "#2b2b38" }}>
        {lines.map((l, i) => <div key={i} style={{ color: i === lines.length - 1 ? "#e2392f" : undefined }}>{l}</div>)}
      </div>
    </div>
  );
};

const Town: React.FC<RoomProps> = ({ sc, lang, SW, t, floorY, solo, idx, figures }) => {
  const title = React.useContext(StoryContext)?.title ?? "";
  if (!inTown(sc)) return <Room kit={kit} bg={sc.bg} setting={sc.setting} SW={SW} t={t} floorY={solo ? 1690 : 1440} zoom={solo ? 1.25 : 1} burst={sc.burst} floor />;
  const at = sc.start + t, night = sc.bg === "night", cx = SW / 2, only = sc.actors[0], rule = ruleOf(title), dance = DANCE.test(title) && !NOT.test(title);
  const place = night ? "nacht" : !sc.giant && (sc.setting === "party" || sc.setting === "market" || Math.floor(sc.start / 14) % 2 === 1) ? "platz" : "strasse";
  const h = 1920, w = (h * 3414) / 1920, k = Math.max(1, SW / w) * (1.02 + t * 0.012), side = only && sc.actors.length === 1 ? (only.x > 0 ? -1 : 1) : 0;
  const sign = !!rule && !solo && sc.actors.length === 1 && (!sc.item || sc.item === "none") && !sc.shown && !sc.giant && (idx === 0 || idx % 5 === 3);
  return (
    <>
      <Sky night={night} SW={SW} at={at} />
      <Img src={staticFile(`stadt/ort/${place}.webp`)} style={{ position: "absolute", left: cx - w / 2, top: 0, width: w, height: h, maxWidth: "none", transformOrigin: `50% ${(HORIZON / h) * 100}%`, scale: `${k}` }} />
      {sc.giant && <Giant kind={sc.giant} x={cx + side * 135} unit={(sc.actors.length ? 222 : 245) * (SW > 1500 ? 1.15 : 1)} t={t} at={at} />}
      <Crowd sc={sc} SW={SW} t={t} at={at} busy={figures} seed={`${Math.floor(sc.start / 5)}`} dance={dance} calm={night} />
      {sign && <Sign rule={rule} lang={lang} x={cx + side * Math.min(SW * 0.27, 330)} y={floorY - 60} unit={152} t={t} />}
    </>
  );
};

/** Riese oder Schild brauchen Platz: Eine Figur, die sonst groß in der Mitte steht, geht dafür zur Seite. */
const makeRoom = (scenes: Scene[]): Scene[] => scenes.map((sc, i) => {
  const only: Actor | undefined = sc.actors.length === 1 ? sc.actors[0] : undefined, glad = [...sc.actors.map((a) => a.face2 ?? a.face)].some((f) => HAPPY.has(moodOf(f))) || sc.particles === "confetti", step = !!only && inTown(sc) && (sc.giant ? i % 3 !== 2 || sc.giant !== scenes[i - 1]?.giant : i === 0);
  const giant = glad ? sc.giant?.replace("_wach", "_froh") : sc.giant;   // hat die Hauptfigur gute Laune, freut sich auch der Riese
  const own = sc.giant ? { ...sc, giant, shown: undefined, item: "none", item_label: "", setting: sc.setting === "none" ? "outside" : sc.setting } : sc;
  return step ? { ...own, actors: [{ ...only!, size: "full", x: (i % 2 ? 1 : -1) * (sc.giant || !i ? 0.82 : 0.62) }] } : own;
});

export default makeStyle3D({
  kit, Room: Town, height: 1.86, headTop: 0.62, glass: 0.78, units: { solo: 520, one: 372, two: 325, three: 268 },
  build: { shoulder: [0.51, 0.19], arm: 0.43, fore: 0.37, neck: 0, legs: { hip: [0.2, 0.93], thigh: 0.46, shin: 0.46 } },
  figures: [
    { name: "tim", hair: ["short", "bald"] }, { name: "bert", hair: ["spiky", "short"] }, { name: "lotte", hair: ["long", "bob"] }, { name: "mira", hair: ["buns", "bob", "long"] },
    { name: "bea", hair: ["bun"], gray: ["bun", "buns", "bob", "long", "curly"] }, { name: "locke", hair: ["curly"] }, { name: "kalle", hair: ["cap", "beanie", "short"] }, { name: "iro", hair: ["mohawk"] },
    { name: "opa", hair: ["rim", "bald"] }, { name: "amina", hair: ["hijab"] }, { name: "zorp", hair: [], species: ALIENS },
  ],
}, { expand: (scenes) => expandRooms(makeRoom(scenes)) });
