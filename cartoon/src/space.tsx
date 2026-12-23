// Weltraum für alle Stile: Kulissen, Alien-Arten, Roboter, Raumanzug. Gezeichnet mit dem „Pinsel“ des Stils (furniture.tsx).
// Eigene Entwürfe, keine Vorbilder aus Filmen oder Serien.
import React from "react";
import { random } from "remotion";
import { at, Brush, circle, g, star } from "./furniture";
import { Pt, shade } from "./puppet";

export const SPACE = ["bridge", "corridor", "engine", "planet", "space", "station"];
export const isSpace = (kind?: string) => !!kind && SPACE.includes(kind);
/** Draußen im All und auf fremden Planeten tragen alle außer Robotern einen Glashelm. */
export const needsDome = (kind: string | undefined, species?: string) => (kind === "space" || kind === "planet") && species !== "robot";

const seq = <T,>(n: number, f: (i: number) => T) => Array.from({ length: n }, (_, i) => f(i));
const HULL: Record<string, string> = { blue: "#5b82ad", yellow: "#b89a55", green: "#5a9a86", red: "#a8565a", purple: "#7a6cab", pink: "#b07496", teal: "#4f97a3", orange: "#b9805a", night: "#4a5a8c", gray: "#74829a" };
const SKY = "#141a3c";

export type SetOptions = { SW: number; floor: number; t: number; bg: string; label?: string };
/** b = Pinsel des Stils, lit = Pinsel für alles, was leuchtet (Himmel, Lampen, Bildschirme) */
export const spaceSet = (b: Brush, lit: Brush, kind: string, { SW, floor: F, t, bg, label }: SetOptions): React.ReactElement => {
  const cx = SW / 2, c = HULL[bg] ?? HULL.blue, d = shade(c, -0.35), dd = shade(c, -0.6), hi = shade(c, 0.35), wide = SW > 1400;
  const blink = (i: number, r = 1.4) => (Math.sin(t * r * 3 + i * 2.1) > -0.2 ? 1 : 0);
  const stars = (x: number, y: number, w: number, h: number, n: number, seed: string) => g(...seq(n, (i) => {
    const s = 3 + random(`${seed}s${i}`) * 5 + Math.sin(t * 2 + i) * 1.2, px = x + random(`${seed}x${i}`) * w, py = y + random(`${seed}y${i}`) * h;
    return <polygon key={i} points={star(px, py, s * 1.9, s * 0.6, 4).map((p) => p.join(",")).join(" ")} fill="#fff" />;
  }));
  const ringed = (x: number, y: number, r: number, col: string, ring: string) => g(lit.ell(x, y, r, r, col), lit.poly([[x - r * 0.98, y - r * 0.2], [x + r * 0.9, y - r * 0.44], [x + r * 0.97, y - r * 0.2], [x - r * 0.95, y + r * 0.08]], shade(col, 0.25)),
    lit.line(seq(19, (i): Pt => { const a = Math.PI * (0.02 + (i / 18) * 0.96); return [x + Math.cos(a) * r * 1.75, y + Math.sin(a) * r * 0.42 - Math.cos(a) * r * 0.3]; }), ring, 20));
  const shipFar = (x: number, y: number, s: number, col = "#e8edf4") => at(x, y, g(b.poly([[-120, 10], [-70, -34], [60, -34], [130, 6], [60, 34], [-80, 34]], col), b.poly([[-60, -34], [-104, -84], [-20, -34]], "#e5574b"), lit.ell(50, -4, 20, 14, "#7fd4ff"), lit.poly([[-120, -10], [-176 - Math.sin(t * 22) * 12, 6], [-120, 24]], "#ffd15a")), s);
  const console_ = (x: number, s: number, i: number) => at(x, F + 14, g(b.poly([[-190, -190], [190, -190], [230, -120], [230, 0], [-230, 0], [-230, -120]], d), b.poly([[-176, -176], [176, -176], [206, -126], [-206, -126]], dd),
    ...seq(6, (k) => lit.ell(-150 + k * 60, -152, 14, 10, blink(k + i) ? ["#ff5a5f", "#ffd15a", "#58e08a"][k % 3] : "#3a3f55")),
    b.rect(-120, -330, 240, 130, dd, 14), lit.rect(-104, -316, 208, 100, "#54d6e8", 6), lit.line(seq(8, (k): Pt => [-88 + k * 25, -266 + Math.sin(t * 5 + k * 1.1 + i) * 26]), "#ffffff", 8)), s);
  const panels = g(b.rect(-30, -30, SW + 60, F + 30, c), ...seq(Math.ceil(SW / 270) + 1, (i) => b.line([[((cx % 270) + i * 270) - 270 / 2, 0], [((cx % 270) + i * 270) - 270 / 2, F]], d, 8)), b.rect(-30, F - 120, SW + 60, 34, d));
  const deck = (col = dd) => g(b.rect(-30, F, SW + 60, 1980 - F, col), ...seq(9, (i) => <line key={i} x1={cx + (i - 4) * 150} y1={F + 8} x2={cx + (i - 4) * 400} y2={1930} stroke={shade(col, -0.35)} strokeWidth={7} />), <line x1={0} x2={SW} y1={F + 150} y2={F + 150} stroke={shade(col, -0.35)} strokeWidth={7} />);
  const lamp = (x: number, y: number, w: number) => lit.rect(x - w / 2, y, w, 24, "#fff3c9", 12);
  switch (kind) {
    case "bridge": {   // Kommandobrücke mit großem Fenster
      const w = Math.min(SW - 120, 1500), l = cx - w / 2, r = cx + w / 2, T = 290, B = F - 330;
      return g(panels, b.poly([[l + 40, T - 44], [r - 40, T - 44], [r + 34, B + 40], [l - 34, B + 40]], hi), lit.poly([[l + 70, T], [r - 70, T], [r, B], [l, B]], SKY), stars(l + 80, T + 20, w - 160, B - T - 40, Math.round(w / 26), "br"),
        ringed(cx + 250, T + 250, 120, "#e98a6b", "#ffd9a0"), shipFar(l + 160 + ((t * 40) % 260), T + 130, 0.6),
        ...[-1, 1].map((s) => b.line([[cx + s * w * 0.17, T], [cx + s * w * 0.2, B]], hi, 24)), lamp(cx, 236, 420), b.rect(l - 50, B + 34, w + 100, 44, d, 10),
        deck(), console_(cx - 390, 0.95, 0), console_(cx + 390, 0.95, 3), wide && console_(cx - 860, 1, 5), wide && console_(cx + 860, 1, 8));
    }
    case "corridor": {   // Gang mit sechseckigen Rahmen, hinten eine Schleuse
      const hex = (k: number): Pt[] => { const w = 620 * k * (wide ? 1.6 : 1), h = 760 * k, y = F - 420 * k; return [[cx - w * 0.6, y - h * 0.62], [cx + w * 0.6, y - h * 0.62], [cx + w, y], [cx + w * 0.72, F + 20 + 160 * (k - 0.42)], [cx - w * 0.72, F + 20 + 160 * (k - 0.42)], [cx - w, y]]; };
      return g(panels, deck(), ...[1.25, 0.98, 0.74, 0.55].map((k, i) => g(b.poly(hex(k), [hi, d, c, dd][i]), lit.line([hex(k)[0], hex(k)[1]].map(([x, y], j): Pt => [x + (j ? -50 : 50) * k, y + 26 * k]), blink(i, 1) ? "#8ff0ff" : "#3a6f86", 14))),
        b.poly(hex(0.42), "#d9a441"), b.line([[cx, F - 610], [cx, F + 14]], "#6d4a1c", 12), b.ell(cx, F - 420, 78, 78, "#6d4a1c"), lit.ell(cx, F - 420, 54, 54, "#fff3c9"),
        b.rect(cx - 120, F - 760, 240, 96, "#1d2238", 14), lit.text(cx, F - 688, 70, (label || "DECK 9").slice(0, 7).toUpperCase(), "#ff8a5c"));
    }
    case "engine": {   // Maschinenraum: Reaktor mit laufenden Ringen, Rohre, Warnstreifen
      const glow = ["#5ff0ff", "#a6fff2"][Math.floor(t * 6) % 2];
      return g(panels, deck(), ...[-1, 1].flatMap((s) => [b.rect(cx + s * 470 - 40, -30, 80, F + 40, "#c96f4a"), b.rect(cx + s * 360 - 28, -30, 56, F - 300, "#8a94a8"), b.rect(cx + (s > 0 ? 300 : -470), F - 360, 170, 54, "#8a94a8", 20), b.ell(cx + s * 470, 620, 62, 62, "#f4f6f8"), b.line([[cx + s * 470, 620], [cx + s * 470 + Math.sin(t * 3 + s) * 36, 620 - Math.cos(t * 3 + s) * 36]], "#e5392f", 10)]),
        b.rect(cx - 210, 210, 420, 130, d, 20), b.rect(cx - 210, F - 150, 420, 170, d, 20), lit.rect(cx - 140, 330, 280, F - 470, "#1f5c86", 30),
        ...seq(6, (i) => { const h = F - 520, y = 360 + ((t * 180 + (i * h) / 6) % h); return lit.ell(cx, y, 116, 26, glow); }), lit.rect(cx - 34, 350, 68, F - 510, "#eaffff", 30),
        ...[-1, 1].map((s) => b.rect(cx + s * 172 - 24, 330, 48, F - 470, hi, 10)), ...seq(7, (i) => b.poly([[cx - 200 + i * 58, F - 60], [cx - 172 + i * 58, F - 60], [cx - 192 + i * 58, F - 14], [cx - 220 + i * 58, F - 14]], "#ffd15a")),
        wide && console_(cx - 800, 1, 1), wide && console_(cx + 800, 1, 4));
    }
    case "planet": {   // fremder Planet mit Ringplanet am Himmel, Felsen, Leuchtpilzen und gelandetem Schiff
      const night = bg === "night", sky = night ? "#2b2560" : shade(c, 0.18), soil = shade(c, -0.18);
      const shroom = (x: number, s: number, col: string) => at(x, F + 30, g(b.poly([[-20, 0], [-13, -170], [13, -170], [20, 0]], "#f1e6d2"), lit.poly([[-100, -160], [-70, -236], [0, -262], [70, -236], [100, -160]], col), lit.ell(-36, -200, 14, 11, "#ffffff"), lit.ell(30, -222, 17, 12, "#ffffff")), s);
      return g(lit.rect(-30, -30, SW + 60, F + 60, sky), night && stars(0, 200, SW, 560, 40, "pl"), ringed(cx + 250, 470, 150, "#ffb36b", "#fff0cf"), lit.ell(cx - 330, 360, 54, 54, "#fdf3da"),
        b.poly([[-40, F], [SW * 0.06, F - 260], [SW * 0.17, F - 160], [SW * 0.3, F - 440], [SW * 0.42, F - 200], [SW * 0.58, F - 330], [SW * 0.74, F - 150], [SW * 0.88, F - 390], [SW + 40, F - 180], [SW + 40, F + 20], [-40, F + 20]], shade(c, -0.08)),
        at(cx + 60, F - 10, g(b.line([[-110, -70], [-150, 20]], "#8a94a8", 16), b.line([[110, -70], [150, 20]], "#8a94a8", 16), b.ell(0, -110, 210, 62, "#dfe6ee"), lit.poly([[-90, -150], [-60, -216], [60, -216], [90, -150]], "#8ff0ff"), ...seq(5, (i) => lit.ell(-140 + i * 70, -98, 13, 11, blink(i, 2) ? "#ffd15a" : "#e5574b"))), 0.85),
        b.poly([[-40, F], [SW * 0.25, F - 14], [SW * 0.6, F + 10], [SW + 40, F - 8], [SW + 40, 1990], [-40, 1990]], soil), ...[[-300, 210, 120], [260, 330, 170], [-120, 520, 210]].map(([x, y, r]) => b.ell(cx + x, F + y, r, r * 0.26, shade(soil, -0.3))),
        shroom(cx - 440, 1.25, "#ff6fa8"), shroom(cx - 340, 0.8, "#9b7bff"), shroom(cx + 460, 1.05, "#5ff0c8"), wide && shroom(cx - 860, 1.7, "#5ff0c8"), wide && shroom(cx + 830, 1.8, "#ff6fa8"));
    }
    case "space": {   // draußen: Figuren stehen auf einem Asteroiden, dahinter Schiff und Planet
      return g(lit.rect(-30, -30, SW + 60, 1990, SKY), stars(0, 190, SW, F - 260, Math.round(SW / 14), "sp"), lit.ell(cx - 250, F + 10, 430, 430, "#4aa3df"), lit.poly([[cx - 560, F - 190], [cx - 500, F - 290], [cx - 400, F - 350], [cx - 300, F - 330], [cx - 330, F - 270], [cx - 250, F - 240], [cx - 290, F - 170], [cx - 400, F - 180], [cx - 440, F - 110]], "#58b868"), lit.poly([[cx - 190, F - 130], [cx - 130, F - 210], [cx - 40, F - 220], [cx + 40, F - 150], [cx + 70, F - 60], [cx - 10, F - 70], [cx - 60, F + 10], [cx - 130, F - 50]], "#58b868"),
        shipFar(cx + 210 + Math.sin(t * 0.7) * 26, 520 + Math.sin(t * 1.1) * 16, 1.9), ...[[-380, 420, 60], [430, 850, 74], [-60, 330, 34]].map(([x, y, r], i) => b.poly(circle(cx + x + Math.sin(t * 0.5 + i) * 18, y, r, r * 0.86, 8, t * 0.3 + i), "#8f8694")), wide && ringed(cx + 780, 560, 170, "#c07be8", "#ffd9a0"),
        b.poly([[-40, F + 30], [SW * 0.14, F - 20], [SW * 0.36, F + 12], [SW * 0.6, F - 26], [SW * 0.84, F + 8], [SW + 40, F - 20], [SW + 40, 1990], [-40, 1990]], "#a59bab"), ...[[-330, 170, 110], [210, 250, 160], [-60, 470, 220]].map(([x, y, r]) => b.ell(cx + x, F + y, r, r * 0.26, "#7d7487")));
    }
    case "station": {   // Raumstation: Halle mit rundem Fenster, angedocktem Schiff, Leuchtschild und Kiosk
      const R = Math.min(400, SW * 0.38);
      return g(panels, deck(shade(c, -0.5)), b.ell(cx, 640, R + 50, R + 50, hi), lit.ell(cx, 640, R, R, SKY), stars(cx - R * 0.65, 640 - R * 0.65, R * 1.3, R * 1.3, 26, "st"), shipFar(cx + 30, 690 + Math.sin(t) * 8, 1.7), lit.ell(cx - 180, 480, 60, 60, "#ffb36b"),
        b.rect(cx - 400, F - 330, 44, 344, d), b.rect(cx + 356, F - 330, 44, 344, d), ...[-1, 1].map((s) => g(b.poly([[cx + s * 490 - 80, 300], [cx + s * 490 + 80, 300], [cx + s * 490 + 80, 640], [cx + s * 490, 690], [cx + s * 490 - 80, 640]], s < 0 ? "#e5574b" : "#ffd15a"), b.poly(star(cx + s * 490, 460, 50, 22, 5), "#ffffff"))),
        b.rect(cx - 170, 236, 340, 100, "#1d2238", 18), lit.text(cx, 312, 74, (label || "DOCK 7").slice(0, 7).toUpperCase(), blink(1, 0.7) ? "#8ff0ff" : "#4f8fb0"),
        at(cx + 400, F + 16, g(b.rect(-130, -230, 260, 230, "#c96f4a", 10), b.rect(-160, -262, 320, 44, "#f4f6f8", 10), ...seq(4, (i) => b.poly([[-160 + i * 80, -430], [-80 + i * 80, -430], [-80 + i * 80, -360], [-120 + i * 80, -336], [-160 + i * 80, -360]], i % 2 ? "#ffffff" : "#e5574b")), b.line([[-140, -360], [-140, -250]], "#8a94a8", 14), b.line([[140, -360], [140, -250]], "#8a94a8", 14), lit.ell(-60, -300, 34, 34, "#58e08a"), lit.ell(50, -300, 34, 34, "#ff6fa8")), 0.95),
        wide && console_(cx - 830, 1.1, 2), wide && console_(cx + 860, 1.1, 6));
    }
  }
  return g();
};

/* ---- Arten ---- */
export const SPECIES_SKIN: Record<string, string> = { alien_green: "#8fd66b", alien_squid: "#b58be8", alien_lizard: "#3fbfa5", alien_horned: "#ffa256", robot: "#b8c4d0" };
export const isAlien = (sp?: string) => !!sp && sp in SPECIES_SKIN;   // alles, was keinen Menschenkopf hat, auch Roboter

/** Fühler, Tentakel, Kämme, Hörner: Kopfmitte = (0,0), Kopfradius = 100. back liegt hinter dem Kopf, sonst davor. */
export const crest = (b: Brush, sp: string | undefined, t: number, back: boolean): React.ReactElement | null => {
  const c = SPECIES_SKIN[sp ?? ""], d = c && shade(c, -0.25), s = Math.sin(t * 3) * 9;
  if (!c) return null;
  switch (sp) {
    case "alien_green": return back ? g(...[-1, 1].map((q) => g(b.line([[q * 40, -80], [q * 58 + s * 0.5, -140], [q * 82 + s, -178]], c, 16), b.ell(q * 84 + s, -190, 25, 25, "#ffe14d")))) : g(b.ell(-66, -58, 10, 8, d), b.ell(-48, -76, 7, 6, d), b.ell(70, -54, 9, 7, d));
    case "alien_squid": return back ? g(...[-92, -56, -18, 20, 58, 94].map((x, i) => { const w = Math.sin(t * 3.4 + i * 1.3) * 13; return b.line([[x * 0.8, 50], [x * 1.12 + w * 0.4, 110], [x * 1.25 + w, 168]], i % 2 ? d : c, 30); }), b.poly([[-94, -20], [-84, -120], [-40, -172], [0, -184], [40, -172], [84, -120], [94, -20]], c)) : g(b.ell(-38, -116, 17, 13, d), b.ell(10, -142, 12, 10, d), b.ell(46, -104, 14, 11, d));
    case "alien_lizard": return back ? g(...[-64, -34, 0, 34, 64].map((x, i) => b.poly([[x - 24, -72 - (2 - Math.abs(i - 2)) * 10], [x * 1.35 + s * 0.4, -156 - (2 - Math.abs(i - 2)) * 20], [x + 24, -72 - (2 - Math.abs(i - 2)) * 10]], "#ff7a5c")), ...[-1, 1].map((q) => b.poly([[q * 84, -40], [q * 168, -62 + s], [q * 146, -8 + s], [q * 164, 34 + s], [q * 82, 36]], "#ff7a5c"))) : g(b.ell(-9, 20, 5, 7, "#1d4a42"), b.ell(9, 20, 5, 7, "#1d4a42"));
    case "alien_horned": { const lid = (t + 0.7) % 3.1 < 0.14; return back ? g(...[-1, 1].map((q) => b.poly([[q * 40, -78], [q * 88, -52], [q * 134, -120], [q * 122, -176], [q * 98, -128]], "#fff0cf"))) : g(b.ell(0, -82, 23, lid ? 4 : 21, "#ffffff"), !lid && b.ell(Math.sin(t * 1.3) * 6, -80, 10, 11, "#2b2430")); }
    case "robot": return back ? g(b.line([[0, -90], [0, -150]], "#8a94a8", 16), b.ell(0, -162, 24, 24, Math.sin(t * 6) > 0 ? "#ff5a5f" : "#a8343a"), ...[-1, 1].map((q) => b.rect(q * 114 - 20, -40, 40, 72, "#8a94a8", 10))) : g(...[[-82, -78], [82, -78], [-82, 78], [82, 78]].map(([x, y]) => b.ell(x, y, 7, 7, "#6f7d8c")));
  }
  return null;
};
/** Glashelm über Kopf (Radius 100) */
export const Dome: React.FC<{ ink?: string; r?: number; w?: number }> = ({ ink = "#1b1b1b", r = 168, w = 9 }) => (
  <g><circle cy={-14} r={r} fill="#bfeaff" fillOpacity={0.2} stroke={ink} strokeWidth={w} /><path d={`M${-r * 0.72} ${-r * 0.3} Q ${-r * 0.62} ${-r * 0.78} ${-r * 0.16} ${-r * 0.88}`} fill="none" stroke="#fff" strokeWidth={w * 1.6} strokeLinecap="round" opacity={0.85} /><path d={`M${r * 0.7} ${r * 0.28} q ${-r * 0.06} ${r * 0.18} ${-r * 0.2} ${r * 0.3}`} fill="none" stroke="#fff" strokeWidth={w} strokeLinecap="round" opacity={0.6} /></g>
);
/** Halsring des Raumanzugs, Mitte = (0,0), Breite w */
export const suitCollar = (b: Brush, w: number, color = "#cfd8e2") => { const arc = seq(9, (i): Pt => { const a = Math.PI * (i / 8); return [-Math.cos(a) * w / 2, Math.sin(a) * w * 0.17]; }); return b.line(arc, color, w * 0.15); };
/** Brustteil des Raumanzugs, Mitte = (0,0), etwa 110 breit */
export const suitPanel = (b: Brush, color: string, t: number) => g(b.rect(-54, -36, 108, 72, "#cfd8e2", 12), b.ell(-28, -10, 12, 12, color), b.ell(6, -10, 9, 9, Math.sin(t * 5) > 0 ? "#58e08a" : "#2f7d50"), b.rect(-36, 10, 72, 13, "#4a5560", 4), b.rect(24, -20, 16, 20, "#e5574b", 4));
export const SUIT = "#f1f4f8";
