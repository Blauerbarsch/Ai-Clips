// Orte im POV-Comic: ruhige Räume mit Tiefe statt Farbflächen. Alles sitzt um die Bildmitte und wächst im Querformat mit.
import React from "react";
import { isOpenAir, isShared, sharedSet } from "../../past";
import { isSpace } from "../../space";
import { L, O, pen } from "./person";

const R: React.FC<{ x: number; y: number; w: number; h: number; r?: number; c: string; sw?: number }> = ({ x, y, w, h, r = 8, c, sw = 11 }) => <rect x={x} y={y} width={w} height={h} rx={r} fill={c} {...L} strokeWidth={sw} />;
const T: React.FC<{ x: number; y: number; s: number; children: string; c?: string }> = ({ x, y, s, children, c = O }) => (
  <text x={x} y={y} fontSize={s} textAnchor="middle" fill={c} style={{ fontFamily: "var(--comic)", fontWeight: "var(--comic-weight, 400)" as any }}>{children}</text>
);
const Window: React.FC<{ x: number; y: number; night?: boolean; blinds?: boolean }> = ({ x, y, night, blinds }) => (
  <g transform={`translate(${x} ${y})`}>
    <R x={0} y={0} w={400} h={500} c={night ? "#27306b" : "#bfe6f5"} />
    {[[14, 330, 70], [88, 230, 86], [178, 350, 64], [246, 190, 74], [324, 290, 64]].map(([a, b, w]) => <g key={a}><R x={a} y={b} w={w} h={494 - b} c={night ? "#3d478c" : "#e8a56b"} r={0} sw={6} />{[0, 1].map((i) => <rect key={i} x={a + 14 + i * (w - 42)} y={b + 26} width={14} height={20} fill={night ? "#ffe27a" : "#fff3d6"} />)}</g>)}
    {blinds ? Array.from({ length: 8 }).map((_, i) => <R key={i} x={-10} y={i * 34} w={420} h={17} r={5} c="#f7f3ea" sw={5} />) : <path d="M200 0 V500 M0 230 H400" {...L} />}
    <R x={-16} y={-22} w={432} h={32} c="#fff" sw={8} /><R x={-20} y={492} w={440} h={28} c="#fff" sw={8} />
  </g>
);
const Picture: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}><R x={0} y={0} w={230} h={190} c="#fff4cf" /><path d="M10 180 L74 84 L120 142 L160 100 L220 180Z" fill="#7dbb7f" {...L} strokeWidth={7} /><circle cx={176} cy={50} r={20} fill="#ffb300" {...L} strokeWidth={7} /></g>
);
const Lamp: React.FC<{ x: number }> = ({ x }) => <g><path d={`M${x} 0 V250`} {...L} /><path d={`M${x - 100} 350 Q${x - 80} 246 ${x} 240 Q${x + 80} 246 ${x + 100} 350Z`} fill="#ffcf5a" {...L} /></g>;
const Plant: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}>{[-50, -22, 8, 36, 60].map((a) => <path key={a} transform={`rotate(${a})`} d="M0 0 C-50 -110 -30 -230 0 -270 C30 -230 50 -110 0 0Z" fill="#5aa469" {...L} strokeWidth={8} />)}<path d="M-80 -20 H80 L60 150 H-60Z" fill="#d9774f" {...L} /></g>
);

export const Place: React.FC<{ kind: string; label?: string; c1: string; c2: string; W: number; bg: string; f: number }> = ({ kind, label, c1, c2, W, bg, f }) => {
  const cx = W / 2, night = bg === "night";
  const wall = { fill: `color-mix(in srgb, ${c1} 58%, ${night ? "#1b1f4d" : "#efe7dc"})` }, low = { fill: `color-mix(in srgb, ${c2} 62%, ${night ? "#141742" : "#a89a92"})` };
  if (isShared(kind)) return sharedSet(pen, pen, kind, { SW: W, floor: 1230, t: f / 30, bg, label });
  if (kind === "outside") return (
    <g>
      <rect width={W} height={1920} style={{ fill: night ? "#27306b" : `color-mix(in srgb, ${c1} 45%, #c7ecfa)` }} />
      <circle cx={cx + 330} cy={400} r={100} fill={night ? "#fdf3c4" : "#ffe14d"} {...L} />
      {[0, 1, 2].map((i) => <path key={i} transform={`translate(${((f * (0.7 + i * 0.3) + i * 520) % (W + 400)) - 260} ${330 + i * 120})`} d="M0 60 Q0 0 60 10 Q100 -30 150 10 Q210 0 210 60Z" fill="#fff" {...L} strokeWidth={9} opacity={night ? 0.4 : 1} />)}
      {Array.from({ length: Math.ceil(W / 270) + 1 }).map((_, i) => { const h = [560, 420, 640, 480][i % 4], x = i * 270 - 60; return <g key={i}><R x={x} y={1330 - h} w={250} h={h} r={0} c={["#e2a06d", "#8fb8c9", "#d9826b", "#b7a3d0"][i % 4]} />{[0, 1, 2].flatMap((r) => [0, 1].map((c) => <R key={`${r}${c}`} x={x + 42 + c * 100} y={1380 - h + r * 125} w={62} h={74} r={4} c={night ? "#ffe27a" : "#eaf7ff"} sw={7} />))}</g>; })}
      <rect y={1330} width={W} height={600} fill="#8b8f9c" stroke={O} strokeWidth={11} /><path d={`M0 1392 H${W}`} stroke="#fff" strokeWidth={16} strokeDasharray="110 70" />
    </g>
  );
  return (
    <g>
      <rect width={W} height={1920} style={wall} />
      {kind === "none" && <g>{Array.from({ length: Math.ceil(W / 130) }).map((_, i) => <path key={i} d={`M${i * 130 + 65} 0 V1180`} stroke="#fff" strokeWidth={26} opacity={night ? 0.06 : 0.22} />)}</g>}
      <rect y={1180} width={W} height={760} style={low} /><path d={`M0 1180 H${W}`} {...L} strokeWidth={24} /><path d={`M0 1180 H${W}`} stroke="#fff" strokeWidth={6} opacity={0.5} />
      {kind === "none" && <><Picture x={cx - 480} y={350} /><Lamp x={cx + 390} /></>}
      {kind === "home" && <><Window x={cx + 110} y={290} night={night} /><Picture x={cx - 460} y={390} /><path d={`M${cx - 520} 1420 V1010 Q${cx - 520} 930 ${cx - 440} 930 H${cx + 440} Q${cx + 520} 930 ${cx + 520} 1010 V1420Z`} fill="#c9705a" {...L} /><path d={`M${cx} 930 V1420`} {...L} strokeWidth={8} /></>}
      {kind === "kitchen" && <><R x={cx - 530} y={230} w={480} h={330} c="#fff" /><path d={`M${cx - 290} 230 V560`} {...L} /><circle cx={cx - 320} cy={500} r={11} fill={O} /><circle cx={cx - 260} cy={500} r={11} fill={O} />
        <R x={cx + 130} y={280} w={390} h={1150} r={36} c="#dcecf7" /><path d={`M${cx + 130} 640 H${cx + 520}`} {...L} /><path d={`M${cx + 180} 480 V590 M${cx + 180} 700 V860`} {...L} strokeWidth={20} /><R x={cx + 300} y={400} w={90} h={90} c="#ffe27a" sw={7} />
        <R x={cx - 540} y={1020} w={670} h={420} c="#e9b27a" /><R x={cx - 560} y={990} w={700} h={44} c="#fff" /></>}
      {kind === "office" && <><Window x={cx - 490} y={290} night={night} blinds /><R x={cx + 110} y={290} w={390} h={290} c="#fff" /><path d={`M${cx + 150} 530 L${cx + 240} 450 L${cx + 310} 490 L${cx + 450} 350`} fill="none" {...L} stroke="#43a047" /><Plant x={cx + 430} y={1060} /></>}
      {kind === "meeting" && <><R x={cx - 500} y={260} w={1000} h={720} c="#a8c9cc" /><path d={`M${cx - 170} 260 V980 M${cx + 170} 260 V980`} {...L} /><path d={`M${cx - 470} 520 L${cx - 300} 290 H${cx - 210} L${cx - 470} 680Z M${cx + 230} 960 L${cx + 480} 560 V760 L${cx + 360} 960Z`} fill="#fff" opacity={0.35} />
        {[-1, 1].map((s) => <g key={s}><R x={cx + s * 400 - 90} y={860} w={180} h={420} r={50} c="#55607f" /></g>)}</>}
      {kind === "door" && <><R x={cx - 330} y={230} w={660} h={1330} r={6} c="#fff" /><R x={cx - 285} y={275} w={570} h={1290} r={4} c="#c58a5c" /><R x={cx - 220} y={760} w={440} h={600} c="#b47a4e" sw={8} /><circle cx={cx + 225} cy={960} r={34} fill="#ffcf5a" {...L} />
        <R x={cx - 170} y={340} w={340} h={140} c="#fff" /><T x={cx} y={440} s={(label || "").length > 5 ? 60 : 92}>{label || "EXIT"}</T></>}
      {kind === "party" && <><path d={`M0 270 Q${cx} 440 ${W} 270`} fill="none" {...L} strokeWidth={8} />{Array.from({ length: 12 }).map((_, i) => { const x = ((i + 0.5) / 12) * W, y = 270 + Math.sin(((i + 0.5) / 12) * Math.PI) * 88; return <path key={i} d={`M${x - 34} ${y} h68 l-34 82Z`} fill={["#ff5252", "#ffd740", "#69f0ae", "#40c4ff"][i % 4]} {...L} strokeWidth={8} />; })}
        {[[-440, 700, "#ff5d8f"], [-350, 560, "#ffd740"], [430, 620, "#40c4ff"], [350, 780, "#9b7bea"]].map(([x, y, c], i) => <g key={i} transform={`translate(${cx + (x as number)} ${(y as number) + Math.sin(f / 18 + i) * 14})`}><path d="M0 100 Q30 260 -10 520" fill="none" {...L} strokeWidth={6} /><path d="M0 104 C-90 60 -90 -100 0 -100 C90 -100 90 60 0 104Z" fill={c as string} {...L} /><path d="M-34 -50 q10 -22 30 -24" fill="none" {...L} stroke="#fff" /></g>)}</>}
    </g>
  );
};

// Vordergrund, auf dem die Gegenstände stehen
export const Desk: React.FC<{ kind: string; W: number; y?: number }> = ({ kind, W, y = 1400 }) => {
  const stone = isOpenAir(kind), c = isSpace(kind) ? (stone ? ["#8d7f95", "#a99bb0", "#71647a"] : ["#55648a", "#7a8bb5", "#404c6d"]) : stone ? ["#c9826b", "#dd9a82", "#a7634f"] : kind === "meeting" || kind === "office" ? ["#8a5a3c", "#a9714d", "#6f452c"] : kind === "party" ? ["#f3f0fa", "#fff", "#cfc6e6"] : ["#b9794a", "#d29560", "#96592f"];
  return (
    <g>
      <rect x={-20} y={y} width={W + 40} height={560} fill={c[0]} {...L} /><rect x={-20} y={y} width={W + 40} height={46} fill={c[1]} {...L} strokeWidth={8} />
      {Array.from({ length: Math.ceil(W / 360) }).map((_, i) => <path key={i} d={stone ? `M${i * 360 + 60} ${y + 46} V${y + 170} M${i * 360 + 240} ${y + 170} V${y + 300} M${i * 360} ${y + 170} H${i * 360 + 360} M${i * 360} ${y + 300} H${i * 360 + 360}` : `M${i * 360 + 40} ${y + 130} h220 M${i * 360 + 170} ${y + 250} h170`} stroke={c[2]} strokeWidth={8} strokeLinecap="round" />)}
    </g>
  );
};
