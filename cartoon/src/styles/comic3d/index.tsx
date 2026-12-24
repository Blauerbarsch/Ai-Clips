// Comic in 3D: Farbflächen, Tuschelinie, Rasterpunkte. Bilder: blender/leute.py und blender/comic3d.py, alles selbst entworfen.
import fig from "../../../public/comic3d/kit.json";
import { ALIENS, flatKit, makeStyle3D, PEOPLE } from "../../sprite3d";

export default makeStyle3D({
  kit: flatKit("comic3d", fig, 520, fig, "comic3d"), ...PEOPLE,
  figures: [
    { name: "tim", hair: ["spiky", "mohawk", "short"] }, { name: "mona", hair: ["curly", "bob"] }, { name: "jay", hair: ["short", "cap", "beanie"] },
    { name: "nele", hair: ["long", "bob", "hijab"] }, { name: "gerd", hair: ["rim", "bald"] }, { name: "kim", hair: ["bun", "buns"] },
    { name: "zorp", hair: [], species: ALIENS },
  ],
});
