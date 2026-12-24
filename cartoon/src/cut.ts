import type { Scene } from "./Auto";

/** Lange Szene mit eigenem Ding: erst Figuren und Ding, dann das Ding groß und in Bewegung. undefined = keine solche Szene */
export const cutToThing = (sc: Scene, minDur = 2.6): Scene[] | undefined => {
  if (!sc.shown || !sc.actors.length) return undefined;
  const dur = sc.end - sc.start;
  if (dur < minDur) return [sc];
  const cut = sc.start + Math.min(dur - 1.3, Math.max(1.1, (sc.beat ?? 0.5) * dur));
  return [
    { ...sc, end: cut, word: "", beat_sfx: "none", punch: false, shown: { ...sc.shown, move: "none" } },
    { ...sc, start: cut, actors: [], bubble: "", bubble_actor: "", item_label: "", particles: "none", punch: false, burst: true, beat: 0.25 },
  ];
};
