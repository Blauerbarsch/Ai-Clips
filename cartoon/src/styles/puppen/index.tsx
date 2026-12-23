// Handpuppen aus Filz, Fell und Wolle. Bilder: blender/puppen.py und blender/kulisse.py, alles selbst entworfen.
import fig from "../../../public/puppen/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { flatKit, makeStyle3D } from "../../sprite3d";

export default makeStyle3D({
  kit: flatKit("puppen", fig, 560, raum),
  figures: [
    { name: "mia", hair: ["long", "bob", "curly", "hijab"] }, { name: "lotte", hair: ["bun", "buns", "bob", "long"] },
    { name: "kalle", hair: ["spiky", "mohawk", "short"] }, { name: "opa", hair: ["rim", "bald"] },
    { name: "grumpf", hair: ["short", "beanie", "cap", "bald"] }, { name: "zottel", hair: ["curly", "spiky", "beanie", "cap"] },
  ],
  build: { shoulder: [0.42, 0.15], arm: 0.5, fore: 0.46, neck: 0.07 },
  ledge: "front", height: 0.8, headTop: 0.75,
});
