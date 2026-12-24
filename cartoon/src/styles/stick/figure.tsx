// Das Strichmännchen: Gelenkpuppe (puppet.ts) mit rundem Kopf, Pulli in Figurenfarbe und Gummi-Armen.
import React from "react";
import { Build, EXPR, hairColor, hairKind, HELD, Look, Pt, Rig, shade, solve } from "../../puppet";
import { Face, FaceSkin } from "../../puppetface";
import { crest, Dome, isAlien, SPECIES_SKIN, SUIT, suitCollar, suitPanel } from "../../space";
import { helmet, isViking, tunic } from "../../outfit";
import type { Staged } from "../../stage";
import { INK, ink } from "./ink";

const SKIN = "#fdfbf6";
export const BUILD: Build = { torso: 226, arm: 118, fore: 116, thigh: 104, shin: 112, neck: 0, headR: 116, shoulder: 56, hip: 24 };
const S = { stroke: INK, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
const FACE: FaceSkin = { ink: INK, white: "#fff", lid: SKIN, dark: INK, tongue: "#ff6f7d", sw: 8, brow: INK, browW: 11, blush: "#ff9aa2", eyeR: 27, eyeX: 37, eyeY: -12, mouthY: 42, outline: true };

// Gummi-Arm: weicher Bogen durch den Ellbogen
const hose = (a: Pt, b: Pt, c: Pt) => {
  const mx = (a[0] + c[0]) / 2, my = (a[1] + c[1]) / 2;
  return `M${a[0]} ${a[1]} Q ${b[0] + (b[0] - mx) * 0.55} ${b[1] + (b[1] - my) * 0.55} ${c[0]} ${c[1]}`;
};
const short = (a: Pt, b: Pt, k: number): Pt => [b[0] - (b[0] - a[0]) * k, b[1] - (b[1] - a[1]) * k];

export const Hair: React.FC<{ look: Look; id: string; back?: boolean }> = ({ look, id, back }) => {
  const kind = hairKind(look.hair), c = hairColor(id, look), hat = shade(look.color, -0.28);
  const p = (d: string, fill = c) => <path d={d} fill={fill} {...S} strokeWidth={10} />;
  const top = "M-99 -18 C -118 -136 118 -136 99 -18 C 74 -58 24 -70 -18 -62 C -52 -56 -82 -44 -99 -18 Z";
  if (back) {
    if (kind === "long") return p("M-104 -20 C -134 -152 134 -152 104 -20 C 112 40 116 90 132 138 C 100 160 70 146 58 120 L -58 120 C -70 146 -100 160 -132 138 C -116 90 -112 40 -104 -20 Z");
    if (kind === "bob") return p("M-104 -20 C -132 -150 132 -150 104 -20 C 116 20 122 50 118 82 C 90 98 60 96 50 80 L -50 80 C -60 96 -90 98 -118 82 C -122 50 -116 20 -104 -20 Z");
    if (kind === "bun") return <circle cx="0" cy="-124" r="38" fill={c} {...S} strokeWidth={10} />;
    if (kind === "buns") return <g>{[-1, 1].map((s) => <circle key={s} cx={s * 78} cy="-96" r="40" fill={c} {...S} strokeWidth={10} />)}</g>;
    if (kind === "curly") return <g>{[...Array(11)].map((_, i) => { const a = Math.PI * (0.96 + (i / 10) * 1.08); return <circle key={i} cx={Math.cos(a) * 100} cy={Math.sin(a) * 100 - 4} r="40" fill={c} {...S} strokeWidth={10} />; })}</g>;
    if (kind === "mohawk") return p("M-34 -86 L -58 -146 L -22 -128 L -10 -176 L 14 -132 L 48 -160 L 38 -86 Z");
    if (kind === "hijab") return p("M-112 0 C -128 -156 128 -156 112 0 C 116 70 104 122 90 150 L -90 150 C -104 122 -116 70 -112 0 Z", look.color);
    return null;
  }
  switch (kind) {
    case "bald": return <path d="M-52 -72 Q -34 -88 -12 -91" fill="none" stroke="#d9d4c8" strokeWidth={9} strokeLinecap="round" />;
    case "rim": return <g>{p("M-98 -10 C -124 -30 -118 -62 -88 -58 C -92 -40 -92 -26 -98 -10 Z")}{p("M98 -10 C 124 -30 118 -62 88 -58 C 92 -40 92 -26 98 -10 Z")}</g>;
    case "spiky": return p("M-98 -20 L -122 -66 L -86 -68 L -92 -122 L -48 -98 L -26 -148 L 4 -106 L 46 -146 L 52 -96 L 98 -108 L 88 -62 L 118 -46 L 97 -18 C 76 -54 40 -58 14 -52 L -4 -68 L -24 -46 C -54 -52 -80 -44 -98 -20 Z");
    case "long": case "bob": return p("M-100 -4 C -122 -134 122 -134 100 -4 C 90 -40 62 -62 24 -78 C 0 -52 -60 -46 -100 -4 Z");
    case "curly": return <g>{[-74, -40, -4, 34, 70].map((x, i) => <circle key={i} cx={x} cy={-76 - (1 - Math.abs(x) / 90) * 16} r="29" fill={c} {...S} strokeWidth={9} />)}</g>;
    case "mohawk": return null;
    case "beanie": return <g>{p("M-101 -28 C -120 -154 120 -154 101 -28 C 60 -62 -60 -62 -101 -28 Z", hat)}{p("M-104 -20 C -60 -64 60 -64 104 -20 L 100 -48 C 60 -90 -60 -90 -100 -48 Z", shade(hat, 0.25))}<circle cx="0" cy="-128" r="22" fill="#fff" {...S} strokeWidth={9} /></g>;
    case "cap": return <g>{p("M-99 -34 C -116 -146 116 -146 99 -34 C 50 -58 -50 -58 -99 -34 Z", hat)}{p("M-10 -58 C 60 -72 130 -58 158 -30 C 110 -28 60 -30 10 -34 Z", shade(hat, -0.2))}</g>;
    case "hijab": return <g><path d="M-116 0 C -130 -150 130 -150 116 0 C 116 76 72 118 0 118 C -72 118 -116 76 -116 0 Z M -76 4 C -76 62 -44 88 0 88 C 44 88 76 62 76 4 C 76 -52 44 -74 0 -74 C -44 -74 -76 -52 -76 4 Z" fillRule="evenodd" fill={look.color} {...S} strokeWidth={9} /></g>;
    default: return p(top);
  }
};

export const Extras: React.FC<{ look: Look; id: string }> = ({ look, id }) => {
  const c = shade(hairColor(id, look), -0.1), a = look.accessory ?? "None", b = look.facialHair ?? "None";
  return (
    <g fill="none" {...S} strokeWidth={8}>
      {b === "Goatee" || b === "Chin" ? <path d="M-24 76 Q 0 66 24 76 Q 18 112 0 116 Q -18 112 -24 76 Z" fill={c} /> : null}
      {b === "Full" ? <path d="M-94 14 C -84 122 84 122 94 14 C 78 40 58 60 44 74 Q 0 90 -44 74 C -58 60 -78 40 -94 14 Z" fill={c} /> : null}
      {b === "MoustacheThin" ? <path d="M-36 24 Q 0 8 36 24" strokeWidth={11} stroke={c} /> : null}
      {b === "Handlebars" ? <path d="M0 14 C -22 8 -40 14 -56 -2 C -56 26 -22 32 0 22 C 22 32 56 26 56 -2 C 40 14 22 8 0 14 Z" fill={c} /> : null}
      {/^Glass/.test(a) ? <g>{[-1, 1].map((s) => <circle key={s} cx={s * 38} cy="-12" r="37" fill="#bfe9ff" fillOpacity={0.25} />)}<path d="M-3 -14 Q 0 -20 3 -14 M-75 -16 L -98 -24 M75 -16 L 98 -24" /></g> : null}
      {/^Sun/.test(a) ? <g><path d="M-78 -36 H -4 Q -4 20 -40 20 Q -78 20 -78 -36 Z M78 -36 H 4 Q 4 20 40 20 Q 78 20 78 -36 Z" fill={INK} /><path d="M-6 -34 H 6" /><path d="M-62 -22 L -46 -22 M20 -22 L 36 -22" stroke="#fff" strokeWidth={7} /></g> : null}
      {a === "Eyepatch" ? <g><path d="M-98 -44 L 98 -6" /><path d="M8 -34 L 72 -22 Q 70 26 40 24 Q 8 18 8 -34 Z" fill={INK} /></g> : null}
    </g>
  );
};

const Held: React.FC<{ kind: string; r: Rig; t: number }> = ({ kind, r, t }) => {
  const [x, y] = r.haR, o = { ...S, strokeWidth: 8 };
  const side = r.haR[0] >= r.chest[0] ? 1 : -1;
  if (kind === "paper" || kind === "pad") {
    const cx = (r.haL[0] + r.haR[0]) / 2, cy = (r.haL[1] + r.haR[1]) / 2;
    return kind === "paper"
      ? <g transform={`translate(${cx} ${cy - 24}) rotate(${Math.sin(t * 2) * 3})`}><path d="M-62 -78 H 62 V 70 H -62 Z" fill="#fff" {...o} /><path d="M-40 -46 H 36 M -40 -20 H 40 M -40 6 H 20 M -40 32 H 30" fill="none" {...o} strokeWidth={6} /></g>
      : <g transform={`translate(${cx} ${cy}) rotate(${Math.sin(t * 17) * 5})`}><path d="M-52 -34 H 52 C 84 -34 88 44 66 44 C 50 44 44 18 28 18 H -28 C -44 18 -50 44 -66 44 C -88 44 -84 -34 -52 -34 Z" fill="#4a5560" {...o} /><path d="M-52 -8 H -28 M-40 -20 V 4" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round" /><circle cx="36" cy="-14" r="7" fill="#e5392f" /><circle cx="52" cy="-2" r="7" fill="#58b868" /></g>;
  }
  return (
    <g transform={`translate(${x} ${y}) scale(${side} 1)`}>
      {kind === "mug" && <g transform="translate(0 -30)"><path d={`M-14 -50 q ${Math.sin(t * 4) * 12} -18 0 -36 M12 -50 q ${Math.cos(t * 4) * 12} -18 0 -36`} fill="none" stroke="#fff" strokeWidth={8} strokeLinecap="round" opacity={0.8} /><path d="M32 -22 q 30 0 26 22 q -4 20 -30 18" fill="none" {...o} strokeWidth={11} /><path d="M-36 -40 H 36 L 30 34 H -30 Z" fill="#fff" {...o} /><path d="M-34 -14 H 34 L 32 12 H -32 Z" fill="#e5574b" {...o} strokeWidth={5} /></g>}
      {kind === "phone" && <g transform="translate(-4 -44) rotate(8)"><rect x="-32" y="-58" width="64" height="116" rx="12" fill="#2c3440" {...o} /><rect x="-22" y="-44" width="44" height="86" rx="4" fill="#bfe9ff" /></g>}
      {kind === "knife" && <g transform="translate(0 -20) rotate(-6)"><path d="M-8 0 L -14 -118 Q 20 -96 18 0 Z" fill="#e8eef2" {...o} /><rect x="-13" y="-4" width="34" height="52" rx="8" fill="#8a5a3a" {...o} /></g>}
      {kind === "board" && <g transform="translate(-24 -20) rotate(-8)"><rect x="-52" y="-70" width="104" height="140" rx="8" fill="#c98d56" {...o} /><rect x="-40" y="-54" width="80" height="114" fill="#fff" {...o} strokeWidth={5} /><path d="M-26 -30 H 26 M-26 -6 H 26 M-26 18 H 10" fill="none" {...o} strokeWidth={6} /><rect x="-20" y="-82" width="40" height="22" rx="6" fill="#aab7c2" {...o} strokeWidth={6} /></g>}
    </g>
  );
};

/** plain = namenlose Statisten: weißer Kopf, nur Striche */
export const Stick: React.FC<{ st: Staged; t: number; y: number; s: number; uid: string }> = ({ st, t, y, s, uid }) => {
  const r = solve(st.pose, BUILD, st.flip), look = st.cast, body = st.a.body;
  const ex = EXPR[st.face] ?? EXPR.Calm, sp = look.species, alien = isAlien(sp), astro = sp === "astronaut", skin = SPECIES_SKIN[sp ?? ""] ?? SKIN, col = astro ? SUIT : look.color === "#fff" ? "#eef0f4" : look.color, dark = shade(col, -0.22);
  const T = BUILD.torso, dress = look.outfit === "dress", suit = look.outfit === "suit", coat = look.outfit === "doctor";
  const held = HELD[body];
  const inFront = (h: Pt) => h[1] < r.head[1] + BUILD.headR * 0.98 && Math.abs(h[0] - r.head[0]) < BUILD.headR * 1.25;
  const arm = (sh: Pt, el: Pt, ha: Pt, k: string) => (
    <g key={k}>
      <path d={hose(sh, el, ha)} fill="none" {...S} strokeWidth={46} />
      <path d={hose(sh, el, short(el, ha, 0.12))} fill="none" stroke={coat ? "#fff" : suit ? shade(col, -0.35) : col} strokeWidth={27} strokeLinecap="round" />
      <circle cx={ha[0]} cy={ha[1]} r={22} fill={skin} {...S} strokeWidth={9} />
    </g>
  );
  const arms = [arm(r.shL, r.elL, r.haL, "l"), arm(r.shR, r.elR, r.haR, "r")];
  const front = [inFront(r.haL), inFront(r.haR)];
  const leg = (h: Pt, k: Pt, f: Pt, n: string, d: number) => (
    <g key={n}><path d={hose(h, k, f)} fill="none" {...S} strokeWidth={27} />
      <path d={`M${f[0] - 10} ${f[1] - 6} q ${d * 8} -18 ${d * 28} -8 q ${d * 24} 6 ${d * 22} 18 H ${f[0] - d * 14} Z`} fill={INK} {...S} strokeWidth={8} /></g>
  );
  const dir = st.flip ? -1 : 1, walk = st.pose.kL !== 0 || st.walking;
  const vis = [r.head[0], r.head[1]];
  return (
    <g transform={`translate(${st.x} ${y}) scale(${s * (1 + st.squash)} ${s * (1 - st.squash)})`}>
      <ellipse cx="0" cy="10" rx={Math.max(60, 130 - r.air * 0.35)} ry={Math.max(10, 24 - r.air * 0.06)} fill="#000" opacity={0.28} />
      <g transform={`translate(${vis[0]} ${vis[1]}) rotate(${r.headRot}) scale(1.16)`}>{alien ? crest(ink, sp, t, true) : <Hair look={look} id={st.a.id} back />}</g>
      {leg(r.hiL, r.knL, r.foL, "l", walk ? dir : -1)}
      {leg(r.hiR, r.knR, r.foR, "r", walk ? dir : 1)}
      <g transform={`translate(${r.hip[0]} ${r.hip[1]}) rotate(${r.lean})`}>
        <path d={dress ? `M-50 ${-T + 4} Q 0 ${-T - 12} 50 ${-T + 4} C 62 -130 52 -100 60 -70 L 112 62 Q 0 88 -112 62 L -60 -70 C -52 -100 -62 -130 -50 ${-T + 4} Z`
          : `M-56 ${-T + 4} Q 0 ${-T - 14} 56 ${-T + 4} C 80 -150 84 -60 82 26 Q 0 42 -82 26 C -84 -60 -80 -150 -56 ${-T + 4} Z`} fill={coat ? "#fff" : suit ? shade(col, -0.35) : col} {...S} strokeWidth={12} />
        {!dress && !suit && !coat && <path d="M-83 -10 Q 0 8 83 -10 L 82 26 Q 0 42 -82 26 Z" fill={dark} {...S} strokeWidth={8} />}
        {suit && <g><path d={`M-34 ${-T + 2} L 0 -90 L 34 ${-T + 2} Z`} fill="#fff" {...S} strokeWidth={8} /><path d="M0 -206 L 15 -186 L 10 -112 L 0 -92 L -10 -112 L -15 -186 Z" fill="#e5392f" {...S} strokeWidth={6} /><circle cx="0" cy="-54" r="6" fill={INK} /><circle cx="0" cy="-20" r="6" fill={INK} /></g>}
        {coat && <g><path d={`M-26 ${-T + 2} L 0 -120 L 26 ${-T + 2} Z`} fill={col} {...S} strokeWidth={8} /><path d="M0 -118 V 30" fill="none" {...S} strokeWidth={7} /></g>}
        {astro && !dress && !suit && !coat && <g><g transform="translate(0 -110)">{suitPanel(ink, look.color, t)}</g><g transform="translate(0 -196)">{suitCollar(ink, 128, look.color)}</g></g>}
        {look.outfit === "hoodie" && <path d="M-46 -72 H 46 L 56 -24 H -56 Z" fill={dark} {...S} strokeWidth={8} />}
        {look.outfit === "sweater" && <path d="M-80 -112 L -54 -90 L -27 -112 L 0 -90 L 27 -112 L 54 -90 L 80 -112" fill="none" stroke="#fff" strokeWidth={13} strokeLinejoin="round" />}
        {isViking(sp) && tunic(ink, 82, -T + 12, -20)}
      </g>
      {!front[0] && arms[0]}{!front[1] && arms[1]}
      {held && !front[1] && <Held kind={held} r={r} t={t} />}
      <g transform={`translate(${vis[0]} ${vis[1]}) rotate(${r.headRot}) scale(1.16)`}>
        {sp === "robot" ? <rect x="-102" y="-98" width="204" height="196" rx="34" fill={skin} {...S} strokeWidth={11} /> : <ellipse cx="0" cy="0" rx="101" ry="98" fill={skin} {...S} strokeWidth={11} />}
        {alien && crest(ink, sp, t, false)}
        <Face ex={ex} look={[st.look[0], st.look[1]]} blink={st.blink} open={st.open} t={t} skin={alien ? { ...FACE, lid: shade(skin, -0.12) } : FACE} id={uid} pop={st.pop} />
        {!alien && <Hair look={look} id={st.a.id} />}
        {isViking(sp) && helmet(ink)}
        <Extras look={alien ? { ...look, facialHair: "None" } : look} id={st.a.id} />
        {look.dome && <Dome ink={INK} />}
      </g>
      {front[0] && arms[0]}{front[1] && arms[1]}
      {held && front[1] && <Held kind={held} r={r} t={t} />}
    </g>
  );
};

export const headAt = (st: Staged, y: number, s: number): Pt => { const r = solve(st.pose, BUILD, st.flip); return [st.x + r.head[0] * s, y + r.head[1] * s]; };

/** Namenlose Statisten im Hintergrund */
export const Extra: React.FC<{ x: number; y: number; s: number; t: number; seed: number }> = ({ x, y, s, t, seed }) => {
  const b = Math.sin(t * 5 + seed * 2.1), wave = seed % 3 === 0 ? Math.sin(t * 9) * 18 : 0;
  return (
    <g transform={`translate(${x} ${y - Math.abs(b) * 9}) scale(${s})`} fill="none" {...S}>
      <path d="M0 -190 L -40 0 M0 -190 L 40 0" strokeWidth={24} /><path d="M0 -390 V -190" strokeWidth={28} />
      <path d={seed % 3 === 0 ? `M0 -340 L 66 -380 L ${72 + wave} -460 M0 -340 L -58 -230` : `M0 -340 L ${-60 - b * 6} -232 M0 -340 L ${60 + b * 6} -232`} strokeWidth={22} />
      <g transform={`rotate(${b * 5} 0 -390)`}><circle cx="0" cy="-484" r="106" fill={SKIN} strokeWidth={13} /><ellipse cx="-38" cy="-496" rx="11" ry="19" fill={INK} stroke="none" /><ellipse cx="38" cy="-496" rx="11" ry="19" fill={INK} stroke="none" /><path d="M-54 -456 Q 0 -396 54 -456 Q 0 -432 -54 -456 Z" fill="#fff" strokeWidth={8} /></g>
    </g>
  );
};
