// Früchte-Drama: Obstfiguren im 2D-Comic. Alles ist selbst gezeichnet, Hintergründe und Gegenstände kommen aus dem 2D-Comic.
import React from "react";
import { BodyActor } from "../../body";
import type { ActorProps, Style } from "../types";
import { alienFruit, fruitFor } from "./fruits";

// Aliens sind exotische Früchte, Roboter sind Konservendosen
const FruitActor: React.FC<ActorProps> = (p) => {
  const alien = alienFruit(p.species);
  return <BodyActor {...p} hair={alien ? "Bald" : p.hair} fr={alien ?? fruitFor(p.cast, p.index)} />;
};

const style: Style = { Actor: FruitActor, itemY: 1235 };
export default style;
