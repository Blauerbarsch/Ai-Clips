// Handpuppen aus Filz, Fell und Wolle. Bilder: blender/puppen.py und blender/kulisse.py, alles selbst entworfen.
import fig from "../../../public/puppen/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { ALIENS, flatKit, makeStyle3D } from "../../sprite3d";

export default makeStyle3D({
  kit: flatKit("puppen", fig, 560, raum),
  figures: [
    { name: "mia", hair: ["long", "bob", "curly", "hijab"] }, { name: "lotte", hair: ["bun", "buns", "bob", "long"] },
    { name: "kalle", hair: ["spiky", "mohawk", "short"] }, { name: "opa", hair: ["rim", "bald"] },
    { name: "grumpf", hair: ["short", "beanie", "cap", "bald"], species: ALIENS }, { name: "zottel", hair: ["curly", "spiky", "beanie", "cap"], species: ALIENS },
  ],
  build: { shoulder: [0.42, 0.15], arm: 0.5, fore: 0.46, neck: 0.07, talk: [0.55, 0.75] },
  ledge: "front", height: 0.8, headTop: 0.75, glass: 1.1,
});
