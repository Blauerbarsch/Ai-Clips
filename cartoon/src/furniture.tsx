// Kulissen und Gegenstände, die jeder Stil mit seinem eigenen „Pinsel“ zeichnet (Tusche, Papier, Schatten).
import React from "react";
import type { Pt } from "./puppet";

export type Brush = {
  rect: (x: number, y: number, w: number, h: number, c: string, r?: number) => React.ReactElement;
  poly: (pts: Pt[], c: string) => React.ReactElement;
  ell: (x: number, y: number, rx: number, ry: number, c: string) => React.ReactElement;
  line: (pts: Pt[], c: string, w?: number) => React.ReactElement;
  text: (x: number, y: number, size: number, s: string, c: string) => React.ReactElement;
};
type El = React.ReactElement | false | null | undefined;
export const g = (...els: El[]) => React.createElement("g", null, ...els);
export const at = (x: number, y: number, el: El, s = 1, rot = 0) => <g transform={`translate(${x} ${y}) scale(${s}) rotate(${rot})`}>{el}</g>;
const seq = <T,>(n: number, f: (i: number) => T) => Array.from({ length: n }, (_, i) => f(i));
export const circle = (x: number, y: number, rx: number, ry = rx, n = 20, a0 = 0): Pt[] => seq(n, (i) => { const a = a0 + (i / n) * Math.PI * 2; return [x + Math.cos(a) * rx, y + Math.sin(a) * ry]; });
export const star = (x: number, y: number, r1: number, r2: number, n: number, a0 = -Math.PI / 2): Pt[] => seq(n * 2, (i) => { const a = a0 + (i / n) * Math.PI, r = i % 2 ? r2 : r1; return [x + Math.cos(a) * r, y + Math.sin(a) * r]; });

// Möbel: Nullpunkt = Boden, Mitte. t = Sekunden (für kleine Bewegungen)
export const Props = {
  sofa: (b: Brush, c = "#d1665a", d = "#b44f46") => g(b.rect(-250, -210, 500, 170, c, 36), b.rect(-230, -120, 230, 80, d, 20), b.rect(0, -120, 230, 80, d, 20),
    b.rect(-290, -160, 76, 140, c, 30), b.rect(214, -160, 76, 140, c, 30), b.rect(-240, -22, 26, 24, "#5a3d2b"), b.rect(214, -22, 26, 24, "#5a3d2b")),
  lamp: (b: Brush) => g(b.rect(-6, -430, 12, 420, "#4a4a55"), b.rect(-54, -18, 108, 18, "#4a4a55", 8), b.poly([[-46, -540], [46, -540], [82, -420], [-82, -420]], "#ffe08a")),
  plant: (b: Brush, t = 0) => g(...[-52, -24, 4, 30, 58].map((a, i) => {
    const s = Math.sin(t * 1.4 + i) * 2.5 + a, r = 210 - Math.abs(a - 3) * 0.9, q = (s * Math.PI) / 180, dx = Math.sin(q), dy = -Math.cos(q);
    return b.poly([[0, -96], [dx * r * 0.5 - dy * 26, -96 + dy * r * 0.5 + dx * 26], [dx * r, -96 + dy * r], [dx * r * 0.5 + dy * 26, -96 + dy * r * 0.5 - dx * 26]], i % 2 ? "#3f9e57" : "#58b868");
  }), b.poly([[-62, -106], [62, -106], [46, 0], [-46, 0]], "#c96f4a")),
  fridge: (b: Brush) => g(b.rect(-130, -590, 260, 590, "#cfdde6", 22), b.line([[-130, -390], [130, -390]], "#5b6b78"), b.rect(-104, -520, 18, 90, "#7d8c99", 8), b.rect(-104, -350, 18, 130, "#7d8c99", 8),
    b.rect(10, -540, 66, 60, "#ffe14d"), b.rect(56, -340, 60, 74, "#ff8a80")),
  counter: (b: Brush, t = 0) => g(b.rect(-250, -250, 500, 250, "#a8693f", 8), b.rect(-268, -276, 536, 34, "#ece2d0", 8), b.line([[0, -236], [0, -10]], "#5a3d2b"), b.rect(-46, -160, 14, 56, "#ece2d0", 6), b.rect(32, -160, 14, 56, "#ece2d0", 6),
    b.ell(-120, -292 + Math.sin(t * 22) * 1.5, 72, 14, "#4a5560"), b.rect(-186, -368 + Math.sin(t * 22) * 1.5, 132, 80, "#7a8996", 14), b.rect(70, -372, 90, 96, "#e5574b", 14)),
  cupboard: (b: Brush) => g(b.rect(-250, -150, 500, 150, "#b97a4c", 8), b.line([[-84, -140], [-84, -10]], "#5a3d2b"), b.line([[84, -140], [84, -10]], "#5a3d2b"), b.ell(-108, -40, 8, 8, "#ece2d0"), b.ell(60, -40, 8, 8, "#ece2d0"), b.ell(108, -40, 8, 8, "#ece2d0")),
  desk: (b: Brush, t = 0) => g(b.rect(-14, -330, 28, 70, "#4a5560"), b.rect(-130, -480, 260, 170, "#39434f", 14), b.rect(-112, -462, 224, 134, "#7fd4ff", 6),
    ...seq(3, (i) => b.line([[-92, -436 + i * 32], [-92 + 60 + ((t * 70 + i * 47) % 110), -436 + i * 32]], "#ffffff", 9)),
    b.rect(-270, -268, 540, 34, "#c98d56", 8), b.rect(-250, -234, 40, 234, "#a8693f"), b.rect(210, -234, 40, 234, "#a8693f"), b.rect(150, -330, 52, 62, "#ff8a5c", 10)),
  board: (b: Brush) => g(b.rect(-240, -160, 480, 320, "#f4f6f8", 12), b.line([[-190, 100], [-90, 30], [-10, 70], [90, -60], [190, -110]], "#e5392f", 14), b.line([[-200, 120], [200, 120]], "#8896a5", 8), b.rect(-60, 154, 120, 18, "#8896a5", 6)),
  clock: (b: Brush, t = 0, speed = 1) => g(b.ell(0, 0, 76, 76, "#f7f4ea"), b.line([[0, 0], [Math.sin(t * speed) * 52, -Math.cos(t * speed) * 52]], "#2b2430", 9), b.line([[0, 0], [Math.sin(t * speed / 12 + 1) * 34, -Math.cos(t * speed / 12 + 1) * 34]], "#2b2430", 11)),
  door: (b: Brush, label = "", c = "#a8693f") => g(b.rect(-172, -690, 344, 690, "#6d4630", 6), b.rect(-146, -664, 292, 664, c, 4), b.rect(-108, -620, 216, 220, "#c98d56", 6), b.rect(-108, -350, 216, 280, "#c98d56", 6), b.ell(112, -330, 18, 18, "#ffd15a"),
    !!label && b.rect(-104, -566, 208, 108, "#ffe14d", 10), !!label && b.text(0, -486, 78, label, "#2b2430")),
  window: (b: Brush, sky = "#8fd3f5", night = false) => g(b.rect(-150, -190, 300, 380, "#f1e6d2", 8), b.rect(-124, -164, 248, 328, sky, 4), night ? b.ell(48, -84, 40, 40, "#f6f3dc") : b.ell(52, -88, 36, 36, "#ffe14d"),
    b.rect(-7, -164, 14, 328, "#f1e6d2"), b.rect(-124, -8, 248, 14, "#f1e6d2"), b.rect(-176, 184, 352, 26, "#e0cfb2", 6)),
  picture: (b: Brush) => g(b.rect(-110, -84, 220, 168, "#d9a441", 6), b.rect(-88, -62, 176, 124, "#bfe6f2"), b.poly([[-88, 62], [-20, -30], [20, 20], [46, -8], [88, 62]], "#5fae6b")),
  shelf: (b: Brush) => g(b.rect(-130, -560, 260, 560, "#8a5a3a", 6), ...seq(3, (i) => g(b.rect(-108, -536 + i * 176, 216, 150, "#5e3b27"), ...seq(5, (j) => b.rect(-100 + j * 40, -528 + i * 176 + ((i * 3 + j * 7) % 4) * 11, 34, 142 - ((i * 3 + j * 7) % 4) * 11, ["#e5574b", "#4aa3df", "#ffd15a", "#58b868", "#b18be0"][(i * 2 + j) % 5]))))),
  house: (b: Brush, c = "#e98a6b", rc = "#7a3f4a") => g(b.rect(-200, -400, 400, 400, c), b.poly([[-240, -392], [0, -580], [240, -392]], rc), b.rect(-140, -330, 96, 110, "#ffe9a8"), b.rect(44, -330, 96, 110, "#ffe9a8"), b.rect(-48, -160, 96, 160, "#6d4630")),
  tree: (b: Brush, t = 0) => g(b.rect(-20, -220, 40, 220, "#8a5a3a"), b.ell(Math.sin(t) * 5, -330, 130, 140, "#4fa85e"), b.ell(-60 + Math.sin(t) * 7, -260, 76, 70, "#66bf72"), b.ell(56 + Math.sin(t) * 7, -290, 80, 72, "#66bf72")),
  cloud: (b: Brush) => g(b.poly([[-130, 40], [-152, 0], [-104, -40], [-62, -30], [-20, -80], [50, -70], [82, -30], [140, -22], [152, 28], [112, 44]], "#fdfaf2")),
  streetlight: (b: Brush) => g(b.rect(-9, -640, 18, 640, "#4a5560"), b.rect(-9, -650, 120, 16, "#4a5560", 6), b.poly([[70, -636], [126, -636], [144, -596], [52, -596]], "#ffe08a")),
  balloon: (b: Brush, c: string, t = 0) => { const s = Math.sin(t * 1.6) * 14; return g(b.line([[s, 0], [s * 0.3, 110], [-s * 0.5, 230]], "#efe9dc", 5), b.poly([[s - 14, 4], [s + 14, 4], [s, -14]], c), b.ell(s, -80, 64, 78, c)); },
  garland: (b: Brush, w: number, t = 0) => { const n = Math.round(w / 95); return g(b.line(seq(n + 1, (i): Pt => [(i / n) * w, Math.sin((i / n) * Math.PI * Math.max(1, Math.round(w / 1100))) ** 2 * 90]), "#efe9dc", 7),
    ...seq(n, (i) => { const u = (i + 0.5) / n, x = u * w, y = Math.sin(u * Math.PI * Math.max(1, Math.round(w / 1100))) ** 2 * 90, s = Math.sin(t * 2.4 + i) * 8; return b.poly([[x - 34, y], [x + 34, y], [x + s, y + 82]], ["#ff5a5f", "#ffd15a", "#58b868", "#4aa3df"][i % 4]); })); },
  meeting: (b: Brush, w = 1000) => g(b.poly([[-w * 0.42, -110], [w * 0.42, -110], [w / 2, 0], [-w / 2, 0]], "#b97a4c"), b.rect(-w / 2, -2, w, 44, "#8a5a3a", 8), b.rect(-w * 0.3, -80, 110, 60, "#f7f4ea"), b.rect(w * 0.18, -84, 110, 60, "#f7f4ea")),
};

// Gegenstände der Szenenpläne: Nullpunkt = Mitte, etwa 400 px groß
export const thing = (b: Brush, kind: string, t: number): React.ReactElement | null => {
  switch (kind) {
    case "lunchbox": return g(b.line([[-70, -96], [-60, -156], [60, -156], [70, -96]], "#2b5f9e", 22), b.rect(-200, -100, 400, 230, "#4aa3df", 34), b.rect(-200, -20, 400, 26, "#2b5f9e"), b.rect(-34, -40, 68, 66, "#ffd15a", 10));
    case "chili": return g(b.poly([[-90, -120], [-30, -150], [60, -110], [110, -10], [90, 110], [20, 190], [50, 80], [20, -10], [-50, -50]], "#e5392f"), b.poly([[-96, -114], [-26, -156], [-10, -120], [-70, -84]], "#4fa85e"), b.line([[-60, -134], [-100, -190]], "#4fa85e", 20));
    case "food": return g(...[-80, 0, 80].map((x, i) => b.line([[x, -110], [x + Math.sin(t * 4 + i) * 22, -160], [x, -210]], "#ffffff", 12)), b.ell(0, -60, 190, 56, "#e08a2e"), b.ell(-70, -72, 34, 20, "#58b868"), b.ell(50, -66, 40, 24, "#e5574b"), b.poly([[-206, -54], [206, -54], [140, 90], [80, 120], [-80, 120], [-140, 90]], "#f7f4ea"));
    case "phone": { const z = Math.sin(t * 34) * (Math.sin(t * 5) > 0 ? 7 : 0); return at(z, 0, g(b.rect(-116, -210, 232, 420, "#2c3440", 34), b.rect(-96, -172, 192, 334, "#bfe9ff", 10), b.rect(-78, -146, 140, 58, "#58b868", 14), b.rect(-46, -70, 124, 58, "#ffffff", 14), b.rect(-78, 6, 110, 58, "#58b868", 14), b.ell(98, -194, 32, 32, "#e5392f"), b.text(98, -178, 44, "1", "#ffffff"))); }
    case "money": return g(...[2, 1, 0].map((i) => at(i * 22 - 20, i * -40 + 40, g(b.rect(-190, -80, 380, 160, "#8fd09a", 12), b.ell(0, 0, 50, 50, "#4fa85e"), b.text(0, 24, 68, "$", "#f7f4ea")), 1, -6 + i * 6)));
    case "heart": case "broken_heart": {
      const s = 1 + Math.max(0, Math.sin(t * 7)) * 0.08, L: Pt[] = [[0, 150], [-90, 80], [-160, 0], [-168, -70], [-124, -124], [-62, -128], [0, -72]], R: Pt[] = [[0, -72], [62, -128], [124, -124], [168, -70], [160, 0], [90, 80], [0, 150]];
      return kind === "heart" ? at(0, 0, b.poly([...L, ...R.slice(1)], "#f0386b"), s)
        : g(at(-26, 0, b.poly([...L, [-34, -20], [14, 30], [-24, 80]], "#f0386b"), 1, -7), at(26, 0, b.poly([...R, [-24, 80], [14, 30], [-34, -20]], "#c42b57"), 1, 7));
    }
    case "letter": return g(b.rect(-206, -136, 412, 272, "#f7ecd2", 10), b.poly([[-206, -136], [206, -136], [0, 34]], "#e8d6ad"), b.ell(0, 26, 38, 38, "#d8362e"));
    case "laptop": return g(b.rect(-180, -170, 360, 236, "#4a5560", 14), b.rect(-158, -148, 316, 192, "#7fd4ff", 6), b.line([[-120, 0], [-50, -60], [10, -30], [90, -110], [130, -90]], "#e5392f", 14), b.poly([[-180, 76], [180, 76], [230, 130], [-230, 130]], "#aab7c2"));
    case "cake": return g(...[-80, 0, 80].map((x, i) => g(b.rect(x - 11, -120, 22, 76, "#7fd4ff"), b.poly([[x, -184 + Math.sin(t * 13 + i) * 7], [x + 18, -140], [x, -122], [x - 18, -140]], "#ffb52e"))), b.rect(-130, -52, 260, 92, "#f7ecd2", 14), b.rect(-184, 34, 368, 120, "#f48fb1", 16), b.line([[-160, 62], [-120, 92], [-80, 62], [-40, 92], [0, 62], [40, 92], [80, 62], [120, 92], [160, 62]], "#ffffff", 16));
    case "ring": return g(b.line(circle(0, 50, 96, 96, 26).concat([[96, 50]]), "#f2b632", 34), b.poly([[-58, -96], [-30, -142], [30, -142], [58, -96], [0, -34]], "#9be6f0"), b.poly(star(92 + Math.sin(t * 4) * 6, -140, 34, 9, 4), "#ffffff"));
    case "trophy": return g(b.line([[-84, -140], [-160, -130], [-150, -40], [-76, -14]], "#e0a126", 24), b.line([[84, -140], [160, -130], [150, -40], [76, -14]], "#e0a126", 24), b.poly([[-104, -170], [104, -170], [84, -20], [30, 34], [-30, 34], [-84, -20]], "#ffd15a"), b.rect(-20, 30, 40, 70, "#e0a126"), b.rect(-86, 96, 172, 70, "#8a5a3a", 8), b.poly(star(0, -88, 46, 20, 5), "#fff6d5"));
    case "car": return g(b.poly([[-270, 50], [-262, -20], [-150, -34], [-84, -120], [90, -120], [160, -34], [262, -10], [272, 50]], "#e5392f"), b.poly([[-126, -34], [-72, -98], [-8, -98], [-8, -34]], "#c9efff"), b.poly([[12, -34], [12, -98], [80, -98], [128, -34]], "#c9efff"), b.ell(250, 8, 14, 16, "#ffe08a"),
      ...[-150, 150].map((x) => at(x, 60, g(b.ell(0, 0, 56, 56, "#2c3440"), b.ell(0, 0, 24, 24, "#cfd8dc"), b.line([[-20, 0], [20, 0]], "#2c3440", 8)), 1, (t * 400) % 360)));
    case "skull": return g(b.poly([[0, -160], [90, -140], [140, -60], [130, 20], [84, 60], [76, 140], [-76, 140], [-84, 60], [-130, 20], [-140, -60], [-90, -140]], "#f7f4ea"), b.ell(-54, -30, 36, 40, "#2b2430"), b.ell(54, -30, 36, 40, "#2b2430"), b.poly([[0, 16], [18, 50], [-18, 50]], "#2b2430"), ...[-36, 0, 36].map((x) => b.line([[x, 92], [x, 134]], "#2b2430", 9)));
    case "gift": return g(b.rect(-150, -60, 300, 210, "#7c5cd6", 8), b.rect(-170, -110, 340, 66, "#a58bf0", 8), b.rect(-24, -110, 48, 260, "#ffd15a"), b.poly([[0, -108], [-96, -176], [-110, -112]], "#ffd15a"), b.poly([[0, -108], [96, -176], [110, -112]], "#ffd15a"));
    case "coffee": return g(...[-40, 30].map((x, i) => b.line([[x, -130], [x + Math.sin(t * 4 + i) * 20, -170], [x, -212]], "#ffffff", 12)), b.line([[96, -50], [160, -44], [156, 50], [84, 56]], "#efe9dc", 24), b.poly([[-116, -106], [110, -106], [92, 126], [-98, 126]], "#f7f4ea"), b.poly([[-110, -30], [104, -30], [98, 50], [-104, 50]], "#8a5a3a"));
    case "bomb": return g(b.line([[40, -116], [70, -170], [124, -160]], "#c9a96a", 12), b.poly(star(130, -160, 40 + Math.sin(t * 40) * 9, 15, 7, t * 5), "#ffd15a"), b.ell(0, 30, 138, 138, "#2c3440"), b.rect(-4, -138, 76, 52, "#4a5560", 6), b.ell(-52, -20, 26, 20, "#7f8b99"));
    case "key": return g(b.line(circle(-110, 0, 56, 56, 20).concat([[-54, 0]]), "#f2b632", 32), b.line([[-50, 0], [180, 0]], "#f2b632", 32), b.line([[110, 0], [110, 62]], "#f2b632", 26), b.line([[166, 0], [166, 50]], "#f2b632", 26));
    case "ship": return g(b.poly([[-190, 60], [-150, -30], [-196, -110], [-90, -60], [70, -84], [200, 0], [80, 80], [-90, 84]], "#e8edf4"), b.poly([[-60, 82], [-140, 160], [10, 82]], "#e5574b"), b.poly([[60, -58], [150, -8], [70, 16], [30, -16]], "#7fd4ff"), b.ell(-30, 10, 26, 26, "#7fd4ff"), b.ell(-100, 14, 18, 18, "#7fd4ff"), b.poly([[-188, 0], [-262 - Math.sin(t * 24) * 22, 26], [-190, 56]], "#ffb52e"));
    case "console": return g(b.poly([[-160, 40], [160, 40], [206, 170], [-206, 170]], "#4a5a8c"), b.rect(-170, -170, 340, 200, "#2c3440", 18), b.rect(-148, -148, 296, 156, "#54d6e8", 8), b.line(Array.from({ length: 9 }, (_, i): Pt => [-126 + i * 31, -70 + Math.sin(t * 6 + i * 1.2) * 38]), "#ffffff", 12), ...[-110, -55, 0, 55, 110].map((x, i) => b.ell(x, 92, 18, 13, Math.sin(t * 5 + i * 2) > 0 ? ["#ff5a5f", "#ffd15a", "#58e08a"][i % 3] : "#28304a")), b.rect(-120, 124, 240, 20, "#28304a", 8));
    case "laser": return g(Math.sin(t * 9) > 0.2 && b.line([[196, -56], [420, -84]], "#ff4a6a", 20), b.poly([[-160, -70], [90, -92], [180, -76], [180, -34], [90, -18], [-60, -8], [-160, -14]], "#8fa3c9"), b.poly([[-140, -14], [-60, -10], [-76, 130], [-160, 130]], "#4a5a8c"), b.line([[-52, 0], [-8, 40], [-60, 62]], "#4a5a8c", 16), b.ell(20, -54, 30, 26, "#58e08a"), b.rect(178, -82, 24, 56, "#ffd15a", 6), b.rect(-120, -108, 90, 28, "#e5574b", 8));
    case "helmet": return g(b.rect(-130, 92, 260, 62, "#cfd8e2", 22), b.ell(0, -30, 160, 150, "#f1f4f8"), b.ell(6, -30, 120, 104, "#3b4a80"), b.poly([[-70, -60], [-30, -106], [0, -112], [-44, -40]], "#cdefff"), b.rect(-186, -60, 40, 80, "#e5574b", 12), b.rect(146, -60, 40, 80, "#e5574b", 12));
    case "planet": return g(b.ell(0, 0, 140, 140, "#5a8dee"), b.poly([[-116, -40], [-92, -84], [-40, -110], [16, -98], [26, -66], [-14, -50], [-20, -14], [-66, 8], [-100, -8]], "#58b868"), b.poly([[12, 50], [40, 14], [88, 4], [120, 30], [104, 74], [58, 108], [26, 92]], "#58b868"), b.line(Array.from({ length: 17 }, (_, i): Pt => { const a = Math.PI * (0.02 + (i / 16) * 0.96); return [Math.cos(a) * 226, Math.sin(a) * 60 - Math.cos(a) * 34]; }), "#ffd15a", 22));
    case "pizza": return g(b.rect(-210, -70, 420, 210, "#c99a62", 12), b.poly([[-210, -70], [-170, -170], [170, -170], [210, -70]], "#e0b780"), b.ell(0, 34, 178, 84, "#d98a3a"), b.ell(0, 28, 154, 68, "#ffd15a"), b.line([[0, -36], [0, 94]], "#d98a3a", 8), ...[[-96, 14], [-46, 56], [-40, -4]].map(([x, y]) => b.ell(x, y, 22, 13, "#d9402f")), ...[[46, 2], [98, 26], [48, 58]].map(([x, y]) => b.poly([[x - 20, y + 10], [x, y - 13], [x + 20, y + 10]], "#fff3a0")));
    case "tape": return g(b.ell(-20, 0, 160, 160, "#b9c4d0"), b.ell(-20, 0, 132, 132, "#dfe6ee"), b.ell(-20, 0, 78, 78, "#a8693f"), b.ell(-20, 0, 56, 56, "#2c3440"), b.poly([[90, 112], [226, 138], [214, 160], [226, 176], [40, 150]], "#dfe6ee"));
    default: return null;
  }
};
