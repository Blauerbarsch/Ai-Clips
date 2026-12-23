// 15-Sekunden-Beispiel: "Lunch Thief" im 2D-Sticker-Cartoon-Stil
import React from "react";
import { AbsoluteFill, Sequence, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring } from "remotion";
import { Audio } from "@remotion/media";
import { loadFont } from "@remotion/fonts";
import tl from "../public/timeline.json";
import { Backdrop, Bubble, Comic, INK, Particles, Pop, Punch, Toon } from "./kit";
import { Bowl, Chili, Clock, Door, Flames, Fridge, Label, Lunchbox, MeetingTable, Plant, Stamp, Whiteboard } from "./props";

loadFont({ family: "Luckiest", url: staticFile("luckiest.woff2") });

const ME = { hair: "Long", color: "#ffd54f" } as const;
const BRAD = { hair: "ShortMessy", color: "#69f0ae", facialHair: "Goatee" } as const;
const BOSS = { hair: "BaldSides", color: "#b39ddb", accessory: "GlassRoundThick", facialHair: "MoustacheThin" } as const;
const HR = { hair: "Bun", color: "#ff8a80", accessory: "GlassButterfly" } as const;

// Szenen (Start in Sekunden) – Schnitte sitzen auf den Satzanfängen
export const CUTS = [0, 2.2, 4.6, 6.13, 7.75, 9.33, 11.22, 12.55];
export const TOTAL = 15;

const Scene1 = () => (
  <>
    <Backdrop c1="#4fc3f7" c2="#29b6f6" floor="#ffe0b2" floorY={1480} />
    <Plant x={60} y={1150} />
    <Fridge x={600} y={740} openAt={1.15} glow />
    <Toon {...BRAD} body="WalkingWB" face="Suspicious" faces={[[1.2, "LoveGrin"]]} x={0} y={1620} h={1060}
      anim="sneak" anims={[[1.3, "idle"]]} moveX={[0, 1.3, 150, 470]} />
    <Pop at={1.25} x={810} y={600} wobble={6}><Comic size={110} color="#ffea00">YOINK!</Comic></Pop>
  </>
);

const Scene2 = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const slap = 0.85;
  const k = spring({ frame: f - slap * fps, fps, config: { damping: 7, stiffness: 260 } });
  return (
    <>
      <Backdrop c1="#ffca28" c2="#ffb300" floor="#8d6e63" floorY={1320} />
      <Punch at={[slap]} amount={0.07} origin="50% 60%">
        <div style={{ position: "absolute", left: 240, top: 860 }}>
          <Lunchbox w={680} />
        </div>
        <div style={{ position: "absolute", left: 400, top: 1010, scale: `${interpolate(k, [0, 1], [3.2, 1.3])}`, rotate: `${interpolate(k, [0, 1], [-30, -6])}deg`, transformOrigin: "50% 50%", opacity: k > 0.02 ? 1 : 0 }}>
          <Label lines={["EXTREMELY SPICY!", "DO NOT EAT"]} />
        </div>
        <Toon {...ME} body="Explaining" face="Cheeky" talkFace="SmileTeeth" talk={[[0, 2.0]]} x={230} y={1200} h={760} crop
          faces={[[0.9, "SmileBig"]]} anim="idle" />
      </Punch>
      <Pop at={slap} x={800} y={760} rot={12}><Comic size={120} color="#ff5252">SLAP!</Comic></Pop>
    </>
  );
};

const Scene3 = () => (
  <>
    <Backdrop c1="#69f0ae" c2="#00e676" floor="#ffe0b2" floorY={1500} spin={10} />
    <Toon {...BRAD} body="Coffee" face="SmileLol" faces={[[0.55, "EatingHappy"]]} x={540} y={1430} h={980} crop
      anim="laugh" anims={[[0.55, "idle"]]} />
    <Pop at={0.05} x={230} y={520} rot={-14} wobble={8}><Comic size={130} color="#fff">HA</Comic></Pop>
    <Pop at={0.2} x={850} y={430} rot={10} wobble={8}><Comic size={160} color="#ffea00">HA!</Comic></Pop>
    <Pop at={0.6} x={540} y={300} wobble={3}><Comic size={100} color="#fff">*NOM NOM*</Comic></Pop>
    <Particles kind="crumbs" x={560} y={760} from={0.6} count={10} />
  </>
);

const Scene4 = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const shake = 0;
  return (
    <>
      <Backdrop c1="#d50000" c2="#ff1744" spin={30} />
      <Punch at={[0, 0.75]} amount={0.12}>
        <div style={{ position: "absolute", left: 0, right: 0, top: 1080, height: 400 }}>
          <div style={{ position: "absolute", left: 60, top: 0 }}><Flames w={960} h={380} /></div>
        </div>
        <div style={{ position: "absolute", left: 260, top: 1180 }}><Bowl w={560} /></div>
        <Pop at={0.05} x={560} y={930} damping={6}>
          <div style={{ rotate: `${Math.sin(t * 20) * 6 + shake}deg`, filter: "drop-shadow(8px 0 0 #fff) drop-shadow(-8px 0 0 #fff) drop-shadow(0 8px 0 #fff) drop-shadow(0 -8px 0 #fff)" }}>
            <Chili size={420} />
          </div>
        </Pop>
        <Pop at={0.15} x={540} y={470} rot={-4} wobble={3}><Comic size={150} color="#ffea00">GHOST</Comic></Pop>
        <Pop at={0.3} x={540} y={620} rot={3} wobble={3}><Comic size={150} color="#ffea00">PEPPER</Comic></Pop>
      </Punch>
      {/* Reaktions-Cutin: Brad merkt es */}
      <Sequence from={Math.round(0.95 * fps)} layout="none">
        <div style={{ position: "absolute", right: 30, top: 1180, width: 420, height: 420, borderRadius: "50%", background: "#fff59d", border: `12px solid ${INK}`, overflow: "hidden", boxShadow: "14px 16px 0 rgba(0,0,0,0.3)" }}>
          <div style={{ position: "absolute", left: -20, top: 10 }}>
            <Toon {...BRAD} body="Shirt" face="Awe" x={230} y={560} h={560} crop anim="shake" />
          </div>
        </div>
      </Sequence>
    </>
  );
};

const Scene5 = () => (
  <>
    <Backdrop c1="#b39ddb" c2="#9575cd" burst={false} floor="#d7ccc8" floorY={1500} />
    <Whiteboard x={480} y={360} />
    <Clock x={110} y={330} speed={40} />
    <Toon {...BOSS} body="ArmsCrossed" face="Serious" x={850} y={1500} h={760} crop anim="idle" flip />
    <Toon {...BRAD} body="Shirt" face="Hectic" faces={[[0.6, "ConcernedFear"]]} x={360} y={1520} h={900} crop anim="sob" />
    <Particles kind="tears" x={330} y={930} count={34} spread={0.8} />
    <Particles kind="steam" x={330} y={700} count={8} />
    <MeetingTable />
    <Pop at={0.4} x={540} y={270} wobble={5}><Comic size={110} color="#5ec8ff">WAAAH!</Comic></Pop>
  </>
);

const Scene6 = () => (
  <>
    <Backdrop c1="#ff8a80" c2="#ff5252" floor="#fff3e0" floorY={1500} spin={2} />
    <Door x={680} y={860} text="HR" />
    <Toon {...HR} body="PointingFingerWB" face="Serious" talkFace="Explaining" talk={[[0.1, 1.5]]} x={760} y={1700} h={1080} anim="idle" flip enter={0} />
    <Toon {...ME} body="CrossedArmsWB" face="Blank" faces={[[1.0, "Tired"]]} x={300} y={1720} h={1040} anim="idle" />
    <Pop at={0.45} x={560} y={400} rot={-3} wobble={2}>
      <Bubble w={720} h={260} tail="right">
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div style={{ position: "relative", width: 150, height: 150 }}>
            <div style={{ position: "absolute", left: 0, top: 0, scale: "0.55", transformOrigin: "0 0" }}><Chili size={260} evil={false} /></div>
            <svg width={150} height={150} style={{ position: "absolute", left: 0, top: 0 }}>
              <circle cx="75" cy="75" r="62" fill="none" stroke="#d50000" strokeWidth="14" />
              <line x1="32" y1="32" x2="118" y2="118" stroke="#d50000" strokeWidth="14" />
            </svg>
          </div>
          <Comic size={70} color={INK} stroke={0} style={{ textShadow: "none", whiteSpace: "normal", textAlign: "left", width: 440 }}>NO FOOD WEAPONS!</Comic>
        </div>
      </Bubble>
    </Pop>
  </>
);

const Scene7 = () => (
  <>
    <Backdrop c1="#80deea" c2="#4dd0e1" floor="#ffe0b2" floorY={1480} spin={2} />
    <Toon {...BRAD} body="ShirtPantsWB" face="Tired" x={400} y={1660} h={1060} anim="idle" enter={0} />
    <Pop at={0.25} x={760} y={1300} rot={8} wobble={4}>
      <Lunchbox w={380} color="#42a5f5" label={<Comic size={64} color="#fff" stroke={10}>MINE :(</Comic>} />
    </Pop>
  </>
);

const Scene8 = () => (
  <>
    <Backdrop c1="#ffd54f" c2="#ffca28" spin={20} />
    <Toon {...ME} body="CrossedArmsWB" face="Smile" faces={[[0.25, "SmileBig"]]} talkFace="SmileTeeth" talk={[[0, 0.45]]} x={540} y={1760} h={1120} anim="idle" anims={[[0.5, "jump"], [1.7, "idle"]]} />
    <Pop at={0.15} x={540} y={400} rot={-6} damping={6}><Stamp text="WORTH IT." /></Pop>
    <Particles kind="confetti" x={540} y={700} from={0.15} count={60} />
  </>
);

const SCENES = [Scene1, Scene2, Scene3, Scene4, Scene5, Scene6, Scene7, Scene8];

// Wort-für-Wort-Untertitel, maximal 3 Wörter pro Block
type W = { s: number; e: number; w: string };
const groups = (() => {
  const out: W[][] = [];
  let cur: W[] = [];
  for (const w of tl.words as W[]) {
    cur.push(w);
    if (cur.length >= 3 || /[.,:!?]$/.test(w.w)) { out.push(cur); cur = []; }
  }
  if (cur.length) out.push(cur);
  return out;
})();
const HOT = /lunch|spicy|ghost|pepper|curry|cried|weaponize|worth|hr|anyway|stealing/i;

const Captions = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const gi = groups.findIndex((g, i) => t >= g[0].s && t < (groups[i + 1]?.[0].s ?? g[g.length - 1].e + 0.4));
  if (gi < 0) return null;
  const g = groups[gi];
  const pop = spring({ frame: f - Math.round(g[0].s * fps), fps, config: { damping: 10, stiffness: 300 } });
  return (
    <div style={{ position: "absolute", left: 40, right: 40, top: 1430, display: "flex", justifyContent: "center", flexWrap: "wrap", gap: "0 26px", scale: `${interpolate(pop, [0, 1], [0.6, 1])}` }}>
      {g.map((w, i) => {
        const on = t >= w.s;
        const clean = w.w.replace(/[.,:!?]/g, "").toUpperCase();
        return (
          <Comic key={i} size={118} stroke={18} color={HOT.test(clean) ? "#ffea00" : "#fff"}
            style={{ opacity: on ? 1 : 0.0, translate: on ? "0 0" : "0 20px", textShadow: `0 9px 0 ${INK}` }}>
            {clean}
          </Comic>
        );
      })}
    </div>
  );
};

const TopBar = () => {
  const f = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  return (
    <>
      <div style={{ position: "absolute", left: 60, top: 110, display: "flex", alignItems: "center", gap: 18, padding: "14px 30px 10px", background: "#fff", border: `8px solid ${INK}`, borderRadius: 60, boxShadow: "8px 10px 0 rgba(0,0,0,0.25)", rotate: "-2deg" }}>
        <div style={{ width: 46, height: 46, borderRadius: "50%", background: "#ff4500", border: `6px solid ${INK}` }} />
        <span style={{ fontFamily: "Luckiest", fontSize: 48, color: INK, letterSpacing: 1 }}>r/pettyrevenge</span>
      </div>
      <div style={{ position: "absolute", left: 60, right: 60, top: 70, height: 18, background: "rgba(0,0,0,0.25)", borderRadius: 9 }}>
        <div style={{ width: `${(f / durationInFrames) * 100}%`, height: "100%", background: "#fff", borderRadius: 9 }} />
      </div>
    </>
  );
};

// Kurzer weißer Wisch auf jedem Schnitt
const CutFlash = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let o = 0;
  for (const c of CUTS.slice(1)) {
    const k = f - Math.round(c * fps);
    if (k >= 0 && k < 4) o = Math.max(o, 1 - k / 4);
  }
  return o > 0 ? <AbsoluteFill style={{ background: "#fff", opacity: o * 0.7 }} /> : null;
};

const SFX: [number, string, number][] = [
  [0.0, "whoosh", 0.6], [1.15, "pop", 0.7], [1.25, "boing", 0.5],
  [2.2, "whoosh", 0.5], [2.2 + 0.85, "slap", 0.9],
  [4.6, "pop", 0.6], [4.8, "pop", 0.6], [5.15, "boing", 0.5],
  [6.13, "boom", 1.0], [6.15, "sizzle", 0.5], [6.13 + 0.95, "scratch", 0.6],
  [7.75, "whoosh", 0.5], [7.9, "wahwah", 0.6],
  [9.33, "whoosh", 0.5], [9.33 + 0.45, "pop", 0.7],
  [11.22, "whoosh", 0.4], [11.22 + 0.25, "pop", 0.5], [11.6, "wahwah", 0.25],
  [12.55, "whoosh", 0.5], [12.7, "slap", 0.8], [12.72, "tada", 0.7], [12.9, "ding", 0.5],
];

export const Story: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {SCENES.map((S, i) => {
        const from = Math.round(CUTS[i] * fps);
        const to = Math.round((CUTS[i + 1] ?? TOTAL) * fps);
        return (
          <Sequence key={i} from={from} durationInFrames={to - from} name={`Szene ${i + 1}`}>
            <S />
          </Sequence>
        );
      })}
      <CutFlash />
      <TopBar />
      <Captions />
      <Audio src={staticFile("voice.wav")} />
      <Audio src={staticFile("music.wav")} volume={0.16} />
      {SFX.map(([t, n, v], i) => (
        <Sequence key={`s${i}`} from={Math.round(t * fps)} layout="none" name={`SFX ${n}`}>
          <Audio src={staticFile(`sfx_${n}.wav`)} volume={v * 0.55} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
