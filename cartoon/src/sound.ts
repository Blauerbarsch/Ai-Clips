// Wann welches Geräusch kommt, für alle Stile. Der Bildwechsel selbst bleibt still.
// Die Klänge machen cartoon/tools/make_sounds.py, make_space_sfx.py und make_shadow.py, alle etwa gleich laut.
import type { AutoProps } from "./Auto";

export type Hit = { at: number; name: string; volume: number };

const SFX_OK = new Set(["pop", "slap", "boing", "scratch", "sizzle", "ding", "boom", "wahwah", "tada", "laser", "alarm", "beep", "hiss", "warp", "beam"]);
// Weltraum-Gegenstände klingen, wenn sie erscheinen
const ITEM_SFX: Record<string, string> = { ship: "warp", laser: "laser", console: "beep" };

const GAP = 1.6;     // Sekunden Ruhe zwischen zwei Geräuschen
const REPEAT = 7;    // so lange kommt derselbe Klang nicht noch einmal
const GAG = 0.5, SMALL = 0.35;

/** file: welche Datei zu einem Geräusch gehört. Stile legen manchmal mehrere Geräusche auf denselben Klang. */
export const soundtrack = (p: Pick<AutoProps, "scenes" | "outroText" | "outroStart">, file: (name: string) => string = (n) => n): Hit[] => {
  const gags: Hit[] = [], small: Hit[] = [];
  for (const sc of p.scenes) {
    const dur = sc.end - sc.start;
    const beat = sc.start + Math.min(dur - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * dur));
    const own = sc.beat_sfx && SFX_OK.has(sc.beat_sfx) ? sc.beat_sfx : "";
    if (sc.particles === "confetti") gags.push({ at: beat, name: "tada", volume: GAG });
    else if (own || sc.word) gags.push({ at: beat, name: own || "boing", volume: GAG });
    if (sc.item && sc.item !== "none") small.push({ at: sc.start + 0.25, name: ITEM_SFX[sc.item] ?? "pop", volume: SMALL });
    else if (sc.shown) small.push({ at: sc.start + 0.15, name: "pop", volume: SMALL });
    else if (sc.bubble) small.push({ at: sc.start + 0.3, name: "pop", volume: SMALL });
  }
  if (p.outroText && p.outroStart != null) gags.unshift({ at: p.outroStart, name: "ding", volume: GAG });
  // Gags zuerst, die kleinen Geräusche nur dort, wo noch Platz ist
  const out: Hit[] = [];
  for (const h of [...gags, ...small]) {
    const free = out.every((o) => Math.abs(o.at - h.at) >= (file(o.name) === file(h.name) ? REPEAT : GAP));
    if (free) out.push(h);
  }
  return out.sort((a, b) => a.at - b.at);
};

/** Musik blendet am Anfang ein und am Ende aus. */
export const musicVolume = (volume: number, t: number, duration: number) =>
  volume * Math.max(0, Math.min(1, t / 0.6, (duration - t) / 1.5));
