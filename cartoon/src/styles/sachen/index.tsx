// Sprechende Sachen: Gegenstände mit Gesicht auf dem Küchentisch. Bilder: blender/sachen.py, alles selbst entworfen.
import React from "react";
import fig from "../../../public/sachen/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { HELD, RAGE } from "../../puppet";
import { ALIENS, FigureProps, flatKit, Head, makeStyle3D, Part, Sprite } from "../../sprite3d";

const RAD = Math.PI / 180;
// Schulter: seitlich, über dem Tisch (wie FIGUREN[...]["schulter"] in blender/sachen.py)
const SHOULDER: Record<string, [number, number]> = { toaster: [0.54, 0.46], milch: [0.36, 0.5], kanne: [0.52, 0.42], wecker: [0.56, 0.62], kaktus: [0.42, 0.62], senf: [0.38, 0.56] };
const kit = flatKit("sachen", fig, 560, raum);
const glove = (n: string): Part | undefined => { const v = (fig as Record<string, number[]>)[`hand/${n}`]; return v && { file: `sachen/hand/${n}.webp`, w: v[0], h: v[1], px: v[2], py: v[3], ppu: 560 }; };

const Thing: React.FC<FigureProps> = ({ fig: name, st, x, y, unit, t }) => {
  const q = st.pose, k = unit / 340, [sw, sh] = SHOULDER[name] ?? [0.5, 0.5], held = HELD[st.a.body], rage = RAGE.has(st.face);
  const lift = q.lift * k * 0.8, L = q.lean * 0.9, low = 1 - q.crouch * 0.0025, breath = 1 + Math.sin(t * 3.4 + st.x) * 0.008 + st.open * 0.018;
  const arm = (s: -1 | 1, up: number, el: number) => {
    const sx = (s * sw * Math.cos(L * RAD) + sh * Math.sin(L * RAD)) * unit + q.dx * k, sy = -sh * unit * low - lift - q.shrug * 0.4 * k, a = Math.max(-150, Math.min(150, up + s * 22));
    const ex = sx + Math.sin(a * RAD) * 0.3 * unit, ey = sy + Math.cos(a * RAD) * 0.3 * unit, r = a + el, hx = ex + Math.sin(r * RAD) * 0.3 * unit, hy = Math.min(ey + Math.cos(r * RAD) * 0.3 * unit, -0.2 * unit);
    const d = `M${sx} ${sy} Q ${ex + (ex - (sx + hx) / 2) * 0.7} ${ey + (ey - (sy + hy) / 2) * 0.7} ${hx} ${hy}`;
    const kind = s > 0 && (st.a.body === "PointingFingerWB" || st.a.body === "PointingUp") ? "zeigen" : rage || (s > 0 && held) ? "faust" : "offen";
    const item = s > 0 && held ? kit.item({ mug: "coffee", phone: "phone", paper: "letter", pad: "phone", knife: "key", board: "letter" }[held]) : undefined;
    return (
      <React.Fragment key={s}>
        <svg width={2} height={2} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          <path d={d} fill="none" stroke="#1b1a1d" strokeWidth={0.062 * unit} strokeLinecap="round" /><path d={d} fill="none" stroke="#8b8a94" strokeWidth={0.014 * unit} strokeLinecap="round" transform={`translate(${-0.012 * unit} ${-0.01 * unit})`} opacity={0.8} />
        </svg>
        {item && <Sprite p={item} x={hx + Math.sin(r * RAD) * 0.12 * unit} y={hy - 0.14 * unit} unit={unit * 0.42} />}
        <Sprite p={glove(kind)} x={hx} y={hy} unit={unit * 1.12} rot={-r} flip={s < 0} />
      </React.Fragment>
    );
  };
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, transform: st.flip ? "scaleX(-1)" : undefined }}>
      <div style={{ position: "absolute", left: q.dx * k, top: -lift, transformOrigin: "0 0", transform: `scale(${2 - low * breath}, ${low * breath})` }}><Head kit={kit} fig={name} st={st} x={0} y={0} unit={unit} rot={L + q.head * 0.35} /></div>
      {arm(1, q.aR, q.eR)}{arm(-1, q.aL, q.eL)}
    </div>
  );
};

export default makeStyle3D({
  kit, Figure: Thing, ledge: "table", height: 0, headTop: 1.15,
  units: { solo: 660, one: 480, two: 395, three: 300 },
  figures: [
    { name: "toaster", hair: ["short", "beanie", "cap", "bald"] }, { name: "milch", hair: ["long", "bob", "hijab", "short"] }, { name: "kanne", hair: ["bun", "buns", "rim"], species: ALIENS },
    { name: "wecker", hair: ["rim", "curly", "bald"] }, { name: "kaktus", hair: ["spiky", "mohawk", "curly"], species: ALIENS }, { name: "senf", hair: ["short", "bob", "cap", "beanie"] },
  ],
  build: { shoulder: [0.5, 0.5], arm: 0.3, fore: 0.3, neck: 0 },
});
