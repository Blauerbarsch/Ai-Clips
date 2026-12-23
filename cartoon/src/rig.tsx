// Gesichter und Gelenke für Figuren aus Formen. Übersetzt die Namen aus dem Szenenplan (rvf/cartoon_plan.py)
// in Zahlen, damit jeder Stil dieselben Gefühle und Haltungen zeigt und nur noch zeichnen muss.
import React from "react";

/* ---- Gesicht ---- */
export type Expr = {
  lid: number; low: number; // Lider oben/unten: 0 = offen, 1 = zu
  pupil: number; look: [number, number]; // Pupille relativ zum Auge, Blick -1..1
  brow: [number, number]; // Höhe (+ = hoch), Neigung (+ = besorgt, - = wütend)
  mouth: [number, number, number]; // halbe Breite, Öffnung, Biegung (+ = lächeln)
  teeth?: boolean; skew?: number; // skew: Mund und Braue schief
  extra?: "blush" | "hearts" | "vein" | "bags" | "shut" | "stars";
};
const e = (lid: number, low: number, pupil: number, look: [number, number], brow: [number, number], mouth: [number, number, number], o: Partial<Expr> = {}): Expr =>
  ({ lid, low, pupil, look, brow, mouth, ...o });
export const EXPR: Record<string, Expr> = {
  Calm: e(0.15, 0, 0.42, [0, 0], [0, 0], [34, 0, 10]),
  Smile: e(0.08, 0.12, 0.44, [0, 0], [6, 4], [46, 0, 26]),
  SmileBig: e(0, 0.18, 0.44, [0, 0], [14, 6], [54, 40, 22], { teeth: true, extra: "blush" }),
  SmileLol: e(1, 0, 0.4, [0, 0], [16, 8], [62, 62, 24], { teeth: true, extra: "shut" }),
  Cute: e(0, 0.1, 0.62, [0, 0.1], [12, 12], [26, 0, 18], { extra: "blush" }),
  Cheeky: e(0.35, 0.2, 0.42, [0.5, 0], [6, -4], [44, 0, 22], { skew: 14 }),
  LoveGrin: e(0, 0.1, 0.4, [0, 0], [16, 10], [52, 34, 24], { teeth: true, extra: "hearts" }),
  EatingHappy: e(1, 0, 0.4, [0, 0], [10, 6], [30, 22, 14], { extra: "shut" }),
  Angry: e(0.34, 0.16, 0.34, [0, 0], [-14, -24], [40, 0, -22]),
  Rage: e(0.14, 0.12, 0.22, [0, 0], [-10, -32], [60, 58, -16], { teeth: true, extra: "vein" }),
  VeryAngry: e(0.24, 0.14, 0.26, [0, 0], [-14, -30], [54, 34, -20], { teeth: true, extra: "vein" }),
  Serious: e(0.4, 0.08, 0.38, [0, 0], [-8, -8], [34, 0, -4]),
  Contempt: e(0.5, 0.1, 0.38, [0.6, 0], [-4, -6], [36, 0, -10], { skew: 16 }),
  Suspicious: e(0.5, 0.26, 0.34, [0.75, 0], [-6, -12], [30, 0, -8], { skew: 12 }),
  Fear: e(0, 0, 0.18, [0, 0], [26, 24], [44, 40, -18], { teeth: true }),
  ConcernedFear: e(0, 0, 0.2, [0.3, 0.1], [22, 26], [38, 18, -18], { teeth: true }),
  Concerned: e(0.1, 0, 0.4, [0.2, 0.2], [12, 20], [30, 0, -16]),
  Awe: e(0, 0, 0.24, [0, 0], [30, 8], [28, 50, -4]),
  Hectic: e(0, 0, 0.2, [-0.1, 0], [24, 22], [52, 44, -22], { teeth: true }),
  Tired: e(0.62, 0.1, 0.4, [0, 0.5], [2, 14], [28, 0, -8], { extra: "bags" }),
  Solemn: e(0.45, 0, 0.4, [0, 0.4], [4, 16], [28, 0, -12]),
  Blank: e(0.12, 0, 0.2, [0, 0], [8, 0], [26, 0, 0]),
  EyesClosed: e(1, 0, 0.4, [0, 0], [4, 4], [32, 0, 10], { extra: "shut" }),
  Driven: e(0.2, 0.14, 0.4, [0, 0], [-6, -18], [46, 24, 12], { teeth: true, extra: "stars" }),
  Monster: e(0.1, 0.1, 0.16, [0, 0], [-12, -30], [66, 50, 18], { teeth: true }),
};
export const faceOf = (name: string): Expr => EXPR[name] ?? EXPR.Calm;

export type FaceProps = {
  face: string; talking?: boolean; f: number; seed?: number; // f = Bildnummer
  ink?: string; skin?: string; // skin = Farbe der Lider
  gap?: number; r?: number; sw?: number; // Augenabstand, Augengröße, Strichstärke
  brow?: string; mouthY?: number; white?: string; lashes?: boolean; glasses?: string; blush?: string; mouthScale?: number;
};
let uid = 0;
// Zeichnet um den Punkt zwischen den Augen (0,0), etwa 200 breit. Blinzelt und spricht von selbst.
export const Face: React.FC<FaceProps> = ({ face, talking, f, seed = 0, ink = "#1b1b1b", skin = "#fff", gap = 50, r = 42, sw = 8, brow, mouthY = 92, white = "#fff", lashes, glasses, blush = "#ff8a80", mouthScale = 1 }) => {
  const [id] = React.useState(() => `face${uid++}`);
  const x = faceOf(face);
  const blink = (f + seed * 37) % 83 < 4 && x.extra !== "shut";
  const shut = x.extra === "shut" || blink;
  const line = { stroke: ink, strokeWidth: sw, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, fill: "none" };
  const jitter = x.pupil <= 0.2 ? Math.sin(f * 1.9) * 1.6 : 0;
  const ry = r * 1.08;
  const eyes = [-1, 1].map((s) => {
    const cx = s * gap;
    const up = -ry + x.lid * 2 * ry, dn = ry - x.low * 2 * ry;
    const tilt = -x.brow[1] * 0.25 * s;
    return (
      <g key={s}>
        {shut ? (
          <path d={x.extra === "shut" && x.brow[0] > 8 ? `M${cx - r * 0.8} 8 Q ${cx} ${-r * 0.8} ${cx + r * 0.8} 8` : `M${cx - r * 0.8} 0 Q ${cx} ${r * 0.55} ${cx + r * 0.8} 0`} {...line} strokeWidth={sw * 1.25} />
        ) : (
          <>
            <clipPath id={`${id}${s}`}><ellipse cx={cx} cy={0} rx={r} ry={ry} /></clipPath>
            <ellipse cx={cx} cy={0} rx={r} ry={ry} fill={white} />
            <g clipPath={`url(#${id}${s})`}>
              {x.extra === "hearts" ? (
                <path transform={`translate(${cx} 4) scale(${r / 40 * (1 + Math.sin(f / 4) * 0.08)})`} d="M0 26 C-40 -4 -26 -30 0 -12 C26 -30 40 -4 0 26Z" fill="#ff2e63" />
              ) : (
                <>
                  <circle cx={cx + x.look[0] * r * 0.42 + jitter} cy={x.look[1] * r * 0.4} r={r * x.pupil} fill={ink} />
                  <circle cx={cx + x.look[0] * r * 0.42 - r * x.pupil * 0.35} cy={x.look[1] * r * 0.4 - r * x.pupil * 0.4} r={r * x.pupil * 0.32} fill="#fff" />
                </>
              )}
              <g transform={`rotate(${tilt} ${cx} ${up})`}>
                {x.lid > 0.02 && <path d={`M${cx - r * 2} ${up - ry * 3} H${cx + r * 2} V${up} H${cx - r * 2}Z`} {...line} strokeWidth={sw * 0.8} style={{ fill: skin }} />}
              </g>
              {x.low > 0.02 && <path d={`M${cx - r * 2} ${dn + ry * 3} H${cx + r * 2} V${dn + 6} Q${cx} ${dn - 8} ${cx - r * 2} ${dn + 6}Z`} {...line} strokeWidth={sw * 0.8} style={{ fill: skin }} />}
            </g>
            <ellipse cx={cx} cy={0} rx={r} ry={ry} {...line} />
          </>
        )}
        {lashes && <path d={`M${cx + s * r * 0.72} ${-ry * 0.72} l${s * 14} -12 M${cx + s * r * 0.95} ${-ry * 0.35} l${s * 17} -6`} {...line} strokeWidth={sw * 0.8} />}
        {x.extra === "bags" && <path d={`M${cx - r * 0.6} ${ry + 9} Q ${cx} ${ry + 20} ${cx + r * 0.6} ${ry + 9}`} {...line} strokeWidth={sw * 0.6} />}
        {x.extra === "blush" && <ellipse cx={cx + s * r * 0.75} cy={ry + 16} rx={22} ry={12} fill={blush} opacity={0.75} />}
        {x.extra === "stars" && <path transform={`translate(${cx - r * 0.35} ${-r * 0.4}) scale(${0.8 + Math.sin(f / 5) * 0.2})`} d="M0 -13 L4 -4 L13 0 L4 4 L0 13 L-4 4 L-13 0 L-4 -4Z" fill="#fff" />}
      </g>
    );
  });
  const brows = [-1, 1].map((s) => {
    const cx = s * gap, y = -ry - 17 - x.brow[0], k = x.brow[1] * 0.85;
    return <path key={s} d={`M${cx - s * r * 0.8} ${y - k} Q ${cx} ${y - 11 - Math.abs(k) * 0.15} ${cx + s * r * 0.85} ${y + k - (x.skew && s > 0 ? x.skew : 0)}`} {...line} stroke={brow ?? ink} strokeWidth={sw * 1.9} />;
  });
  // Mund: beim Sprechen geht er auf und zu, die Stimmung (Biegung, Zähne) bleibt
  const [w, open, bend] = x.mouth.map((v) => v * mouthScale);
  const beat = [1, 0.25, 0.7, 0.1, 0.85, 0.45][Math.floor(f / 3 + seed) % 6];
  const h = talking ? Math.max(open, 30) * beat : open;
  const sk = x.skew ?? 0;
  const my = mouthY - (h > 4 ? h * 0.35 : 0);
  const mouth = h < 5 ? (
    <path d={`M${-w} ${my + (bend < 0 ? -bend * 0.45 : -bend * 0.2)} Q 0 ${my + bend * 0.95} ${w} ${my - sk + (bend < 0 ? -bend * 0.45 : -bend * 0.2)}`} {...line} strokeWidth={sw * 1.2} />
  ) : (() => {
    const top = `M${-w} ${my - bend * 0.2} Q 0 ${my + bend * 0.55 - (bend < 0 ? h * 0.3 : 0)} ${w} ${my - bend * 0.2 - sk}`;
    const d = `${top} C ${w * 0.96} ${my + h * (bend < 0 ? 0.95 : 1.25)} ${-w * 0.96} ${my + h * (bend < 0 ? 0.95 : 1.25)} ${-w} ${my - bend * 0.2}Z`;
    return (
      <g>
        <clipPath id={`${id}m`}><path d={d} /></clipPath>
        <path d={d} fill="#5a1220" />
        <g clipPath={`url(#${id}m)`}>
          <ellipse cx={0} cy={my + h * 1.05} rx={w * 0.62} ry={h * 0.42} fill="#ff6f7d" />
          {x.teeth && <path d={`${top} L${w} ${my + 12 - sk} Q 0 ${my + bend * 0.55 - (bend < 0 ? h * 0.3 : 0) + 17} ${-w} ${my + 12}Z`} fill="#fff" />}
        </g>
        <path d={d} {...line} />
      </g>
    );
  })();
  return (
    <g>
      {eyes}
      {mouth}
      {x.extra === "vein" && <path transform={`translate(${gap + r + 6} ${-ry - 34}) scale(${1.6 + Math.sin(f / 2) * 0.16})`} d="M-14 -4 Q-4 -4 -4 -14 M4 -14 Q4 -4 14 -4 M14 4 Q4 4 4 14 M-4 14 Q-4 4 -14 4" {...line} stroke="#e5203a" />}
      {glasses && glasses !== "None" && <Glasses kind={glasses} gap={gap} r={r} ink={ink} sw={sw} />}
      {brows}
    </g>
  );
};

const Glasses: React.FC<{ kind: string; gap: number; r: number; ink: string; sw: number }> = ({ kind, gap, r, ink, sw }) => {
  const line = { stroke: ink, strokeWidth: sw * 1.35, fill: "none", strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  if (kind === "Eyepatch") return <g><path d={`M${-gap - r * 1.9} ${-r * 1.5} L${gap + r * 1.9} ${r * 0.2}`} {...line} /><path d={`M${-gap - r * 1.15} ${-r * 0.8} H${-gap + r * 1.15} Q${-gap + r} ${r * 1.3} ${-gap} ${r * 1.3} Q${-gap - r} ${r * 1.3} ${-gap - r * 1.15} ${-r * 0.8}Z`} fill={ink} /></g>;
  const dark = kind.startsWith("Sun");
  const R = r * 1.18;
  const lens = (s: number) => {
    const x = s * gap * 1.04;
    if (kind === "GlassRoundThick") return `M${x - R} 0 A${R} ${R} 0 1 0 ${x + R} 0 A${R} ${R} 0 1 0 ${x - R} 0Z`;
    if (kind === "GlassButterfly") return `M${x - s * R} ${-R * 0.6} L${x + s * R * 1.3} ${-R * 1.15} Q${x + s * R * 1.1} ${R} ${x} ${R} Q${x - s * R} ${R * 0.9} ${x - s * R} ${-R * 0.6}Z`;
    return `M${x - R} ${-R * 0.75} H${x + R} Q${x + R * 1.05} ${R} ${x} ${R} Q${x - R * 1.05} ${R} ${x - R} ${-R * 0.75}Z`;
  };
  return (
    <g>
      {[-1, 1].map((s) => <path key={s} d={lens(s)} {...line} style={{ fill: dark ? ink : "rgba(190,235,255,.18)" }} />)}
      <path d={`M${-Math.max(4, gap * 1.04 - R)} ${-4} Q0 ${-14} ${Math.max(4, gap * 1.04 - R)} ${-4}`} {...line} />
      {dark && [-1, 1].map((s) => <path key={s} d={`M${s * gap - R * 0.5} ${-R * 0.3} l${R * 0.35} ${R * 0.6}`} {...line} stroke="#fff" strokeWidth={sw * 0.7} opacity={0.7} />)}
    </g>
  );
};

/* ---- Gelenke ---- */
export type Prop = "cup" | "phone" | "paper" | "gamepad" | "knife";
// Hände relativ zur Schulter, Armlänge = 1: x nach außen, y nach unten. l/r = links/rechts im Bild
export type Pose = { l: [number, number]; r: [number, number]; point?: boolean; prop?: Prop; outfit?: "suit" | "doctor" | "dress" | "hoodie" };
const HANG: [number, number] = [0.2, 0.92], HIP: [number, number] = [0.12, 0.6];
const POSES: Record<string, Pose> = {
  ShirtPantsWB: { l: HANG, r: HANG }, Shirt: { l: HANG, r: HANG },
  WalkingWB: { l: HANG, r: HANG },
  PointingFingerWB: { l: HIP, r: [0.95, -0.12], point: true }, PointingUp: { l: HIP, r: [0.3, -0.85], point: true },
  CrossedArmsWB: { l: [-0.62, 0.36], r: [-0.62, 0.48] }, ArmsCrossed: { l: [-0.62, 0.36], r: [-0.62, 0.48] },
  RestingWB: { l: HIP, r: HANG }, EasingWB: { l: HIP, r: HIP }, Sweater: { l: [-0.3, 0.6], r: [-0.3, 0.6], outfit: "hoodie" },
  BlazerPantsWB: { l: HANG, r: HIP, outfit: "suit" }, BlazerBlackTee: { l: HIP, r: HANG, outfit: "suit" },
  RoboDanceWB: { l: [0.62, -0.62], r: [0.62, 0.62] },
  Doc: { l: [0.1, 0.62], r: [-0.25, 0.5], outfit: "doctor", prop: "paper" },
  Hoodie: { l: [-0.25, 0.68], r: [-0.25, 0.68], outfit: "hoodie" }, Coffee: { l: HIP, r: [0.12, 0.12], prop: "cup" },
  Device: { l: HANG, r: [0.02, 0.18], prop: "phone" }, Explaining: { l: [0.62, 0.12], r: [0.62, -0.02] },
  Paper: { l: [-0.12, 0.42], r: [-0.12, 0.42], prop: "paper" }, Gaming: { l: [-0.34, 0.5], r: [-0.34, 0.5], prop: "gamepad" },
  Whatever: { l: [0.7, 0.02], r: [0.7, 0.02] }, Dress: { l: [0.35, 0.72], r: [0.35, 0.72], outfit: "dress" },
  Killer: { l: HANG, r: [0.55, -0.5], prop: "knife" },
};
const wave = (t: number, hz: number, ph = 0) => Math.sin(t * Math.PI * 2 * hz + ph);

// Haltung im Moment t (Sekunden): Grundhaltung aus dem Plan plus Bewegung. Arme bewegen sich wirklich, nicht nur die ganze Figur.
export const poseOf = (body: string, anim: string, t: number, talking = false): Pose => {
  const p = POSES[body] ?? POSES.Shirt;
  const add = (a: [number, number], x: number, y: number): [number, number] => [a[0] + x, a[1] + y];
  let l = p.l, r = p.r;
  if (anim === "walk") { l = [0.1 + wave(t, 1.3) * 0.36, 0.8]; if (!p.prop) r = [0.1 + wave(t, 1.3) * -0.36, 0.8]; }
  else if (anim === "sneak") { l = add([-0.1, 0.25], 0, wave(t, 1.1) * 0.1); r = add([-0.1, 0.25], 0, -wave(t, 1.1) * 0.1); }
  else if (anim === "laugh") { l = add([-0.45, 0.55], 0, wave(t, 6) * 0.05); if (!p.prop) r = add([0.35, 0.3], wave(t, 3) * 0.12, wave(t, 6) * 0.12); }
  else if (anim === "shake") { l = add([0.35, -0.6], wave(t, 9) * 0.05, wave(t, 11) * 0.05); if (!p.prop) r = add([0.35, -0.6], wave(t, 10) * 0.05, wave(t, 9, 1) * 0.05); }
  else if (anim === "sob") { l = add([-0.3, -0.3], 0, wave(t, 4) * 0.05); r = add([-0.3, -0.3], 0, wave(t, 4, 1) * 0.05); }
  else if (anim === "jump") { l = add([0.42, -0.82], wave(t, 3.2) * 0.1, 0); r = add([0.42, -0.82], wave(t, 3.2, 1) * 0.1, 0); }
  else {
    const g = talking ? 0.09 : 0.025, hz = talking ? 1.7 : 0.6;
    l = add(l, wave(t, hz) * g, wave(t, hz * 1.3, 1) * g);
    r = add(r, wave(t, hz, 2) * g, wave(t, hz * 1.2, 3) * g);
  }
  return { ...p, l, r, prop: anim === "sob" || anim === "jump" ? undefined : p.prop };
};
// Füße: Versatz [x, y] je Bein, in Beinlängen
export const legsOf = (anim: string, t: number): { l: [number, number]; r: [number, number] } => {
  if (anim === "walk" || anim === "sneak") {
    const s = wave(t, anim === "walk" ? 1.3 : 1.1), amp = 0.42;
    return { l: [s * amp, -Math.max(0, Math.cos(t * Math.PI * 2.6)) * 0.2], r: [-s * amp, -Math.max(0, -Math.cos(t * Math.PI * 2.6)) * 0.2] };
  }
  if (anim === "jump") return { l: [-0.18, -0.12], r: [0.18, -0.12] };
  return { l: [0, 0], r: [0, 0] };
};
// Ellenbogen aus Schulter und Hand (zwei gleich lange Hälften). bend: Seite, auf der der Ellenbogen liegt (+1/-1)
export const elbow = (a: [number, number], b: [number, number], len: number, bend: number): [number, number] => {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.max(1, Math.hypot(dx, dy)), h = Math.sqrt(Math.max(0, (len / 2) ** 2 - (d / 2) ** 2));
  return [a[0] + dx / 2 - (dy / d) * h * bend, a[1] + dy / 2 + (dx / d) * h * bend];
};
