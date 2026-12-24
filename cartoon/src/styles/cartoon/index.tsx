// Der Grundstil: alle Bausteine kommen aus kit.tsx, Auto.tsx und items.tsx.
import { expand } from "../../Auto";
import { wardrobe } from "../../wardrobe";
import type { Style } from "../types";
const style: Style = { expand: (scenes) => wardrobe(expand(scenes)) };
export default style;
