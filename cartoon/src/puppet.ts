// Gelenkpuppe für gezeichnete Figuren: Der Szenenplan (body, face, anim) wird zu Gelenkwinkeln, daraus entstehen Punkte.
// Die Stile (Strichmännchen, Papier, Schatten) zeichnen nur noch ihre eigene Haut über dieselben Punkte.
import { interpolate, random } from "remotion";

export type Actor = {
  id: string; x: number; size: "full" | "close"; body: string; face: string; face2?: string; anim: string; anim2?: string;
  talk: boolean; flip?: boolean; enter?: "none" | "left" | "right";
};
// outfit: Kleidung der Figur in der ganzen Story (outfit.tsx)
// species: Mensch, Raumfahrer, Alien-Art oder Roboter (space.tsx); dome = trägt gerade einen Glashelm
export type Look = { hair: string; color: string; accessory?: string; facialHair?: string; species?: string; dome?: boolean; outfit?: string };

// Winkel in Grad, 0 = nach unten, positiv = nach rechts. a/e = Oberarm/Ellbogen, h/k = Hüfte/Knie (e, k relativ).
export type Pose = {
  aL: number; eL: number; aR: number; eR: number; hL: number; kL: number; hR: number; kR: number;
  lean: number; head: number; shrug: number; crouch: number; lift: number; dx: number;
};
export type Build = { torso: number; arm: number; fore: number; thigh: number; shin: number; neck: number; headR: number; shoulder: number; hip: number };
export type Pt = [number, number];
export type Rig = {
  hip: Pt; chest: Pt; head: Pt; headRot: number; lean: number; air: number;
  shL: Pt; elL: Pt; haL: Pt; shR: Pt; elR: Pt; haR: Pt;
  hiL: Pt; knL: Pt; foL: Pt; hiR: Pt; knR: Pt; foR: Pt;
};

const RAD = Math.PI / 180;
const TAU = Math.PI * 2;
// Arme werden „nach außen“ angegeben: [links, Ellbogen links, rechts, Ellbogen rechts]
type Arms = [number, number, number, number];
const REST: Arms = [17, -9, 17, -9];
const ARMS: Record<string, Arms> = {
  PointingFingerWB: [18, -9, 84, 4], CrossedArmsWB: [24, -122, 24, -122], ArmsCrossed: [24, -122, 24, -122],
  RestingWB: [50, -104, 50, -104], EasingWB: [17, -9, 50, -104], BlazerPantsWB: [50, -104, 17, -9], RoboDanceWB: [84, -84, 84, 84],
  Doc: [17, -9, 26, -112], Coffee: [17, -9, 24, 112], Device: [17, -9, 26, 104], Explaining: [36, 78, 36, 78],
  PointingUp: [50, -104, 34, 140], Paper: [32, -88, 32, -88], Gaming: [32, -88, 32, -88], Whatever: [44, 66, 44, 66], Killer: [17, -9, 46, 98],
};
// Was die Figur in der rechten Hand oder vor sich hält
export const HELD: Record<string, "mug" | "phone" | "paper" | "pad" | "knife" | "board"> = {
  Coffee: "mug", Device: "phone", Paper: "paper", Gaming: "pad", Killer: "knife", Doc: "board",
};
const TWO_HANDED = new Set(["Paper", "Gaming"]);
export const FEAR = new Set(["Fear", "ConcernedFear", "Hectic"]);
export const RAGE = new Set(["Angry", "Rage", "VeryAngry", "Monster"]);

const pose = (arms: Arms, o: Partial<Pose> = {}): Pose => ({
  aL: -arms[0], eL: -arms[1], aR: arms[2], eR: arms[3], hL: -9, kL: 0, hR: 9, kR: 0,
  lean: 0, head: 0, shrug: 0, crouch: 0, lift: 0, dx: 0, ...o,
});
export const mix = (a: Pose, b: Pose, k: number): Pose => {
  const out = {} as Pose;
  (Object.keys(a) as (keyof Pose)[]).forEach((n) => { out[n] = a[n] + (b[n] - a[n]) * k; });
  return out;
};
// Weiches Zufallswandern zwischen -1 und 1
const drift = (seed: string, t: number, rate: number) => {
  const p = t * rate, i = Math.floor(p), k = p - i, s = k * k * (3 - 2 * k);
  return (random(`${seed}${i}`) * (1 - s) + random(`${seed}${i + 1}`) * s) * 2 - 1;
};

/** Eine Haltung zum Zeitpunkt t (Sekunden seit Szenenbeginn). talk = 0..1, wie laut gerade gesprochen wird. */
export const poseAt = (body: string, face: string, anim: string, t: number, seed: string, talk: number, dir: number): Pose => {
  const held = !!HELD[body];
  const free = (mine: Arms): Arms => {   // Hände, die etwas halten, behalten ihre Haltung
    const base = ARMS[body] ?? REST;
    return TWO_HANDED.has(body) ? base : held ? [mine[0], mine[1], base[2], base[3]] : mine;
  };
  const c = Math.sin(t * TAU * 0.55);
  switch (anim) {
    case "walk": case "sneak": {
      const sneak = anim === "sneak";
      const ph = t * TAU * (sneak ? 0.95 : 1.55);
      const s = Math.sin(ph), q = Math.cos(ph), amp = sneak ? 27 : 31;
      const bend = (v: number) => -(8 + Math.max(0, v) * (sneak ? 74 : 56)) * dir;
      const arms = free(sneak ? [32, 96, 32, 96] : [0, 0, 0, 0]);
      const p = pose(arms, { hL: s * amp, hR: -s * amp, kL: bend(q * dir), kR: bend(-q * dir), lean: (sneak ? 15 : 7) * dir, head: sneak ? -7 * dir + c * 5 : s * 3 });
      if (!sneak && !TWO_HANDED.has(body)) {
        p.aL = -s * 36; p.eL = 26 * dir;
        if (!held) { p.aR = s * 36; p.eR = 26 * dir; }
      }
      return p;
    }
    case "laugh": {
      const b = Math.abs(Math.sin(t * TAU * 2.4));
      return pose(free([30, -98 + b * 10, 42 + b * 14, 58]), { lean: -8 + b * 9, head: -12 + b * 13, shrug: b * 16, crouch: 6 + b * 12, hL: -15, hR: 15 });
    }
    case "shake": {
      const j = (n: string) => (random(`${seed}${n}${Math.floor(t * 30)}`) - 0.5);
      const arms = free(RAGE.has(face) ? [48, 92, 48, 92] : FEAR.has(face) ? [40, 136, 40, 136] : [38, 80, 38, 80]);
      return pose(arms.map((a, i) => a + j(`a${i}`) * 15) as Arms, {
        lean: j("l") * 5, head: j("h") * 11, shrug: 17, dx: j("x") * 17, hL: -14, hR: 14, crouch: 13 + j("c") * 6 });
    }
    case "sob": {
      const b = Math.sin(t * TAU * 2.6);
      return pose(free([34, 146 + b * 4, 34, 146 - b * 4]), { lean: 5 * dir + b, head: 11 * dir + b * 4, shrug: 15 + b * 10, crouch: 15 + b * 4 });
    }
    case "jump": {
      const ph = (t * 1.55) % 1, up = Math.max(0, Math.sin((ph - 0.18) / 0.82 * Math.PI)), low = ph < 0.18 ? Math.sin(ph / 0.18 * Math.PI) : 0;
      return pose(free([146 - low * 92, 12, 146 - low * 92, 12]), {
        lift: up * 165, crouch: low * 40, hL: -12 - up * 20, hR: 12 + up * 20, kL: up * 46, kR: -up * 46, head: Math.sin(t * TAU * 1.55) * 6 });
    }
    default: {
      let arms = ARMS[body] ?? REST;
      let shrug = body === "Whatever" ? 22 : c * 2, crouch = 0, lean = Math.sin(t * TAU * 0.28 + random(seed) * 6) * 2.2;
      // Starke Gefühle zeigen sich auch in den Händen, wenn die Haltung sonst nur „stehen“ wäre
      if (!ARMS[body] || held) {
        if (face === "Awe") { arms = free([52, 90, 52, 90]); shrug = 15; lean -= 6 * dir; }
        else if (FEAR.has(face)) { arms = free([38, 138, 38, 138]); shrug = 18; crouch = 9; }
        else if (RAGE.has(face)) { arms = free([40, -74, 40, -74]); shrug = 9; lean += 7 * dir; }
        else if (face === "Suspicious") { arms = free([24, -122, 16, 176]); lean += 5 * dir; }
        else if (face === "Tired" || face === "Solemn") { shrug = -9; lean += 6 * dir; crouch = 6; }
      }
      const p = pose(arms, { lean, shrug, crouch, head: c * 2 + drift(`${seed}h`, t, 1.1) * 4 });
      if (talk > 0 && !TWO_HANDED.has(body)) {   // beim Reden gestikulieren
        const g1 = drift(`${seed}g`, t, 2.3), g2 = drift(`${seed}k`, t, 2.1);
        const open = arms === REST || !ARMS[body] ? 1 : 0.35;
        p.aL -= talk * open * (16 + g1 * 15); p.eL -= talk * open * (52 + g2 * 38);
        if (!held) { p.aR += talk * open * (10 + g2 * 15); p.eR += talk * open * (34 + g1 * 46); }
        p.head += g1 * 6 * talk;
      }
      return p;
    }
  }
};

const to = (p: Pt, ang: number, len: number): Pt => [p[0] + Math.sin(ang * RAD) * len, p[1] + Math.cos(ang * RAD) * len];

/** Gelenkwinkel -> Punkte. Nullpunkt ist der Boden zwischen den Füßen; der tiefere Fuß steht immer auf dem Boden. */
export const solve = (p: Pose, b: Build, flip = false): Rig => {
  const hip0: Pt = [0, 0];
  const cr = p.crouch;
  const leg = (s: number, h: number, k: number) => {
    const hi: Pt = [s * b.hip, 0];
    const kn = to(hi, h + s * cr, b.thigh);
    return { hi, kn, fo: to(kn, h + k - s * cr, b.shin) };
  };
  const L = leg(-1, p.hL, p.kL), R = leg(1, p.hR, p.kR);
  const chest = to(hip0, 180 - p.lean, b.torso);
  const ax: Pt = [Math.cos(p.lean * RAD), Math.sin(p.lean * RAD)];
  const arm = (s: number, a: number, e: number) => {
    const sh: Pt = [chest[0] + ax[0] * b.shoulder * s, chest[1] + ax[1] * b.shoulder * s + b.torso * 0.12 - p.shrug * 0.6];
    const el = to(sh, a - p.lean * 0.4, b.arm);
    return { sh, el, ha: to(el, a + e - p.lean * 0.4, b.fore) };
  };
  const AL = arm(-1, p.aL, p.eL), AR = arm(1, p.aR, p.eR);
  const headRot = p.head + p.lean * 0.6;
  const head = to(chest, 180 - headRot, b.neck + b.headR);
  const ground = Math.max(L.fo[1], R.fo[1]);
  const m = flip ? -1 : 1;
  const mv = (q: Pt): Pt => [(q[0] + p.dx) * m, q[1] - ground - p.lift];
  const [l, r, al, ar] = flip ? [R, L, AR, AL] : [L, R, AL, AR];
  return {
    hip: mv(hip0), chest: mv(chest), head: mv(head), headRot: headRot * m, lean: p.lean * m, air: p.lift,
    shL: mv(al.sh), elL: mv(al.el), haL: mv(al.ha), shR: mv(ar.sh), elR: mv(ar.el), haR: mv(ar.ha),
    hiL: mv(l.hi), knL: mv(l.kn), foL: mv(l.fo), hiR: mv(r.hi), knR: mv(r.kn), foR: mv(r.fo),
  };
};

// Federnder Übergang mit etwas Überschwingen (k in Sekunden seit Auslösung)
export const snap = (k: number, freq = 2.6, damp = 7) => (k <= 0 ? 0 : 1 - Math.exp(-damp * k) * Math.cos(TAU * freq * k));

/** Alles, was eine Figur in dieser Szene zu diesem Zeitpunkt tut. */
export const act = (a: Actor, t: number, dur: number, beat: number, seed: string, talk: number, x: number, SW: number, cx: number) => {
  const walkIn = a.enter === "left" || a.enter === "right";
  const tIn = walkIn ? Math.min(1.2, dur * 0.5) : 0;
  const px = walkIn ? interpolate(t, [0, tIn], [cx + (a.enter === "left" ? -1 : 1) * SW * 0.46, x], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : x;
  const walking = walkIn && t < tIn;
  // Beim Hereinlaufen schaut die Figur in Laufrichtung
  const flip = walking ? a.enter === "right" : !!a.flip;
  const face2 = a.face2 && a.face2 !== "none" ? a.face2 : a.face;
  const anim2 = a.anim2 && a.anim2 !== "none" ? a.anim2 : a.anim;
  const tk = a.talk ? talk : 0;
  const first = poseAt(a.body, a.face, a.anim, t, seed, tk, 1);
  const second = poseAt(a.body, face2, anim2, t, seed, tk, 1);
  let p = t < beat ? first : mix(first, second, snap(t - beat));
  if (walkIn) p = mix(poseAt(a.body, a.face, a.anim === "sneak" ? "sneak" : "walk", t, seed, 0, 1), p, Math.min(1, Math.max(0, (t - tIn + 0.1) / 0.2)));
  const hit = t - beat;   // kurzes Zusammenziehen am Gag-Moment
  const squash = hit > 0 && face2 !== a.face ? Math.exp(-hit * 9) * Math.sin(hit * 30) * 0.09 : 0;
  return { x: px, flip, pose: p, face: t < beat ? a.face : face2, prev: a.face, since: hit, squash, walking };
};

// ---------------------------------------------------------------- Mimik
export type Expr = {
  eye: "round" | "wide" | "happy" | "closed" | "squint" | "half" | "tight" | "dot" | "love";
  brow: number; browY?: number; browSkew?: number;   // brow > 0 = besorgt (innen hoch), < 0 = wütend (innen tief)
  mouth: "smile" | "grin" | "laugh" | "flat" | "frown" | "wavy" | "grit" | "o" | "smirk" | "wail" | "fangs" | "chew";
  pupil?: number; blush?: boolean; vein?: boolean; sweat?: boolean; tears?: boolean; bags?: boolean;
};
export const EXPR: Record<string, Expr> = {
  Calm: { eye: "round", brow: 0, mouth: "smile" }, Smile: { eye: "round", brow: 4, mouth: "smile", blush: true },
  SmileBig: { eye: "round", brow: 4, browY: -10, mouth: "grin", blush: true }, SmileLol: { eye: "tight", brow: 8, mouth: "laugh", blush: true },
  Cute: { eye: "wide", brow: 8, mouth: "smile", pupil: 1.6, blush: true }, Cheeky: { eye: "half", brow: -4, browSkew: 14, mouth: "smirk" },
  LoveGrin: { eye: "love", brow: 8, mouth: "grin", blush: true }, EatingHappy: { eye: "happy", brow: 6, mouth: "chew", blush: true },
  Angry: { eye: "round", brow: -22, mouth: "frown", pupil: 0.85 }, Rage: { eye: "wide", brow: -30, mouth: "wail", pupil: 0.55, vein: true },
  VeryAngry: { eye: "squint", brow: -28, mouth: "grit", vein: true }, Serious: { eye: "half", brow: -10, mouth: "flat" },
  Contempt: { eye: "half", brow: -8, browSkew: 10, mouth: "smirk" }, Suspicious: { eye: "squint", brow: -12, browSkew: 16, mouth: "flat" },
  Fear: { eye: "wide", brow: 22, browY: -8, mouth: "wavy", pupil: 0.5, sweat: true },
  ConcernedFear: { eye: "wide", brow: 24, browY: -12, mouth: "wail", pupil: 0.45, sweat: true },
  Concerned: { eye: "round", brow: 18, mouth: "frown" }, Awe: { eye: "wide", brow: 8, browY: -22, mouth: "o", pupil: 0.55 },
  Hectic: { eye: "tight", brow: 24, mouth: "wail", tears: true }, Tired: { eye: "half", brow: 12, mouth: "wavy", bags: true },
  Solemn: { eye: "closed", brow: 10, mouth: "flat" }, Blank: { eye: "dot", brow: 0, mouth: "flat" },
  EyesClosed: { eye: "closed", brow: 4, mouth: "smile" }, Driven: { eye: "round", brow: -14, mouth: "smirk" },
  Monster: { eye: "wide", brow: -30, mouth: "fangs", pupil: 0.4 },
};

// Frisuren des Szenenplans auf wenige gezeichnete Formen verteilen
export type HairKind = "bald" | "rim" | "short" | "spiky" | "long" | "bun" | "buns" | "curly" | "mohawk" | "beanie" | "cap" | "hijab" | "bob";
export const hairKind = (h: string): HairKind => {
  if (h === "Bald") return "bald";
  if (h === "BaldSides") return "rim";
  if (h === "Mohawk") return "mohawk";
  if (h === "Buns") return "buns";
  if (/Bun/.test(h)) return "bun";
  if (h === "Beanie" || h === "Turban") return "beanie";
  if (h === "HatHip") return "cap";
  if (h === "Hijab") return "hijab";
  if (/Afro|Curly|Twists/.test(h)) return "curly";
  if (/^(Long|MediumLong|LongBangs|CornRows)/.test(h)) return "long";
  if (/Medium|Bangs/.test(h) && h !== "MediumShort") return "bob";
  if (/Messy|Pomp|Volumed/.test(h)) return "spiky";
  return "short";
};
const HAIRS = ["#3a2a2a", "#6b4226", "#a5522d", "#e08a2e", "#f0c14b", "#2b2b3a", "#7a3b52"];
export const hairColor = (id: string, l: Look) => (/Gray/.test(l.hair) ? "#d6d6de" : HAIRS[Math.floor(random(`hc${id}${l.hair}`) * HAIRS.length)]);

// Farbe aufhellen (k > 0) oder abdunkeln (k < 0)
export const shade = (hex: string, k: number) => {
  let h = hex.replace("#", "");
  if (h.length === 3) h = [...h].map((c) => c + c).join("");
  const goal = k > 0 ? 255 : 0, f = Math.abs(k);
  return "#" + [0, 2, 4].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - f) + goal * f).toString(16).padStart(2, "0")).join("");
};
