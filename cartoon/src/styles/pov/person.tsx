// Menschen für den POV-Comic: große Büsten, die in die Kamera schauen. Nullpunkt = Kopfmitte, Kopf etwa 320 breit.
import React from "react";
import { random } from "remotion";
import type { AutoProps } from "../../Auto";
import type { Brush } from "../../furniture";
import { helmet, isViking, tunic } from "../../outfit";
import { shade } from "../../puppet";
import { elbow, Face, Pose, Prop } from "../../rig";
import { crest, Dome, isAlien, SPECIES_SKIN, SUIT, suitCollar, suitPanel } from "../../space";

export const O = "#2a1a22";
export const L = { stroke: O, strokeWidth: 11, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };

export type Look = { hair: string; color: string; accessory?: string; facialHair?: string; species?: string; dome?: boolean; outfit?: string };
export type Person = Look & { skin: string; shade: string; tone: string; badge: string; female: boolean; old: boolean; seed: number };
const poly = (p: number[][]) => p.map((q) => q.join(",")).join(" ");
/** Pinsel im Strich dieses Stils, für Weltraum-Kulissen und Alien-Köpfe */
export const pen: Brush = {
  rect: (x, y, w, h, c, r = 0) => <rect x={x} y={y} width={w} height={h} rx={r} fill={c} {...L} />, poly: (p, c) => <polygon points={poly(p)} fill={c} {...L} />,
  ell: (x, y, rx, ry, c) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill={c} {...L} strokeWidth={rx < 16 ? 6 : 11} />,
  line: (p, c, w = 11) => <g fill="none">{w > 12 && <polyline points={poly(p)} {...L} strokeWidth={w + 18} />}<polyline points={poly(p)} {...L} stroke={c} strokeWidth={w} /></g>,
  text: (x, y, size, s, c) => <text x={x} y={y} fontSize={size} style={{ fontFamily: "var(--comic)" }} textAnchor="middle" fill={c}>{s}</text>,
};
const SKIN = [["#f3bd94", "#dd9a6c"], ["#d99a6c", "#bd7c50"], ["#ffd3b0", "#eaae86"], ["#a86b45", "#8a5233"], ["#7d4c33", "#633823"]];
const TONES = ["#4a2f27", "#2f2530", "#d99a3d", "#8a4b2a", "#c2562f"];
const FEMALE = /^(Long|Bun|Bangs|Medium(?!Short)|Twists|CornRows|Hijab|GrayBun|GrayMedium)/;

// Haut und Haarfarbe hängen an der Besetzung und bleiben darum über alle Szenen und Teile gleich
export const personOf = (cast: AutoProps["cast"], id: string, dome = false): Person => {
  const ids = Object.keys(cast), look = cast[id] ?? { hair: "Short", color: "#ffd54f" }, i = Math.max(0, ids.indexOf(id));
  const base = Math.floor(random(ids.map((k) => cast[k].hair + cast[k].color).join()) * 5);
  const n = (base + i * 2) % 5, old = look.hair.startsWith("Gray") || look.hair === "BaldSides";
  const own = SPECIES_SKIN[(look as Look).species ?? ""], astro = (look as Look).species === "astronaut";
  const dark = /Afro|CornRows|Twists/.test(look.hair), k = dark ? 3 + (n % 2) : n;
  return { ...look, dome, color: astro ? SUIT : look.color === "#fff" ? "#f7f3ea" : look.color, badge: look.color, skin: own ?? SKIN[k][0], shade: own ? shade(own, -0.2) : SKIN[k][1], tone: own ? shade(own, -0.5) : old ? "#b9b4c4" : k > 2 ? TONES[1] : TONES[(n + 1) % 5], female: !own && FEMALE.test(look.hair) && (look.facialHair ?? "None") === "None", old: old && !own, seed: i };
};

const Cloud: React.FC<{ dots: number[][]; c: string }> = ({ dots, c }) => (
  <g>{dots.map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} fill={O} stroke={O} strokeWidth={11} />)}{dots.map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r - 5} fill={c} />)}</g>
);
const arc = (n: number, rx: number, ry: number, cy: number, r: number, from = Math.PI, to = 2 * Math.PI) =>
  Array.from({ length: n }, (_, i) => { const a = from + ((to - from) * i) / (n - 1); return [Math.cos(a) * rx, cy + Math.sin(a) * ry, r * (i % 2 ? 1 : 0.86)]; });

const CAP = "M-166 -30 C-196 -250 196 -250 166 -30 L148 -34 C150 -96 110 -124 0 -122 C-110 -124 -150 -96 -148 -34Z";
const HairBack: React.FC<{ p: Person }> = ({ p }) => {
  const h = p.hair, c = p.tone;
  if (h === "Afro" || h === "LongAfro") return <Cloud c={c} dots={[[0, -110, 190], ...arc(11, 200, 180, -80, 66, Math.PI * (h === "LongAfro" ? 0.78 : 0.95), Math.PI * (h === "LongAfro" ? 2.22 : 2.05))]} />;
  if (h === "LongCurly" || h === "Twists") return <Cloud c={c} dots={[[0, -60, 190], ...[-1, 1].flatMap((s) => [-60, 20, 100, 180, 250].map((y, i) => [s * (176 + (i % 2) * 18), y, 58]))]} />;
  if (/^(Long|MediumLong)/.test(h)) return <path d="M-176 -60 C-200 -260 200 -260 176 -60 C186 60 214 190 226 350 Q120 390 0 380 Q-120 390 -226 350 C-214 190 -186 60 -176 -60Z" fill={c} {...L} />;
  if (/^(Medium(?!Short)|Bangs|GrayMedium)/.test(h)) return <path d="M-176 -60 C-200 -260 200 -260 176 -60 C190 50 210 110 206 176 Q120 226 0 216 Q-120 226 -206 176 C-210 110 -190 50 -176 -60Z" fill={c} {...L} />;
  if (h === "Bun" || h === "GrayBun") return <g><circle cx={0} cy={-232} r={70} fill={c} {...L} /><path d="M-34 -252 Q0 -282 38 -246" fill="none" {...L} strokeWidth={7} /></g>;
  if (h === "BunCurly") return <Cloud c={c} dots={[[0, -250, 60], [-52, -224, 44], [52, -224, 44]]} />;
  if (h === "Buns") return <g>{[-1, 1].map((s) => <circle key={s} cx={s * 130} cy={-200} r={62} fill={c} {...L} />)}</g>;
  if (h === "Hijab") return <path d="M-190 -40 C-210 -270 210 -270 190 -40 C200 120 250 230 270 330 H-270 C-250 230 -200 120 -190 -40Z" fill={p.color} {...L} />;
  return null;
};
const HairFront: React.FC<{ p: Person }> = ({ p }) => {
  const h = p.hair, c = p.tone, l = { fill: c, ...L };
  const hat = p.color;
  switch (h) {
    case "Bald": return <path d="M60 -160 q44 14 58 56" fill="none" {...L} stroke="#fff" strokeWidth={13} opacity={0.7} />;
    case "BaldSides": return <g>{[-1, 1].map((s) => <path key={s} transform={`scale(${s} 1)`} d="M150 -20 C186 -60 184 -130 148 -144 C152 -104 146 -66 138 -28Z" {...l} />)}<path d="M-50 -186 q40 -34 88 -6 M-20 -192 q44 -20 76 12" fill="none" {...L} stroke={c} strokeWidth={9} /></g>;
    case "Mohawk": return <path d="M-58 -160 L-76 -262 L-28 -222 L-10 -306 L26 -226 L72 -272 L60 -160 Q0 -140 -58 -160Z" {...l} />;
    case "FlatTop": return <path d="M-164 -40 L-176 -262 Q0 -290 176 -262 L164 -40 L144 -110 Q0 -136 -144 -110Z" {...l} />;
    case "Pomp": return <path d="M-162 -40 C-200 -200 -120 -300 40 -290 C170 -286 200 -200 160 -40 L144 -110 C90 -96 -40 -100 -110 -150 C-130 -110 -146 -90 -162 -40Z" {...l} />;
    case "Afro": case "LongAfro": return <Cloud c={c} dots={arc(9, 140, 90, -100, 44)} />;
    case "ShortCurly": case "BunCurly": case "LongCurly": return <Cloud c={c} dots={arc(9, 146, 100, -76, 50)} />;
    case "CornRows": case "Twists": return <g><path d={CAP} {...l} />{[-90, -45, 0, 45, 90].map((x) => <path key={x} d={`M${x} -122 Q${x * 0.9} -170 ${x * 0.6} -192`} fill="none" {...L} stroke="#7a6a70" strokeWidth={7} />)}</g>;
    case "Bangs": case "LongBangs": case "MediumBangs": return <path d="M-168 -10 C-200 -258 200 -258 168 -10 L146 -80 Q100 -66 60 -84 Q10 -64 -40 -84 Q-90 -64 -146 -80Z" {...l} />;
    case "Long": case "Medium": case "MediumLong": case "MediumStraight": case "GrayMedium":
      return <path d="M-172 20 C-204 -258 204 -258 172 20 C160 -70 120 -120 24 -176 C-20 -120 -130 -90 -172 20Z" {...l} />;
    case "Beanie": return <g><circle cy={-262} r={42} fill="#fff" {...L} /><path d="M-172 -92 C-176 -290 176 -290 172 -92Z" fill={hat} {...L} /><rect x={-188} y={-138} width={376} height={64} rx={28} fill="#fff" {...L} /></g>;
    case "HatHip": return <g transform="rotate(-4)"><path d="M-128 -130 C-140 -290 -50 -270 0 -256 C50 -270 140 -290 128 -130Z" fill="#9a6a45" {...L} /><path d="M-130 -150 H130" {...L} stroke={hat} strokeWidth={30} /><rect x={-226} y={-144} width={452} height={34} rx={17} fill="#9a6a45" {...L} /></g>;
    case "Hijab": return <path fillRule="evenodd" d="M-176 40 C-210 -250 210 -250 176 40 C170 150 90 214 0 214 C-90 214 -170 150 -176 40Z M-132 20 C-120 130 -60 178 0 178 C60 178 120 130 132 20 C134 -110 90 -150 0 -150 C-90 -150 -134 -110 -132 20Z" fill={hat} {...L} />;
    case "Turban": return <g><path d="M-178 -76 C-230 -290 230 -290 178 -76 Q0 -170 -178 -76Z" fill={hat} {...L} /><path d="M-160 -110 Q-20 -250 130 -236 M160 -110 Q20 -250 -90 -240" fill="none" {...L} strokeWidth={7} /></g>;
    case "ShortMessy": case "ShortScratch": case "ShortVolumed":
      return <path d="M-166 -26 C-190 -120 -184 -180 -150 -214 L-128 -190 L-96 -258 L-62 -214 L-12 -276 L18 -218 L78 -262 L88 -208 L148 -226 L144 -186 C186 -150 186 -90 166 -26 L146 -84 L104 -116 L70 -84 L26 -120 L-20 -86 L-66 -120 L-106 -84 L-146 -96Z" {...l} />;
    case "ShortWavy": case "MediumShort":
      return <path d="M-166 -26 C-200 -190 -120 -262 0 -250 C130 -262 196 -180 166 -26 L146 -90 Q110 -140 60 -110 Q0 -84 -50 -116 Q-110 -140 -146 -80Z" {...l} />;
    case "Bun": case "GrayBun": case "Buns": return <g><path d={CAP} {...l} /><path d="M-60 -128 Q-30 -170 -4 -186 M60 -128 Q40 -160 20 -180" fill="none" {...L} strokeWidth={6} /></g>;
    default: return <path d="M-166 -26 C-196 -250 196 -250 166 -26 L144 -96 C70 -90 -20 -110 -60 -150 C-90 -110 -130 -100 -144 -86Z" {...l} />;
  }
};
const Beard: React.FC<{ p: Person }> = ({ p }) => {
  const k = p.facialHair, c = p.tone;
  if (!k || k === "None") return null;
  if (k === "Full") return <path d="M-160 20 C-166 150 -90 222 0 222 C90 222 166 150 160 20 C140 60 120 74 84 76 Q0 52 -84 76 C-120 74 -140 60 -160 20Z" fill={c} {...L} />;
  if (k === "MoustacheThin" || k === "Handlebars") { const w = k === "Handlebars" ? 104 : 74; return <path d={`M0 66 C-24 48 -60 52 -${w} 78 C-60 94 -20 90 0 80 C20 90 60 94 ${w} 78 C60 52 24 48 0 66Z`} fill={c} {...L} strokeWidth={8} />; }
  const w = k === "Goatee" ? 58 : 34;
  return <path d={`M${-w} 152 Q0 138 ${w} 152 Q${w} 214 0 222 Q${-w} 214 ${-w} 152Z`} fill={c} {...L} strokeWidth={9} />;
};

const Limb: React.FC<{ a: number[]; m: number[]; b: number[]; w: number; c: string }> = ({ a, m, b, w, c }) => {
  const d = `M${a[0]} ${a[1]} Q${m[0]} ${m[1]} ${b[0]} ${b[1]}`;
  return <g fill="none"><path d={d} {...L} strokeWidth={w + 22} /><path d={d} {...L} stroke={c} strokeWidth={w} /></g>;
};
export const Held: React.FC<{ kind: Prop }> = ({ kind }) => (
  <g>
    {kind === "cup" && <><path d="M52 -40 q66 4 44 56 q-12 26 -52 20" fill="none" {...L} /><path d="M-64 -76 H64 L52 72 H-52Z" fill="#fff" {...L} /><path d="M-58 -16 H58" {...L} stroke="#ff7043" strokeWidth={18} /></>}
    {kind === "phone" && <g transform="rotate(-8)"><rect x={-62} y={-130} width={124} height={220} rx={24} fill="#2b2f3a" {...L} /><circle cx={-28} cy={-94} r={13} fill="#7f8aa3" /></g>}
    {kind === "paper" && <g transform="rotate(3)"><rect x={-120} y={-160} width={240} height={270} rx={10} fill="#fff" {...L} /><path d="M-82 -106 H82 M-82 -60 H82 M-82 -14 H40 M-82 32 H66" {...L} stroke="#90a4ae" strokeWidth={12} /></g>}
    {kind === "gamepad" && <g transform="scale(1.5)"><path d="M-70 -34 H70 Q104 -30 98 26 Q92 56 62 34 L44 18 H-44 L-62 34 Q-92 56 -98 26 Q-104 -30 -70 -34Z" fill="#5c6bc0" {...L} /><path d="M-62 -14 v28 M-76 0 h28" {...L} stroke="#fff" strokeWidth={8} /><circle cx={56} cy={-8} r={9} fill="#ff5252" /><circle cx={74} cy={8} r={9} fill="#ffd740" /></g>}
    {kind === "knife" && <g transform="rotate(14) scale(1.4)"><path d="M-14 -36 L-14 -190 Q34 -150 24 -36Z" fill="#dfe6ee" {...L} /><rect x={-18} y={-40} width={44} height={86} rx={12} fill="#5d4037" {...L} /></g>}
  </g>
);

const BODY = "M-330 900 C-344 420 -320 280 -110 226 L110 226 C320 280 344 420 330 900Z";
const Clothes: React.FC<{ p: Person; outfit?: string }> = ({ p, outfit }) => {
  if (outfit === "suit" || outfit === "doctor") {
    const c = outfit === "suit" ? "#3c4a73" : "#fbfdff";
    return <g><path d={BODY} fill={c} {...L} /><path d="M-96 226 L0 520 L96 226Z" fill={outfit === "suit" ? "#fff" : "#8fd3d0"} {...L} />
      {outfit === "suit" && <path d="M-26 266 H26 L18 300 L34 430 L0 500 L-34 430 L-18 300Z" fill={p.color === "#f7f3ea" ? "#c93a3a" : p.color} {...L} strokeWidth={9} />}
      <path d="M-100 224 L-158 312 L-76 366 L-112 410 L0 580 M100 224 L158 312 L76 366 L112 410 L0 580" fill="none" {...L} /></g>;
  }
  if (outfit === "hoodie") return <g><path d={BODY} fill={p.color} {...L} /><path d="M-150 226 Q0 380 150 226 L120 196 Q0 300 -120 196Z" fill={p.color} {...L} /><path d="M-44 306 v110 M44 306 v92" {...L} stroke="#fff" strokeWidth={14} /></g>;
  const v = p.hair.length % 3;
  return <g><path d={BODY} fill={p.color} {...L} />
    {v === 0 && <path d="M-322 420 Q0 470 322 420 M-330 530 Q0 580 330 530" fill="none" stroke="#fff" strokeWidth={34} opacity={0.85} />}
    {v === 1 && <><path d="M-96 226 L0 330 L96 226 L128 262 L52 376 L0 330 L-52 376 L-128 262Z" fill="#fff" {...L} strokeWidth={9} /><path d="M0 340 V900" {...L} strokeWidth={7} /></>}
    <path d="M-100 226 Q0 326 100 226" fill={p.skin} {...L} /></g>;
};

export const Bust: React.FC<{ p: Person; face: string; talking?: boolean; f: number; pose?: Pose }> = ({ p, face, talking, f, pose }) => {
  const ARM = 330, glasses = p.accessory && p.accessory !== "None" ? p.accessory : p.hair === "GrayBun" ? "GlassRoundThick" : undefined;
  const sleeve = p.outfit === "suit" ? "#3c4a73" : p.outfit === "doctor" ? "#fbfdff" : p.color;
  const alien = isAlien(p.species), robot = p.species === "robot", covered = alien || p.hair === "Hijab";
  return (
    <g>
      {alien ? <g transform="translate(0 -14) scale(1.62)">{crest(pen, p.species, f / 30, true)}</g> : <HairBack p={p} />}
      <path d="M-84 110 V230 C-60 290 60 290 84 230 V110Z" fill={p.shade} {...L} />
      <Clothes p={p} outfit={p.outfit} />
      {p.species === "astronaut" && <g><g transform="translate(0 226)">{suitCollar(pen, 300, p.badge)}</g><g transform="translate(0 420) scale(1.7)">{suitPanel(pen, p.badge, f / 30)}</g></g>}
      {isViking(p.species) && tunic(pen, 300, 250, 640)}
      {!covered && [-1, 1].map((s) => <g key={s}><ellipse cx={s * 164} cy={8} rx={30} ry={42} fill={p.skin} {...L} /><path d={`M${s * 168} -8 q${s * 12} 14 ${-s * 2} 28`} fill="none" {...L} strokeWidth={6} /></g>)}
      <path d={robot ? "M-120 -186 H120 Q166 -186 166 -140 V140 Q166 184 120 184 H-120 Q-166 184 -166 140 V-140 Q-166 -186 -120 -186Z" : "M-158 -60 C-164 -220 164 -220 158 -60 C168 60 150 130 86 172 C44 198 -44 198 -86 172 C-150 130 -168 60 -158 -60Z"} fill={p.skin} {...L} />
      <path d="M112 -146 C164 -60 146 90 36 180 C112 178 158 110 152 0 C154 -60 150 -116 112 -146Z" fill={p.shade} opacity={0.5} />
      {alien && <g transform="translate(0 -14) scale(1.62)">{crest(pen, p.species, f / 30, false)}</g>}
      {!alien && p.facialHair === "Full" && <Beard p={p} />}
      <g transform="translate(0 -14) scale(1.24)">
        <Face face={face} talking={talking} f={f} seed={p.seed} ink={O} skin={p.skin} gap={52} r={42} sw={8} mouthY={98} mouthScale={1.05} brow={p.old ? "#8f8a9c" : p.tone} lashes={p.female} glasses={glasses} />
        {!alien && <path d="M-13 34 C-26 58 26 58 15 34" fill="none" {...L} strokeWidth={8} />}
      </g>
      {!alien && p.facialHair !== "Full" && <Beard p={p} />}
      {!alien && <HairFront p={p} />}
      {isViking(p.species) && <g transform="translate(0 -14) scale(1.62)">{helmet(pen)}</g>}
      {p.dome && <g transform="translate(0 -20)"><Dome ink={O} r={282} w={12} /></g>}
      {pose && ([["l", -1], ["r", 1]] as const).map(([s, d]) => {
        const sh: [number, number] = [d * 262, 360], show = pose[s][0] < -0.05 || (pose.prop && d === 1);
        // Hände vor dem Körper und Gegenstände bleiben über der Tischkante sichtbar
        const hand: [number, number] = [sh[0] + d * pose[s][0] * ARM - (pose.prop && d === 1 && pose[s][0] > 0 ? 90 : 0), Math.min(sh[1] + pose[s][1] * ARM, show ? 330 + pose[s][1] * 40 : 9999)];
        if (pose[s][0] < -0.5) hand[0] = -d * 120; // verschränkte Arme
        hand[0] = Math.max(-285, Math.min(285, hand[0]));
        const mid = elbow(sh, hand, ARM * 1.18, -d * (pose[s][1] < -0.2 ? -1 : 1));
        const ang = (Math.atan2(hand[1] - mid[1], hand[0] - mid[0]) * 180) / Math.PI;
        return <g key={s}><Limb a={sh} m={mid} b={hand} w={78} c={sleeve} />
          {pose.prop && d === 1 && <g transform={`translate(${pose.l[0] === pose.r[0] ? 0 : hand[0]} ${hand[1] - 40})`}><Held kind={pose.prop} /></g>}
          <g transform={`translate(${hand[0]} ${hand[1]}) rotate(${ang})`}>
            {pose.point && d === 1 ? <><path d="M0 0 H104" {...L} strokeWidth={56} /><path d="M0 0 H104" {...L} stroke={p.skin} strokeWidth={34} /></> : !pose.prop && [-30, -10, 11, 31].map((y) => <g key={y}><path d={`M20 ${y} H70`} {...L} strokeWidth={38} /><path d={`M20 ${y} H70`} {...L} stroke={p.skin} strokeWidth={20} /></g>)}
            <circle r={50} fill={p.skin} {...L} />{!pose.point && !pose.prop && <path d="M20 -34 H40 V34 H20Z" fill={p.skin} />}
          </g></g>;
      })}
    </g>
  );
};
