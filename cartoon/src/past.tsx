// Frühere Zeiten und Natur für alle Stile: Dorf, Markt, Wikingerdorf am Fjord, Schiff auf dem Meer, Steinbruch, Wald, Berge. Gezeichnet mit dem „Pinsel“ des Stils (furniture.tsx).
import React from "react";
import { at, Brush, circle, g, Props } from "./furniture";
import { Pt, shade } from "./puppet";
import { isSpace, SetOptions, spaceSet } from "./space";

export const PAST = ["village", "market", "fjord", "sea", "quarry", "forest", "mountains"];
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

const peak = (b: Brush, x: number, y: number, w: number, h: number, c: string, snow = "#f7fafc") => g(b.poly([[x - w / 2, y], [x - w * 0.26, y - h * 0.5], [x - w * 0.16, y - h * 0.6], [x, y - h], [x + w * 0.14, y - h * 0.7], [x + w * 0.3, y - h * 0.44], [x + w / 2, y]], c),
  b.poly([[x, y - h], [x + w * 0.14, y - h * 0.7], [x + w * 0.05, y - h * 0.64], [x, y - h * 0.72], [x - w * 0.06, y - h * 0.62], [x - w * 0.112, y - h * 0.72]], snow));
const pine = (b: Brush, t: number, c = "#3f8f5a") => { const s = Math.sin(t * 1.2) * 5; return g(b.rect(-18, -90, 36, 90, "#7a5136"), ...[0, 1, 2].map((i) => b.poly([[-150 + i * 34, -70 - i * 110], [s * (i + 1) * 0.5, -270 - i * 110], [150 - i * 34, -70 - i * 110]], i % 2 ? shade(c, 0.12) : c))); };
const rock = (b: Brush, c: string) => g(b.poly([[-110, 0], [-96, -70], [-40, -118], [44, -106], [102, -52], [116, 0]], c), b.line([[-34, -90], [-6, -56], [-22, -22]], shade(c, -0.3), 8));
const longhouse = (b: Brush, lit: Brush, t: number, night: boolean) => g(...seq(3, (i) => { const u = (t * 0.2 + i / 3) % 1; return b.ell(Math.sin(u * 5 + i) * 18, -520 - u * 170, 20 + u * 26, 16 + u * 18, night ? "#5a639c" : "#f1f3f5"); }),
  b.rect(-200, -190, 400, 190, "#a8693f"), ...[-150, -100, 100, 150].map((x) => b.line([[x, -180], [x, -8]], "#6b4630", 9)), b.poly([[-60, 0], [-60, -150], [0, -190], [60, -150], [60, 0]], night ? "#ffb84a" : "#4a3020"),
  b.poly([[-280, -96], [-150, -330], [0, -480], [150, -330], [280, -96], [220, -96], [0, -330], [-220, -96]], "#7f9a4e"), b.line([[-70, -404], [44, -560]], "#6b4630", 22), b.line([[70, -404], [-44, -560]], "#6b4630", 22), ...[["#d9534a", -148], ["#e0b14a", 148]].map(([c, x]) => shield(b, x as number, -74, 42, c as string)));
const shield = (b: Brush, x: number, y: number, r: number, c: string) => g(b.ell(x, y, r, r, c), b.line([[x - r * 0.7, y], [x + r * 0.7, y]], "#f7f0dc", r * 0.22), b.line([[x, y - r * 0.7], [x, y + r * 0.7]], "#f7f0dc", r * 0.22), b.ell(x, y, r * 0.28, r * 0.28, "#9aa7b5"));
const sail = (b: Brush, w: number, h: number, t: number) => { const puff = Math.sin(t * 1.1) * 10; return g(...seq(6, (i) => { const x = -w / 2 + (i * w) / 6, e = x + w / 6, low = (v: number) => h + (1 - (v / (w / 2)) ** 2) * (34 + puff); return b.poly([[x, 0], [e, 0], [e, low(e)], [x, low(x)]], i % 2 ? "#fbf3e0" : "#d9534a"); }), b.rect(-w / 2 - 26, -16, w + 52, 24, "#6b4630", 8)); };
const longship = (b: Brush, t: number) => at(0, Math.sin(t * 1.6) * 7, g(b.rect(-9, -400, 18, 340, "#6b4630"), at(0, -390, sail(b, 280, 200, t)), b.poly([[-262, -190], [-232, -200], [-206, -96], [-120, -66], [120, -66], [206, -96], [232, -200], [276, -214], [262, -168], [240, -70], [160, 20], [-160, 20], [-240, -70]], "#a8693f"), ...[-120, -60, 0, 60, 120].map((x, i) => shield(b, x, -58, 30, i % 2 ? "#e0b14a" : "#4a7fb0"))), 1, Math.sin(t * 1.3) * 2);
const waves = (b: Brush, SW: number, y: number, n: number, step: number, t: number, c: string) => g(...seq(n, (r) => g(...seq(Math.ceil(SW / 260) + 1, (i) => { const x = ((i * 260 + r * 120 + t * (18 + r * 8)) % (SW + 260)) - 130, h = y + r * step; return b.line([[x - 52, h], [x - 22, h - 14], [x + 14, h], [x + 46, h - 12]], c, 8); }))));

export const pastSet = (b: Brush, lit: Brush, kind: string, { SW, floor: F, t, bg }: SetOptions): React.ReactElement => {
  const cx = SW / 2, wide = SW > 1400, night = bg === "night", dim = (c: string, k = -0.45) => (night ? shade(c, k) : c), hill = night ? "#33527a" : "#9bcf7d", grass = night ? "#3b6a5b" : "#7dbb5e", path = night ? "#6d5f63" : "#d8b98a", far = Math.min(cx - 170, 900);
  const sky = (c = SKIES[bg] ?? SKIES.blue, sun = 330) => g(lit.rect(-30, -30, SW + 60, F + 60, c), lit.ell(cx + sun, 380, 84, 84, night ? "#f6f3dc" : "#ffe14d"),
    ...(night ? seq(26, (i) => lit.ell((i * 397) % SW, 200 + ((i * 263) % 500), 5, 5, "#ffffff")) : seq(3, (i) => at(((t * (12 + i * 5) + i * 640 + 160) % (SW + 500)) - 250, 340 + i * 130, Props.cloud(b), 0.9 - i * 0.15))));
  const ground = (c: string) => b.poly([[-40, F], [SW * 0.3, F - 26], [SW * 0.65, F + 4], [SW + 40, F - 22], [SW + 40, 1990], [-40, 1990]], c);
  const back = g(sky(), b.poly([[-40, F + 20], [-40, F - 210], [SW * 0.2, F - 330], [SW * 0.45, F - 230], [SW * 0.7, F - 350], [SW + 40, F - 220], [SW + 40, F + 20]], hill), kind === "village" && at(cx - 30, F - 250, castle(b, night ? "#56619a" : "#a9b0bb"), 0.85), ground(grass));
  const pines = (y: number, s: number, n: number, c: string, shift = 0) => g(...seq(n, (i) => at(((i + 0.5) * SW) / n + shift, y + (i % 2) * 24, pine(b, t + i, c), s * (1 + (i % 3) * 0.14))));
  switch (kind) {
    case "market": return g(back, at(cx - 430, F + 6, hut(b, lit, t, night), 0.8), at(cx + 440, F + 6, hut(b, lit, t + 1, night, "#e3cfa9"), 0.8), b.poly(circle(cx, F + 380, SW * 0.62, 260, 26), path),
      at(cx, F + 70, stall(b), 1.05), at(cx - 440, F + 110, barrel(b), 1.05), at(cx + 440, F + 110, pot(b, "#c96f4a"), 1.3), wide && at(cx - far, F + 60, stall(b)), wide && at(cx + far, F + 60, stall(b)));
    case "fjord": return g(sky(undefined, 60), peak(b, cx - 440, F - 150, 860, 560, dim("#7f95ab")), peak(b, cx + 480, F - 150, 900, 640, dim("#6f879f")), wide && peak(b, cx - far - 200, F - 150, 900, 600, dim("#6f879f")), wide && peak(b, cx + far + 200, F - 150, 860, 520, dim("#7f95ab")),
      lit.rect(-40, F - 160, SW + 80, 240, dim("#4a9cc4")), waves(b, SW, F - 116, 3, 44, t, dim("#a5dbef")), at(cx + 40, F - 40, longship(b, t), 0.92), b.poly([[-40, F + 10], [SW * 0.3, F + 34], [SW * 0.6, F + 30], [SW + 40, F], [SW + 40, 1990], [-40, 1990]], grass),
      at(cx - 420, F + 70, longhouse(b, lit, t, night), 0.95), at(cx + 440, F + 70, longhouse(b, lit, t + 1.5, night), 0.86), wide && at(cx - far, F + 70, longhouse(b, lit, t + 1, night)), wide && at(cx + far, F + 70, longhouse(b, lit, t + 2, night)), b.poly([[cx - 80, F + 34], [cx + 90, F + 34], [cx + 380, 1990], [cx - 380, 1990]], path), at(cx + 480, F + 190, barrel(b), 0.9));
    case "sea": return g(sky(undefined, 360), lit.rect(-40, F - 330, SW + 80, 700, dim("#3f8fbe")), at(cx - 390, F - 330, peak(b, 0, 0, 340, 130, dim("#7f95ab"))), waves(b, SW, F - 280, 5, 62, t, dim("#a5dbef")),
      ...[0, 1, 2].map((i) => { const x = cx - 380 + i * 90 + Math.sin(t * 0.7 + i) * 40, y = 620 + i * 60, w = Math.sin(t * 7 + i) * 16; return b.line([[x - 44, y - w], [x - 16, y - 12], [x, y], [x + 16, y - 12], [x + 44, y - w]], "#ffffff", 9); }),
      at(cx, F + 60, g(b.rect(-16, -900, 32, 960, "#7a5136"), at(0, -860, sail(b, Math.min(SW * 0.7, 900), 400, t)), b.line([[0, -880], [-SW * 0.56, 0]], "#6b4630", 8), b.line([[0, -880], [SW * 0.56, 0]], "#6b4630", 8)), 1, Math.sin(t * 1.1) * 1.6),
      b.poly([[-40, F - 60], [SW * 0.25, F + 10], [SW * 0.75, F + 10], [SW + 40, F - 60], [SW + 40, 1990], [-40, 1990]], dim("#8a5a3a")), ...seq(Math.ceil(SW / 170), (i) => { const u = (i + 0.5) / Math.ceil(SW / 170), y = F + 30 - Math.abs(u - 0.5) ** 2 * 260; return shield(b, u * SW, y, 58, dim(["#d9534a", "#e0b14a", "#4a7fb0", "#58a06a"][i % 4], -0.3)); }),
      b.rect(-40, F + 96, SW + 80, 900, dim("#c08a56")), ...seq(5, (i) => b.line([[-40, F + 180 + i * 110], [SW + 40, F + 180 + i * 110]], dim("#7a5136"), 9)), at(cx + 450, F + 190, barrel(b), 1.05));
    case "quarry": { const c = dim("#cbb79a"), d = dim("#b39d7f"), e = dim("#98836a"); return g(sky(undefined, 40),
      b.poly([[-40, F], [-40, F - 640], [SW * 0.12, F - 660], [SW * 0.14, F - 470], [SW * 0.27, F - 450], [SW * 0.29, F - 270], [SW * 0.4, F - 250], [SW * 0.43, F - 90], [SW * 0.6, F - 100], [SW * 0.63, F - 300], [SW * 0.74, F - 320], [SW * 0.76, F - 540], [SW * 0.88, F - 560], [SW * 0.9, F - 730], [SW + 40, F - 750], [SW + 40, F]], c),
      ...([[[0, F - 460], [SW * 0.13, F - 470]], [[0, F - 260], [SW * 0.28, F - 265]], [[SW * 0.77, F - 320], [SW, F - 330]], [[SW * 0.9, F - 550], [SW, F - 555]], [[SW * 0.64, F - 120], [SW, F - 130]], [[0, F - 90], [SW * 0.4, F - 90]], [[SW * 0.07, F - 640], [SW * 0.06, F - 480]], [[SW * 0.18, F - 440], [SW * 0.19, F - 280]], [[SW * 0.84, F - 530], [SW * 0.83, F - 340]], [[SW * 0.7, F - 290], [SW * 0.71, F - 140]]] as Pt[][]).map((p) => b.line(p, e, 10)),
      b.poly([[-40, F - 10], [SW + 40, F - 14], [SW + 40, 1990], [-40, 1990]], dim("#dccbae")), at(cx - 330, F + 40, g(b.line([[-90, 0], [0, -560]], "#7a5136", 26), b.line([[90, 0], [0, -560]], "#7a5136", 26), b.line([[-20, -500], [270, -620]], "#7a5136", 26), b.line([[262, -610], [262, -330 + Math.sin(t) * 14]], "#4a3020", 9), at(262, -250 + Math.sin(t) * 14, b.rect(-74, -80, 148, 110, d, 6)))),
      at(cx + 330, F + 60, g(b.rect(-160, -110, 180, 110, d, 6), b.rect(30, -110, 170, 110, c, 6), b.rect(-70, -214, 180, 106, d, 6))), at(cx + 470, F + 190, rock(b, e), 0.9), at(cx - 470, F + 200, rock(b, d), 1.05), wide && at(cx - far, F + 60, rock(b, d), 2), wide && at(cx + far, F + 60, rock(b, e), 2)); }
    case "forest": return g(lit.rect(-30, -30, SW + 60, F + 60, night ? "#1f3350" : "#cdebc4"), lit.poly([[cx + 60, -30], [cx + 260, -30], [cx + 60, F], [cx - 260, F]], night ? "#2a4468" : "#e6f7d2"), pines(F - 60, 1.5, Math.ceil(SW / 170), dim("#8cc79a")), pines(F - 10, 1.75, Math.ceil(SW / 270), dim("#5fab74"), -50), ground(dim("#6aa653")),
      ...[-500, 500, wide && -far, wide && far].map((x, i) => x !== false && at(cx + x, F + 90, g(b.poly([[-70, 0], [-46, -60], [-40, -1300], [40, -1300], [46, -60], [74, 0]], dim("#7a5136")), b.line([[-14, -900], [-10, -560]], dim("#5a3a26"), 9), b.line([[14, -480], [10, -200]], dim("#5a3a26"), 9)), 1 + (i % 2) * 0.1)),
      at(cx + 300, F + 80, g(b.rect(-150, -74, 270, 74, dim("#8a5a3a"), 30), b.ell(120, -37, 34, 38, dim("#d9b48a")), b.ell(120, -37, 15, 17, dim("#b98a5c")))), ...[[-330, 70], [-270, 96]].map(([x, y]) => at(cx + x, F + y, g(b.rect(-12, -44, 24, 44, "#f7f0dc", 8), b.poly([[-46, -40], [-30, -80], [0, -94], [30, -80], [46, -40]], "#d9534a"), b.ell(-12, -62, 7, 7, "#ffffff"), b.ell(16, -56, 6, 6, "#ffffff")))));
    case "mountains": return g(sky(undefined, 40), peak(b, cx + 60, F, 1000, 640, dim("#9db0c2")), peak(b, cx - 430, F + 10, 980, 820, dim("#7f95ab")), peak(b, cx + 470, F + 10, 940, 760, dim("#70879e")), wide && peak(b, cx - far - 160, F + 10, 900, 640, dim("#70879e")), wide && peak(b, cx + far + 160, F + 10, 960, 800, dim("#7f95ab")), ground(dim("#9db57a")),
      b.poly([[cx - 20, F - 8], [cx + 60, F - 8], [cx + 10, F + 120], [cx + 300, F + 320], [cx + 420, 1990], [cx - 420, 1990], [cx - 160, F + 300], [cx - 130, F + 120]], path), at(cx - 440, F + 50, pine(b, t), 1.05), at(cx - 290, F + 30, pine(b, t + 1), 0.7), at(cx + 440, F + 70, rock(b, dim("#98a4b0")), 1.5), at(cx + 290, F + 40, rock(b, dim("#b3bdc7")), 0.7));
  }
  return g(back, b.poly([[cx - 60, F - 10], [cx + 70, F - 10], [cx + 160, F + 220], [cx + 420, 1990], [cx - 420, 1990], [cx - 90, F + 220]], path),
    at(cx - 350, F + 40, hut(b, lit, t, night), 1.12), at(cx + 360, F + 40, hut(b, lit, t + 1.4, night, "#e3cfa9"), 1.05), at(cx + 70, F + 10, Props.tree(b, t), 0.62),
    wide && at(cx - far, F + 40, hut(b, lit, t + 2, night, "#e3cfa9"), 1.1), wide && at(cx + far, F + 40, Props.tree(b, t), 1.4), at(cx - 480, F + 170, fence(b, 260)), at(cx + 480, F + 170, fence(b, 260)));
};

export const sharedSet = (b: Brush, lit: Brush, kind: string, o: SetOptions) => (isSpace(kind) ? spaceSet : pastSet)(b, lit, kind, o);
