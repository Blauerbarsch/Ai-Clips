// Papierfigur: starre Arm- und Beinteile, an den Gelenken mit Musterklammern verbunden. Mimik aus Papierstücken zum Austauschen.
import React from "react";
import { random } from "remotion";
import { circle } from "../../furniture";
import { Build, EXPR, Expr, hairColor, hairKind, HELD, Look, Pt, shade, solve } from "../../puppet";
import { crest, Dome, isAlien, SPECIES_SKIN, SUIT, suitCollar, suitPanel } from "../../space";
import { helmet, isViking, tunic } from "../../outfit";
import type { Staged } from "../../stage";
import { box, Brad, cut, paper, PEN, ribbon } from "./cut";

export const BUILD: Build = { torso: 236, arm: 112, fore: 104, thigh: 92, shin: 92, neck: 6, headR: 132, shoulder: 84, hip: 44 };
const SKINS = ["#f0c6a6", "#d99e78", "#a86f4c", "#f3d3bb", "#7d4e36", "#e6b48c"];
const skinOf = (id: string, l: Look) => SPECIES_SKIN[l.species ?? ""] ?? SKINS[Math.floor(random(`skin${id}${l.color}`) * SKINS.length)];
const ang = (a: Pt, b: Pt) => (-Math.atan2(b[0] - a[0], b[1] - a[1]) * 180) / Math.PI;
const small = { lift: 0.4, w: 3, j: 2 };

/** starres Teil von a nach b, oben wa und unten wb breit */
const limb = (a: Pt, b: Pt, wa: number, wb: number, c: string, over = 14) => {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
  return cut([[-wa / 2, -over], [wa / 2, -over], [(wa + wb) / 4 + 2, l / 2], [wb / 2, l + over * 0.6], [-wb / 2, l + over * 0.6], [-(wa + wb) / 4 - 2, l / 2]], c, { o: a, rot: ang(a, b), j: 2.5, lift: 0.8 });
};

const arc = (w: number, d: number, n = 7, y = 0): Pt[] => [...Array(n)].map((_, i) => { const u = (i / (n - 1)) * 2 - 1; return [u * w, y + d * (1 - u * u)]; });
const bow = (w: number, top: number, bottom: number): Pt[] => [...arc(w, top), ...arc(w * 0.96, bottom).reverse().slice(1, -1)];

const PaperFace: React.FC<{ st: Staged; t: number; skin: string }> = ({ st, t, skin }) => {
  const ex: Expr = EXPR[st.face] ?? EXPR.Calm, dark = "#5a1730";
  const eye = (s: number) => {
    const x = s * 48, y = -14, R = ex.eye === "wide" ? 46 : 37;
    if (ex.eye === "happy") return cut(ribbon(arc(30, -30, 7, y + 12).map(([a, b]): Pt => [a + x, b]), 12), PEN, { ...small, j: 1 });
    if (ex.eye === "closed" || (st.blink && !["tight", "love"].includes(ex.eye))) return cut(ribbon(arc(30, 20, 7, y - 4).map(([a, b]): Pt => [a + x, b]), 11), PEN, { ...small, j: 1 });
    if (ex.eye === "tight") return cut(ribbon([[x + s * 28, y - 26], [x - s * 22, y], [x + s * 28, y + 26]], 13), PEN, { ...small, j: 1 });
    if (ex.eye === "dot") return cut(circle(x, y, 13, 14, 9), PEN, { ...small, w: 1 });
    if (ex.eye === "love") return cut([[0, 40], [-40, 2], [-36, -28], [-14, -32], [0, -14], [14, -32], [36, -28], [40, 2]].map(([a, b]): Pt => [a + x, b + y]), "#f0386b", small);
    const pr = 17 * (ex.pupil ?? 1) + 1, lx = x + st.look[0] * (R - pr) * 0.75, ly = y + st.look[1] * (R - pr) * 0.75, lid = ex.eye === "half" || ex.eye === "squint";
    return (<g>{cut(circle(x, y, R, R * 1.1, 14, 0.2), "#fffdf6", { ...small, w: 2 })}{cut(circle(lx, ly + (lid ? 9 : 0), pr, pr, 9), PEN, { lift: 0.25, w: 0, j: 1 })}
      {lid && cut([[x - R - 5, y - R - 6], [x + R + 5, y - R - 6], [x + R + 7, y - (ex.eye === "half" ? 8 : 0)], [x - R - 7, y - (ex.eye === "half" ? 8 : 0)]], shade(skin, -0.1), small)}
      {ex.eye === "squint" && cut([[x - R - 4, y + 17], [x + R + 4, y + 17], [x + R - 4, y + R + 8], [x - R + 4, y + R + 8]], shade(skin, -0.08), small)}</g>);
  };
  const o = Math.max(0, Math.min(1, st.open)), my = 58;
  const inMouth = (pts: Pt[], c: string) => cut(pts.map(([a, b]): Pt => [a, b + my]), c, { ...small, lift: 0.3 });
  const teeth = (w: number, y: number, h = 15) => inMouth([[-w, y], [0, y + 6], [w, y], [w * 0.9, y + h], [0, y + h + 5], [-w * 0.9, y + h]], "#fffdf6");
  const tongue = (y: number, w = 24) => inMouth(circle(0, y, w, 11, 9), "#e0626f");
  let m: React.ReactNode;
  switch (ex.mouth) {
    case "grin": m = <g>{inMouth(bow(56, 6, 50 + o * 16), dark)}{tongue(41 + o * 14)}{teeth(48, 2)}</g>; break;
    case "laugh": { const h = 58 + Math.abs(Math.sin(t * 15)) * 18; m = <g>{inMouth(bow(64, -2, h), dark)}{tongue(h - 13, 30)}{teeth(56, -5)}</g>; break; }
    case "wail": { const h = 42 + Math.max(o * 18, Math.abs(Math.sin(t * 11)) * 14); m = <g>{inMouth([[-46, h], [-40, 6], [-16, -14], [16, -14], [40, 6], [46, h], [16, h - 10], [-16, h - 10]], dark)}{tongue(h - 20)}</g>; break; }
    case "o": m = inMouth(circle(0, 14, 23 + o * 6, 30 + o * 10, 12), dark); break;
    case "fangs": m = <g>{inMouth(bow(66, 0, 58), "#4a0820")}{inMouth([[-58, 2], [-44, 26], [-30, 6], [-14, 30], [0, 8], [14, 30], [30, 6], [44, 26], [58, 2]], "#fffdf6")}</g>; break;
    case "grit": m = <g>{inMouth(box(-46, -4, 92, 40 + o * 8), "#fffdf6")}{inMouth(ribbon([[-44, 16], [44, 16]], 6), PEN)}{[-22, 0, 22].map((x) => <g key={x}>{inMouth(ribbon([[x, -2], [x, 34 + o * 8]], 5), PEN)}</g>)}</g>; break;
    case "chew": m = inMouth(ribbon(arc(26, 18 + Math.sin(t * 16) * 10), 12), dark); break;
    default:
      if (o > 0.12) { const h = 12 + o * 34; m = <g>{inMouth(bow(40 - o * 6, ex.mouth === "frown" ? -10 : -2, h), dark)}{o > 0.5 && teeth(30, -5, 9)}</g>; }
      else {
        const line: Pt[] = ex.mouth === "smile" ? arc(40, 26) : ex.mouth === "frown" ? arc(36, -24, 7, 18) : ex.mouth === "smirk" ? [[-34, 10], [-8, 15], [18, 8], [40, -10]] : ex.mouth === "wavy" ? [[-40, 14], [-20, 2], [0, 14], [20, 2], [40, 14]] : [[-32, 8], [0, 9], [32, 8]];
        m = cut(ribbon(line, 12).map(([a, b]): Pt => [a, b + my]), dark, { ...small, j: 1, w: 2 });
      }
  }
  return (
    <g transform={`translate(${st.look[0] * 8} ${st.look[1] * 4})`}>
      {ex.blush && [-1, 1].map((s) => <g key={s}>{cut(circle(s * 84, 38, 20, 16, 9), "#ee8f86", { ...small, lift: 0.2 })}</g>)}
      {eye(-1)}{eye(1)}{cut([[-9, 14], [9, 14], [20, 44], [-20, 44]], shade(skin, -0.13), small)}{m}
      {ex.vein && cut([[74, -92], [84, -106], [92, -92], [108, -88], [94, -78], [92, -62], [82, -74], [66, -78]], "#e5392f", small)}
    </g>
  );
};

// Brauen liegen über den Haaren, sonst verschwinden sie unter dem Pony
const Brows: React.FC<{ st: Staged; hair: string }> = ({ st, hair }) => {
  const ex: Expr = EXPR[st.face] ?? EXPR.Calm, up = st.pop * 16;
  const brow = (s: number) => {
    const skew = s > 0 ? ex.browSkew ?? 0 : 0;
    return cut([[-34, 6], [-30, -11], [32, -9], [34, 9]], shade(hair, -0.5), { ...small, o: [s * 48, -68 + (ex.browY ?? 0) - up - skew + (ex.brow < 0 ? 10 : 0)], rot: s * (ex.brow + skew) });
  };
  return ex.eye === "dot" ? null : <g transform={`translate(${st.look[0] * 8} ${st.look[1] * 4})`}>{brow(-1)}{brow(1)}</g>;
};

const zig = (n: number, r1: number, r2: number, a0: number, a1: number): Pt[] => [...Array(n * 2 + 1)].map((_, i) => { const a = a0 + ((a1 - a0) * i) / (n * 2), r = i % 2 ? r2 : r1; return [Math.cos(a) * r, Math.sin(a) * r * 1.05]; });
const Hair: React.FC<{ look: Look; c: string; back?: boolean }> = ({ look, c, back }) => {
  const k = hairKind(look.hair), hat = shade(look.color, -0.3), P = Math.PI;
  const cap: Pt[] = [[-134, -14], [-140, -96], [-96, -160], [0, -178], [96, -160], [140, -96], [134, -14], [98, -74], [0, -88], [-98, -74]];
  if (back) {
    if (k === "long") return cut([[-130, -60], [-150, -10], [-168, 190], [-110, 206], [110, 206], [168, 190], [150, -10], [130, -60], [70, -170], [-70, -170]], c);
    if (k === "bob") return cut([[-130, -60], [-156, 0], [-160, 108], [-96, 120], [96, 120], [160, 108], [156, 0], [130, -60], [70, -172], [-70, -172]], c);
    if (k === "bun") return cut(circle(0, -186, 50, 48, 12), c);
    if (k === "buns") return <g>{cut(circle(-112, -140, 50, 48, 12), c)}{cut(circle(112, -140, 50, 48, 12), c)}</g>;
    if (k === "curly") return cut(zig(17, 176, 150, P * 0.9, P * 2.1), c);
    if (k === "mohawk") return cut([[-40, -110], [-66, -196], [-24, -174], [-8, -236], [18, -180], [58, -214], [44, -110]], c);
    if (k === "hijab") return cut([[-146, -20], [-120, -140], [0, -186], [120, -140], [146, -20], [150, 170], [80, 214], [-80, 214], [-150, 170]], look.color);
    return null;
  }
  switch (k) {
    case "bald": case "mohawk": return null;
    case "rim": return <g>{cut([[-128, 0], [-158, -14], [-154, -70], [-122, -76]], c, small)}{cut([[128, 0], [158, -14], [154, -70], [122, -76]], c, small)}</g>;
    case "spiky": return cut([[-134, -18], [-164, -96], [-118, -88], [-128, -176], [-60, -140], [-26, -214], [12, -148], [74, -200], [82, -130], [142, -150], [124, -86], [160, -64], [132, -18], [96, -70], [-96, -70]], c);
    case "long": case "bob": return cut([[-136, 26], [-144, -90], [-96, -164], [0, -182], [96, -164], [144, -90], [136, 26], [106, -46], [44, -96], [-20, -52], [-104, -40]], c);
    case "curly": return cut([[-134, -30], [-146, -100], [-110, -118], [-96, -162], [-50, -150], [-10, -178], [30, -152], [84, -164], [100, -122], [146, -100], [134, -30], [104, -62], [76, -52], [44, -80], [10, -62], [-26, -82], [-60, -56], [-94, -70]], c);
    case "beanie": return <g>{cut([[-138, -56], [-124, -140], [-60, -188], [60, -188], [124, -140], [138, -56]], hat)}{cut(box(-146, -92, 292, 46), shade(hat, 0.3))}{cut(circle(0, -196, 28, 26, 10), "#fffaf0", small)}</g>;
    case "cap": return <g>{cut([[-136, -60], [-120, -146], [-50, -184], [60, -184], [124, -140], [138, -60]], hat)}{cut([[-10, -88], [130, -84], [210, -44], [60, -50]], shade(hat, -0.25))}</g>;
    case "hijab": return <g>{cut([[-142, 40], [-138, -90], [-80, -160], [0, -176], [80, -160], [138, -90], [142, 40], [108, -20], [92, -80], [0, -112], [-92, -80], [-108, -20]], look.color)}{cut([[-142, 30], [-108, 60], [-60, 120], [0, 136], [60, 120], [108, 60], [142, 30], [120, 150], [0, 176], [-120, 150]], look.color)}</g>;
    default: return cut(cap, c);
  }
};
const Extras: React.FC<{ look: Look; c: string }> = ({ look, c }) => {
  const a = look.accessory ?? "None", b = look.facialHair ?? "None", d = shade(c, -0.15);
  return (<g>
    {(b === "Goatee" || b === "Chin") && cut([[-34, 104], [34, 104], [24, 150], [0, 164], [-24, 150]], d, small)}
    {b === "Full" && cut([[-132, 20], [-104, 60], [-56, 98], [56, 98], [104, 60], [132, 20], [110, 128], [40, 164], [-40, 164], [-110, 128]], d, small)}
    {b === "MoustacheThin" && cut(ribbon([[-44, 54], [0, 42], [44, 54]], 13), d, small)}
    {b === "Handlebars" && cut([[0, 40], [-44, 38], [-84, 18], [-72, 54], [-30, 62], [0, 52], [30, 62], [72, 54], [84, 18], [44, 38]], d, small)}
    {/^Glass/.test(a) && <g fill="none" stroke={PEN} strokeWidth={11}><circle cx="-48" cy="-14" r="51" /><circle cx="48" cy="-14" r="51" /><path d="M-98 -20 L -134 -30 M98 -20 L 134 -30" /></g>}
    {/^Sun/.test(a) && <g>{cut([[-104, -52], [104, -52], [100, -10], [70, 26], [28, 20], [8, -22], [-8, -22], [-28, 20], [-70, 26], [-100, -10]], PEN, small)}{cut([[-84, -38], [-58, -38], [-74, -6]], "#8fa3c9", { lift: 0, w: 0, j: 1 })}</g>}
    {a === "Eyepatch" && <g>{cut(ribbon([[-134, -72], [134, -22]], 12), PEN, small)}{cut([[8, -50], [96, -34], [80, 24], [40, 36], [10, 10]], PEN, small)}</g>}
  </g>);
};

const held = (kind: string, L: Pt, R: Pt, side: number, t: number) => {
  const mid: Pt = [(L[0] + R[0]) / 2, (L[1] + R[1]) / 2], m = (p: Pt[], o: Pt, rot = 0, c = "#fffaf0") => cut(p.map(([x, y]): Pt => [x * side, y]), c, { ...small, o, rot: rot * side, lift: 0.7 });
  const txt = (o: Pt, w: number, rows: number[]) => <g transform={`translate(${o[0]} ${o[1]})`} stroke={PEN} strokeWidth={7} strokeLinecap="round">{rows.map((y) => <path key={y} d={`M${-w} ${y} H ${w}`} />)}</g>;
  switch (kind) {
    case "paper": { const o: Pt = [mid[0], mid[1] - 20]; return <g>{m(box(-66, -86, 132, 160), o)}{txt(o, 42, [-48, -20, 8, 36])}</g>; }
    case "pad": return <g>{m([[-86, -30], [86, -30], [96, 44], [56, 40], [36, 14], [-36, 14], [-56, 40], [-96, 44]], mid, Math.sin(t * 17) * 5, "#4a5560")}{cut(circle(mid[0] + 50, mid[1] - 4, 11, 11, 8), "#e5392f", small)}{cut(circle(mid[0] - 50, mid[1] - 4, 14, 14, 8), "#fffaf0", small)}</g>;
    case "mug": return <g>{m([[34, -40], [74, -36], [70, 16], [30, 20], [30, 4], [54, 0], [56, -20], [34, -24]], [R[0], R[1] - 34], 0, "#e5574b")}{m([[-42, -56], [42, -56], [34, 38], [-34, 38]], [R[0], R[1] - 34], 0, "#e5574b")}{m([[-36, -28], [36, -28], [34, 6], [-34, 6]], [R[0], R[1] - 34])}</g>;
    case "phone": return <g>{m(box(-38, -70, 76, 140), [R[0], R[1] - 46], 8, "#2c3440")}{m(box(-27, -54, 54, 104), [R[0], R[1] - 46], 8, "#9fe0f5")}</g>;
    case "knife": return <g>{m([[-10, 0], [-14, -140], [16, -104], [16, 0]], [R[0], R[1] - 20], -6, "#dfe6ea")}{m(box(-14, -8, 34, 60), [R[0], R[1] - 20], -6, "#8a5a3a")}</g>;
    case "board": { const o: Pt = [R[0] - side * 24, R[1] - 24]; return <g>{m(box(-60, -80, 120, 160), o, 0, "#c98d56")}{m(box(-46, -60, 92, 128), o)}{txt(o, 28, [-34, -8, 18, 42])}{m(box(-22, -94, 44, 26), o, 0, "#aab7c2")}</g>; }
  }
  return null;
};

export const PaperToon: React.FC<{ st: Staged; t: number; y: number; s: number }> = ({ st, t, y, s }) => {
  const r = solve(st.pose, BUILD, st.flip), look = st.cast, id = st.a.id, body = st.a.body, skin = skinOf(id, look), sp = look.species, alien = isAlien(sp), astro = sp === "astronaut", hc = alien ? shade(skin, -0.2) : hairColor(id, look);
  const base = astro ? SUIT : look.color === "#fff" ? "#e9e2d2" : shade(look.color, -0.06), dress = look.outfit === "dress", suit = look.outfit === "suit", coat = look.outfit === "doctor";
  const top = coat ? "#fffaf0" : suit ? shade(base, -0.45) : base, pants = astro ? "#dfe5ec" : suit ? shade(base, -0.55) : shade(["#5b78c9", "#5f4a70", "#4d6b57", "#8a5a3a"][Math.floor(random(`pants${id}`) * 4)], -0.05);
  const front = (h: Pt) => h[1] < r.head[1] + BUILD.headR && Math.abs(h[0] - r.head[0]) < BUILD.headR * 1.3;
  const side = r.haR[0] >= r.chest[0] ? 1 : -1, H = HELD[body], two = H === "paper" || H === "pad", heldSide = st.flip ? "L" : "R";
  const arm = (sh: Pt, el: Pt, ha: Pt, k: string) => (
    <g key={k}>{limb(sh, el, 58, 50, top)}{cut(circle(0, 0, 32, 34, 11), skin, { o: ha, rot: ang(el, ha), j: 2, lift: 0.7 })}{limb(el, [el[0] + (ha[0] - el[0]) * 0.82, el[1] + (ha[1] - el[1]) * 0.82], 50, 42, top)}<Brad p={sh} /><Brad p={el} s={0.85} /></g>
  );
  const arms = [arm(r.shL, r.elL, r.haL, "l"), arm(r.shR, r.elR, r.haR, "r")], fr = [front(r.haL), front(r.haR)];
  const main = heldSide === "L" ? r.haL : r.haR;
  const thing = H && held(H, r.haL, two ? r.haR : main, two ? 1 : main[0] >= r.chest[0] ? 1 : -1, t);
  const inFront = H && !two && (heldSide === "L" ? fr[0] : fr[1]);
  const walk = st.walking || st.pose.kL !== 0, dir = st.flip ? -1 : 1, T = BUILD.torso;
  const leg = (h: Pt, k: Pt, f: Pt, d: number, n: string) => (
    <g key={n}>{limb(k, f, 48, 42, dress ? skin : pants)}{limb(h, k, 58, 50, dress ? skin : pants)}{!dress && <Brad p={k} s={0.7} />}{cut([[-30, 14], [-26, -16], [20, -18], [58, -4], [62, 18]].map(([a, b]): Pt => [a * d, b]), shade(base, -0.5), { o: f, j: 2 })}</g>
  );
  const at = (p: Pt[], c: string, o = {}) => cut(p, c, { o: r.hip, rot: r.lean, ...o });
  const tie = Math.sin(t * 2) * 2;
  return (
    <g transform={`translate(${st.x} ${y}) scale(${s * (1 + st.squash)} ${s * (1 - st.squash)})`}>
      <g transform={`translate(${r.head[0]} ${r.head[1]}) rotate(${r.headRot})`}>{alien ? <g transform="scale(1.32)">{crest(paper, sp, t, true)}</g> : <Hair look={look} c={hc} back />}</g>
      {leg(r.hiL, r.knL, r.foL, walk ? dir : -1, "l")}{leg(r.hiR, r.knR, r.foR, walk ? dir : 1, "r")}
      {cut(box(-32, -34, 64, 70), shade(skin, -0.12), { o: r.chest, rot: r.lean, lift: 0.5 })}
      {dress ? at([[-88, -T + 4], [88, -T + 4], [74, -90], [150, 74], [50, 86], [-50, 86], [-150, 74], [-74, -90]], top)
        : at([[-96, -T + 6], [-30, -T - 6], [30, -T - 6], [96, -T + 6], [92, -90], [102, 44], [0, 50], [-102, 44], [-92, -90]], top)}
      {(suit || coat) && at([[-36, -T - 4], [36, -T - 4], [0, -96]], suit ? "#fffaf0" : base, small)}
      {suit && at([[-12, -T + 12], [12, -T + 12], [18 + tie, -130], [tie, -106], [-18 + tie, -130]], "#e5392f", small)}
      {astro && !suit && !coat && !dress && <g transform={`translate(${r.hip[0]} ${r.hip[1]}) rotate(${r.lean}) translate(0 -112)`}><g transform="scale(1.2)">{suitPanel(paper, look.color, t)}</g><g transform="translate(0 -92)">{suitCollar(paper, 170, look.color)}</g></g>}
      {!astro && !suit && !coat && !dress && (look.outfit === "hoodie" ? at([[-54, -78], [54, -78], [66, -22], [-66, -22]], shade(base, -0.2), small) : look.outfit === "sweater" ? <g>{at(box(-93, -150, 186, 26), "#fffaf0", small)}{at(box(-92, -104, 184, 26), "#fffaf0", small)}</g> : at([[-32, -T - 4], [32, -T - 4], [0, -T + 52]], skin, small))}
      {!dress && !coat && at(box(-102, 8, 204, 34), shade(top, -0.3), small)}
      {isViking(sp) && <g transform={`translate(${r.hip[0]} ${r.hip[1]}) rotate(${r.lean})`}>{tunic(paper, 98, -T + 12, -16)}</g>}
      {coat && [-110, -60, -10].map((q) => <g key={q}>{at(circle(0, q + 40, 9, 9, 8), PEN, { ...small, w: 1 })}</g>)}
      {!fr[0] && arms[0]}{!fr[1] && arms[1]}{H && !inFront && thing}
      <g transform={`translate(${r.head[0]} ${r.head[1]}) rotate(${r.headRot})`}>
        {!alien && hairKind(look.hair) !== "hijab" && <g>{cut(circle(-132, 8, 28, 38, 10), skin, small)}{cut(circle(132, 8, 28, 38, 10), skin, small)}</g>}
        {cut(sp === "robot" ? [[-128, -128], [0, -134], [128, -128], [134, 0], [128, 128], [0, 134], [-128, 128], [-134, 0]] : [[-124, -112], [-60, -138], [60, -138], [124, -112], [138, 20], [104, 116], [36, 142], [-36, 142], [-104, 116], [-138, 20]], skin, { j: 3 })}
        <PaperFace st={st} t={t} skin={skin} />
        {alien ? <g transform="scale(1.32)">{crest(paper, sp, t, false)}</g> : <Hair look={look} c={hc} />}
        {isViking(sp) && <g transform="scale(1.34)">{helmet(paper)}</g>}
        <Brows st={st} hair={hc} />
        <Extras look={alien ? { ...look, facialHair: "None" } : look} c={hc} />
        {look.dome && <Dome ink="#fffaf0" r={206} w={12} />}
      </g>
      {fr[0] && arms[0]}{fr[1] && arms[1]}{H && inFront && thing}
    </g>
  );
};
export const headAt = (st: Staged, y: number, s: number): Pt => { const r = solve(st.pose, BUILD, st.flip); return [st.x + r.head[0] * s, y + r.head[1] * s]; };
