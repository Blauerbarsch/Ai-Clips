// Frühere Zeiten für alle Stile: Dorf mit Strohdächern und Markt. Gezeichnet mit dem „Pinsel“ des Stils (furniture.tsx).
import React from "react";
import { at, Brush, circle, g, Props } from "./furniture";
import { Pt, shade } from "./puppet";
import { isSpace, SetOptions, spaceSet } from "./space";

export const PAST = ["village", "market"];
/** Orte, die alle Stile gemeinsam haben: Weltraum und frühere Zeiten */
export const isShared = (kind?: string) => isSpace(kind) || (!!kind && PAST.includes(kind));
export const isOpenAir = (kind?: string) => ["outside", "planet", "space", ...PAST].includes(kind ?? "");

const seq = <T,>(n: number, f: (i: number) => T) => Array.from({ length: n }, (_, i) => f(i));
const SKIES: Record<string, string> = { blue: "#a9dcf2", yellow: "#fbe3a4", green: "#bfe8cf", red: "#f3b49c", purple: "#cfc0ee", pink: "#f6c6d4", teal: "#a6e0dc", orange: "#fbcf9b", night: "#27306b", gray: "#c9d1da" };

const hut = (b: Brush, lit: Brush, t: number, night: boolean, wall = "#efe2c4") => g(
  ...seq(3, (i) => { const u = (t * 0.22 + i / 3) % 1; return b.ell(96 + Math.sin(u * 5 + i) * 16, -500 - u * 190, 20 + u * 26, 16 + u * 18, night ? "#5a639c" : "#f1f3f5"); }),
  b.rect(70, -500, 52, 130, "#8d8d92"), b.rect(-190, -270, 380, 270, wall),
  ...([[[-190, -262], [-190, 0]], [[190, -262], [190, 0]], [[-62, -262], [-62, 0]], [[74, -262], [74, 0]], [[74, -250], [186, -20]], [[-186, -20], [-66, -250]]] as Pt[][]).map((p) => b.line(p, "#6b4630", 16)),
  b.poly([[-46, 0], [-46, -170], [6, -204], [58, -170], [58, 0]], "#8a5a3a"), b.ell(38, -86, 8, 8, "#2f2320"), lit.rect(104, -216, 60, 62, night ? "#ffd15a" : "#7a6a58", 6),
  b.poly([[-262, -214], [-120, -470], [120, -470], [262, -214], [196, -238], [130, -208], [60, -240], [-10, -208], [-80, -240], [-150, -208], [-206, -238]], "#d9b25c"),
  ...seq(5, (i) => b.line([[-150 + i * 70, -430 + (i % 2) * 34], [-172 + i * 76, -330 + (i % 2) * 30]], "#a97f35", 9)));

const castle = (b: Brush, c: string) => g(b.rect(-150, -170, 300, 170, c), ...[-150, 150].map((x) => g(b.rect(x - 46, -270, 92, 270, c), ...[-1, 0, 1].map((i) => b.rect(x - 14 + i * 32, -298, 28, 32, c)))),
  ...seq(4, (i) => b.rect(-88 + i * 50, -196, 28, 30, c)), b.poly([[-34, 0], [-34, -70], [0, -100], [34, -70], [34, 0]], shade(c, -0.4)));

const barrel = (b: Brush) => g(b.poly([[-60, 0], [-76, -80], [-60, -160], [60, -160], [76, -80], [60, 0]], "#a8693f"), b.line([[-70, -40], [70, -40]], "#4a4a55", 12), b.line([[-70, -120], [70, -120]], "#4a4a55", 12), b.ell(0, -160, 60, 16, "#c98d56"));
const pot = (b: Brush, c: string) => g(b.poly([[-34, 0], [-62, -60], [-44, -116], [-28, -128], [-34, -150], [34, -150], [28, -128], [44, -116], [62, -60], [34, 0]], c), b.line([[-48, -78], [48, -78]], shade(c, -0.3), 9));
const fence = (b: Brush, w: number) => g(b.line([[-w / 2, -92], [w / 2, -92]], "#8a5a3a", 18), b.line([[-w / 2, -40], [w / 2, -40]], "#8a5a3a", 18), ...seq(Math.round(w / 90) + 1, (i) => b.rect(-w / 2 - 12 + i * 90, -140, 26, 150, "#a8693f")));
const stall = (b: Brush) => g(...[-1, 1].map((s) => b.rect(s * 290 - 14, -620, 28, 620, "#8a5a3a")), b.rect(-320, -250, 640, 250, "#a8693f"), ...[-160, 0, 160].map((x) => b.line([[x, -214], [x, -8]], "#6b4630", 9)), b.rect(-346, -282, 692, 42, "#d29a5f", 8),
  ...seq(8, (i) => b.poly([[-300 + i * 75, -760], [-225 + i * 75, -760], [-260 + i * 87 + 0, -600], [-304 + i * 87, -566], [-348 + i * 87, -600]], i % 2 ? "#fbf3e0" : "#d9534a")),
  b.ell(-226, -316, 78, 38, "#f2c14e"), b.poly([[-226, -316], [-150, -338], [-148, -300]], "#fff0b8"), ...[[-96, 0], [-46, 0], [-70, -40]].map(([x, y]) => b.ell(x, -306 + y, 27, 27, "#d9534a")), at(60, -282, pot(b, "#c96f4a"), 0.8), at(166, -282, pot(b, "#8f9fb5"), 0.95), b.ell(262, -302, 46, 24, "#c98d56"));

export const pastSet = (b: Brush, lit: Brush, kind: string, { SW, floor: F, t, bg }: SetOptions): React.ReactElement => {
  const cx = SW / 2, wide = SW > 1400, night = bg === "night", sky = SKIES[bg] ?? SKIES.blue, hill = night ? "#33527a" : "#9bcf7d", grass = night ? "#3b6a5b" : "#7dbb5e", far = Math.min(cx - 170, 900);
  const back = g(lit.rect(-30, -30, SW + 60, F + 60, sky), lit.ell(cx + 330, 380, 84, 84, night ? "#f6f3dc" : "#ffe14d"),
    ...(night ? seq(26, (i) => lit.ell((i * 397) % SW, 200 + ((i * 263) % 500), 5, 5, "#ffffff")) : seq(3, (i) => at(((t * (12 + i * 5) + i * 640 + 160) % (SW + 500)) - 250, 340 + i * 130, Props.cloud(b), 0.9 - i * 0.15))),
    b.poly([[-40, F + 20], [-40, F - 210], [SW * 0.2, F - 330], [SW * 0.45, F - 230], [SW * 0.7, F - 350], [SW + 40, F - 220], [SW + 40, F + 20]], hill), at(cx - 30, F - 250, castle(b, night ? "#56619a" : "#a9b0bb"), 0.85),
    b.poly([[-40, F], [SW * 0.3, F - 26], [SW * 0.65, F + 4], [SW + 40, F - 22], [SW + 40, 1990], [-40, 1990]], grass));
  if (kind === "market") return g(back, at(cx - 430, F + 6, hut(b, lit, t, night), 0.8), at(cx + 440, F + 6, hut(b, lit, t + 1, night, "#e3cfa9"), 0.8), b.poly(circle(cx, F + 380, SW * 0.62, 260, 26), night ? "#6d5f63" : "#d8b98a"),
    at(cx, F + 70, stall(b), 1.05), at(cx - 440, F + 110, barrel(b), 1.05), at(cx + 440, F + 110, pot(b, "#c96f4a"), 1.3), wide && at(cx - far, F + 60, stall(b)), wide && at(cx + far, F + 60, stall(b)));
  return g(back, b.poly([[cx - 60, F - 10], [cx + 70, F - 10], [cx + 160, F + 220], [cx + 420, 1990], [cx - 420, 1990], [cx - 90, F + 220]], night ? "#6d5f63" : "#d8b98a"),
    at(cx - 350, F + 40, hut(b, lit, t, night), 1.12), at(cx + 360, F + 40, hut(b, lit, t + 1.4, night, "#e3cfa9"), 1.05), at(cx + 70, F + 10, Props.tree(b, t), 0.62),
    wide && at(cx - far, F + 40, hut(b, lit, t + 2, night, "#e3cfa9"), 1.1), wide && at(cx + far, F + 40, Props.tree(b, t), 1.4), at(cx - 480, F + 170, fence(b, 260)), at(cx + 480, F + 170, fence(b, 260)));
};

export const sharedSet = (b: Brush, lit: Brush, kind: string, o: SetOptions) => (isSpace(kind) ? spaceSet : pastSet)(b, lit, kind, o);
