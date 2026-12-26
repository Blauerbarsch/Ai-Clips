// Kinofilm: weiche Trickfilm-Figuren mit Haaren, Haut und Filmlicht. Bilder: blender/kino.py, alle Figuren selbst entworfen.
import React from "react";
import { Img, random, staticFile } from "remotion";
import fig from "../../../public/kino/kit.json";
import raum from "../../../public/raum3d/kit.json";
import { shade } from "../../puppet";
import { ALIENS, flatKit, makeStyle3D, Room, RoomProps, WALL } from "../../sprite3d";

const kit = flatKit("kino", fig, 420, raum);
const PLACE: Record<string, string> = { kitchen: "kitchen", office: "office", meeting: "meeting", door: "door", home: "home", party: "party", outside: "outside", market: "outside" };
const HORIZON = { innen: 960, aussen: 908 };   // Fluchtlinie der Kulissen aus kulisse() in blender/kino.py

const Sky: React.FC<{ night: boolean; SW: number; at: number }> = ({ night, SW, at }) => (
  <div style={{ position: "absolute", inset: 0, background: night ? "linear-gradient(#070c26, #1c2a63 36%, #56508f 48%)" : "linear-gradient(#4a86cf, #9cc0e6 24%, #ffd9a8 42%, #ffb67a 49%)" }}>
    {night && [...Array(40)].map((_, i) => <div key={i} style={{ position: "absolute", left: random(`kx${i}`) * SW, top: random(`ky${i}`) * 740, width: 4 + random(`kr${i}`) * 5, aspectRatio: 1, borderRadius: "50%", background: "#fff", opacity: 0.5 + 0.4 * Math.sin(at * 1.7 + i) }} />)}
    {!night && <div style={{ position: "absolute", left: SW / 2 - 560, top: 320, width: 1120, height: 1120, borderRadius: "50%", background: "radial-gradient(closest-side, rgba(255,240,205,0.95), rgba(255,214,150,0.4) 34%, rgba(255,200,130,0) 100%)" }} />}
  </div>
);

/** Ohne Ort: farbige Studiowand mit Lichtkegel und unscharfen Lichtpunkten. */
const Studio: React.FC<{ bg: string; SW: number; at: number }> = ({ bg, SW, at }) => {
  const c = WALL[bg] ?? WALL.blue;
  return (
    <div style={{ position: "absolute", inset: 0, background: `radial-gradient(circle at 34% 34%, ${shade(c, 0.22)}, ${shade(c, -0.18)} 38%, ${shade(c, -0.62)} 100%)` }}>
      {[...Array(Math.round((SW / 1080) * 11))].map((_, i) => {
        const r = 40 + random(`br${i}`) * 90;
        return <div key={i} style={{ position: "absolute", left: random(`bx${i}`) * SW - r + Math.sin(at * 0.3 + i) * 24, top: 180 + random(`by${i}`) * 1000 - r + Math.cos(at * 0.24 + i * 2) * 24, width: 2 * r, height: 2 * r, borderRadius: "50%",
          background: `radial-gradient(closest-side, rgba(255,226,170,${0.10 + random(`bo${i}`) * 0.12}) 82%, rgba(255,226,170,0) 100%)` }} />;
      })}
      <div style={{ position: "absolute", left: 0, right: 0, top: 1400, bottom: 0, background: `linear-gradient(${shade(c, -0.6)}, ${shade(c, -0.38)} 30%, ${shade(c, -0.66)})` }} />
      <div style={{ position: "absolute", left: SW / 2 - 700, top: 1360, width: 1400, height: 330, borderRadius: "50%", background: "radial-gradient(closest-side, rgba(255,222,170,0.42), rgba(255,222,170,0))" }} />
    </div>
  );
};

const Set: React.FC<RoomProps> = ({ sc, SW, t, solo }) => {
  const at = sc.start + t, night = sc.bg === "night", cx = SW / 2, place = PLACE[sc.setting];
  if (sc.setting === "none") return <Studio bg={sc.bg} SW={SW} at={at} />;
  if (!place) return <Room kit={kit} bg={sc.bg} setting={sc.setting} SW={SW} t={t} floorY={solo ? 1690 : 1440} zoom={solo ? 1.25 : 1} burst={sc.burst} floor />;
  const out = place === "outside", w = 3414, y = out ? HORIZON.aussen : HORIZON.innen, k = Math.max(1, SW / w) * ((solo ? 1.22 : 1.02) + t * 0.012);
  return (
    <>
      {out && <Sky night={night} SW={SW} at={at} />}
      <Img src={staticFile(`kino/ort/${out && night ? "nacht" : place}.webp`)} style={{ position: "absolute", left: cx - w / 2, top: 0, width: w, height: 1920, maxWidth: "none", transformOrigin: `50% ${(y / 1920) * 100}%`, scale: `${k}` }} />
      {!out && night && <div style={{ position: "absolute", inset: 0, background: "linear-gradient(rgba(10,18,70,0.62), rgba(14,20,64,0.36) 60%, rgba(8,10,40,0.6))" }} />}
    </>
  );
};

const Vignette: React.FC = () => <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 50% 46%, rgba(10,6,20,0) 58%, rgba(10,6,20,0.42) 100%)" }} />;

export default makeStyle3D({
  kit, Room: Set, height: 2.10, headTop: 0.75, glass: 0.95, units: { solo: 430, one: 282, two: 246, three: 200 },
  build: { shoulder: [0.37, 0.19], arm: 0.44, fore: 0.4, neck: 0.04, legs: { hip: [0.17, 0.98], thigh: 0.5, shin: 0.5 } },
  figures: [
    { name: "ben", hair: ["spiky", "mohawk", "short", "cap"] }, { name: "lena", hair: ["long", "bob"] }, { name: "kiki", hair: ["curly", "buns"] }, { name: "paul", hair: ["short", "beanie", "cap"] },
    { name: "oma", hair: ["bun", "buns"], gray: ["bun", "buns", "bob", "long", "curly"] }, { name: "rolf", hair: ["rim", "bald"] }, { name: "nour", hair: ["hijab"] }, { name: "zorp", hair: [], species: ALIENS },
  ],
}, { Overlay: Vignette });
