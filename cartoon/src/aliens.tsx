// Aliens und Roboter für den 2D-Comic: eigene Körperformen, bewegt wie die Früchte (body.tsx). Menschen bleiben Open Peeps.
import React from "react";
import { BodyActor, Shell } from "./body";
import { comic, INK, STICKER, Toon, useMotion } from "./kit";
import { helmet, isViking, tunic } from "./outfit";
import { shade } from "./puppet";
import { crest, Dome, SPECIES_SKIN, suitPanel } from "./space";
import type { ActorProps } from "./styles/types";

const L = { stroke: INK, strokeWidth: 10, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
const FORM: Record<string, [string, number, number]> = {   // Umriss, Augenhöhe, halbe Breite an der Schulter
  alien_green: ["M0 -300 C190 -300 262 -190 236 -60 C214 40 150 60 146 130 C150 210 160 325 0 325 C-160 325 -150 210 -146 130 C-150 60 -214 40 -236 -60 C-262 -190 -190 -300 0 -300Z", -90, 142],
  alien_squid: ["M0 -320 C170 -320 214 -190 200 -60 C190 40 176 90 190 190 C200 290 120 325 0 325 C-120 325 -200 290 -190 190 C-176 90 -190 40 -200 -60 C-214 -190 -170 -320 0 -320Z", -80, 172],
  alien_lizard: ["M0 -290 C120 -290 200 -230 206 -120 C210 -40 160 20 168 110 C176 230 150 325 0 325 C-150 325 -176 230 -168 110 C-160 20 -210 -40 -206 -120 C-200 -230 -120 -290 0 -290Z", -90, 160],
  alien_horned: ["M0 -270 C190 -270 250 -120 248 40 C246 220 170 325 0 325 C-170 325 -246 220 -248 40 C-250 -120 -190 -270 0 -270Z", -58, 210],
  robot: ["M-170 -280 H170 Q206 -280 206 -244 V-20 Q206 14 172 14 H150 V60 H176 Q204 60 204 90 V290 Q204 325 170 325 H-170 Q-204 325 -204 290 V90 Q-204 60 -176 60 H-150 V14 H-172 Q-206 14 -206 -20 V-244 Q-206 -280 -170 -280Z", -110, 184],
};
const shell = (sp: string, t: number): Shell => {
  const c = SPECIES_SKIN[sp], [d, faceY, side] = FORM[sp], y = sp === "alien_horned" ? -100 : sp === "robot" ? -120 : -130, k = sp === "robot" ? 1.75 : 1.85;
  const deco = (back: boolean) => <g transform={`translate(0 ${y}) scale(${k})`}>{crest(comic, sp, t, back)}</g>;
  return {
    d, fill: c, limb: c, lid: shade(c, -0.16), faceY, side, top: [0, -290], topW: 220, blush: shade(c, 0.45),
    back: deco(true), front: deco(false),
    skin: <>{sp === "robot" && <path d="M-210 20 H210 M-210 54 H210" stroke="#6f7d8c" strokeWidth={10} />}<path d="M150 -300 C250 -100 210 200 120 330 H300 V-300Z" fill="#000" opacity={0.1} /><path d="M-176 -150 Q-160 -220 -104 -250" fill="none" stroke="#fff" strokeWidth={18} strokeLinecap="round" opacity={0.5} /></>,
  };
};

// Mensch im Raumanzug: Open Peep mit Brustteil, im Freien mit Glashelm
const Spaceman: React.FC<ActorProps> = (p) => {
  const m = useMotion(p), suit = p.species === "astronaut", W = p.h * 0.56, k = W / (p.crop ? 850 : 1150), ox = p.crop ? 0 : 175, oy = p.crop ? 0 : 40;
  return (
    <>
      <Toon {...p} />
      <svg width={W} height={p.h} style={{ position: "absolute", overflow: "visible", left: m.x - W / 2 + m.dx, top: p.y - p.h + m.dy, transformOrigin: "50% 100%", scale: `${(p.flip ? -1 : 1) * m.sx * m.pop} ${m.sy * m.pop}`, rotate: `${m.rot}deg` }}>
        <g transform={`scale(${k}) translate(${ox} ${oy})`}>
          {suit && <g transform="translate(430 900) scale(1.7)">{suitPanel(comic, "#4aa3df", m.t)}</g>}
          <g transform="translate(430 400)" style={{ filter: STICKER }}><path d="M-170 290 Q0 370 170 290" fill="none" {...L} strokeWidth={86} /><path d="M-170 290 Q0 370 170 290" fill="none" {...L} stroke="#cfd8e2" strokeWidth={54} /></g>
          {p.dome && <g transform="translate(430 400)"><Dome ink={INK} r={360} w={17} /></g>}
        </g>
      </svg>
    </>
  );
};

// Wikinger: Open Peep mit Helm, Pelzkragen und Gürtel
const Viking: React.FC<ActorProps> = (p) => {
  const m = useMotion(p), W = p.h * 0.56, k = W / (p.crop ? 850 : 1150), ox = p.crop ? 0 : 175, oy = p.crop ? 0 : 40;
  return (
    <>
      <Toon {...p} />
      <svg width={W} height={p.h} style={{ position: "absolute", overflow: "visible", left: m.x - W / 2 + m.dx, top: p.y - p.h + m.dy, transformOrigin: "50% 100%", scale: `${(p.flip ? -1 : 1) * m.sx * m.pop} ${m.sy * m.pop}`, rotate: `${m.rot}deg` }}>
        <g transform={`scale(${k}) translate(${ox} ${oy})`}>
          <g transform="translate(430 0)">{tunic(comic, 190, 640, 1090)}</g>
          <g transform={`translate(430 ${p.crop ? 410 : 340}) scale(2)`}>{helmet(comic)}</g>
        </g>
      </svg>
    </>
  );
};

/** Standardfigur des 2D-Comics: Mensch, Raumfahrer, Alien oder Roboter */
export const ComicActor: React.FC<ActorProps> = (p) => {
  const { t } = useMotion(p);
  if (p.species && FORM[p.species]) return <BodyActor {...p} hair="Bald" facialHair="None" fr={shell(p.species, t)} />;
  if (isViking(p.species)) return <Viking {...p} />;
  return p.species === "astronaut" || p.dome ? <Spaceman {...p} /> : <Toon {...p} />;
};
