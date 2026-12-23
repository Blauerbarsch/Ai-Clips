// Ballonfiguren: glänzendes Gummi, Gefühle über Luft und Farbe. Bilder: blender/leute.py und blender/kulisse.py, alles selbst entworfen.
import fig from "../../../public/ballon/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { ALIENS, flatKit, makeStyle3D, PEOPLE } from "../../sprite3d";

export default makeStyle3D({
  kit: flatKit("ballon", fig, 520, raum), ...PEOPLE,
  figures: [
    { name: "rosi", hair: ["curly", "bob"] }, { name: "bodo", hair: ["short", "spiky", "mohawk"] }, { name: "uschi", hair: ["bun", "buns"] },
    { name: "max", hair: ["cap", "beanie", "short"] }, { name: "lena", hair: ["long", "hijab", "bob"] }, { name: "karl", hair: ["rim", "bald"] },
    { name: "zorp", hair: [], species: ALIENS },
  ],
});
