// Kleidung: Jede Figur trägt in der ganzen Story dasselbe, egal welche Haltung der Szenenplan wählt (früher hing sie an der Haltung). Dazu die Wikinger-Tracht.
import React from "react";
import { random } from "remotion";
import type { AutoProps } from "./Auto";
import { Brush, g } from "./furniture";
import type { Pt } from "./puppet";

type Cast = AutoProps["cast"];

/** Anzug, Kleid und Kittel stehen in der Besetzung (outfit). Alle anderen bekommen ein schlichtes Oberteil, das bei der Figur bleibt.
 *  Hängt nur an der Besetzung, darum ist es in allen Teilen einer Story gleich. */
export const outfits = (cast: Cast): Cast => Object.fromEntries(Object.entries(cast).map(([id, look]) => {
  const special = look.species && look.species !== "human", role = ["suit", "dress", "doctor"].includes(look.outfit ?? "");
  return [id, { ...look, outfit: special ? "plain" : role ? look.outfit : ["plain", "sweater", "hoodie"][Math.floor(random(`outfit${id}${look.hair}${look.color}`) * 3)] }];
}));

export const isViking = (species?: string) => species === "viking";
const seq = <T,>(n: number, f: (i: number) => T) => Array.from({ length: n }, (_, i) => f(i));

/** Helm mit Hörnern: Kopfmitte = (0,0), Kopfradius = 100. Kommt über die Haare. */
export const helmet = (b: Brush): React.ReactElement => {
  const horn = (s: number): Pt[] => [[92, -104], [128, -106], [150, -132], [156, -176], [146, -214], [186, -178], [196, -128], [176, -84], [138, -62], [98, -62]].map(([x, y]): Pt => [x * s, y]);
  const dome = seq(13, (i): Pt => { const a = Math.PI * (1 + i / 12); return [Math.cos(a) * 112, -58 + Math.sin(a) * 104]; });
  return g(b.poly(horn(-1), "#fff0cf"), b.poly(horn(1), "#fff0cf"), b.poly(dome, "#9aa7b5"), b.poly([[-15, -160], [15, -160], [18, -62], [-18, -62]], "#c9973f"), b.rect(-120, -80, 240, 36, "#c9973f", 10),
    ...[-86, -44, 44, 86].map((x) => b.ell(x, -62, 6, 6, "#6b4a1e")));
};
/** Pelzkragen und Gürtel: Rumpfmitte bei x = 0, w = halbe Rumpfbreite, top = Schulterhöhe, belt = Höhe des Gürtels */
export const tunic = (b: Brush, w: number, top: number, belt: number): React.ReactElement => {
  const u = w / 82, tips = 9, low: Pt[] = seq(tips * 2 + 1, (i): Pt => { const k = i / tips - 1; return [-k * w * 1.02, top + (i % 2 ? 58 : 36) * u + (1 - k * k) * 26 * u]; });
  return g(b.poly([[-w * 0.62, top - 12 * u], [0, top + 10 * u], [w * 0.62, top - 12 * u], ...low], "#a98a6a"), b.rect(-w * 1.04, belt - 15 * u, w * 2.08, 30 * u, "#5a3d2b", 4), b.rect(-19 * u, belt - 21 * u, 38 * u, 42 * u, "#e0b14a", 6));
};
