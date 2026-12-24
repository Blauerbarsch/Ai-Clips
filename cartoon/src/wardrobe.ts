// 2D-Comic: Bei Open Peeps hängt die Kleidung an der Haltung. Damit eine Figur nicht in jeder Szene etwas anderes trägt,
// kommen nur Haltungen mit demselben schlichten Oberteil vor. Der Arztkittel (Doc) bleibt, der gehört zur Rolle.
import type { Actor, Scene } from "./Auto";

const POSE: Record<string, string> = {
  ShirtPantsWB: "RestingWB", EasingWB: "RestingWB", BlazerPantsWB: "PointingFingerWB",
  ArmsCrossed: "CrossedArmsWB", Sweater: "CrossedArmsWB", Explaining: "PointingFingerWB", PointingUp: "PointingFingerWB",
  Whatever: "PointingFingerWB", Killer: "PointingFingerWB", Hoodie: "Shirt", Dress: "Shirt", BlazerBlackTee: "Shirt",
};
// Haltungen mit Gegenstand in der Hand: Der Gegenstand steht stattdessen daneben
const HELD: Record<string, string> = { Device: "phone", Gaming: "laptop", Coffee: "coffee", Paper: "letter" };

const dress = (a: Actor): Actor => {
  const body = POSE[a.body] ?? a.body;
  return { ...a, body, size: a.size === "close" && body.endsWith("WB") ? "medium" : a.size };
};

export const wardrobe = (scenes: Scene[]): Scene[] => scenes.map((sc) => {
  const only = sc.actors.length === 1 ? sc.actors[0] : undefined, held = only && HELD[only.body];
  if (!held) return { ...sc, actors: sc.actors.map((a) => dress(HELD[a.body] ? { ...a, body: "RestingWB", size: "full" } : a)) };
  if (sc.shown || (sc.item && sc.item !== "none")) return { ...sc, actors: [{ ...only, body: "RestingWB", size: "full" }] };
  return { ...sc, item: held, item_x: 0.55, actors: [{ ...only, body: "RestingWB", size: "full", x: -0.7 }] };
});
