// KI-Clips (rvf/clips.py): Der Clip füllt das Bild und verdeckt die Figuren seiner Szene. Comic-Wort und Sprechblase liegen darüber.
import React from "react";
import { OffthreadVideo, Sequence, staticFile, useVideoConfig } from "remotion";
import type { Scene } from "./Auto";
import { fitSize, upper, wordColor } from "./fonts";
import { Bubble, Comic, INK, Pop, StageW } from "./kit";

// scene = Nummer der Szene im Plan, rate = Abspieltempo. Lange Szenen bestehen aus mehreren Clips hintereinander.
export type Clip = { src: string; start: number; end: number; rate: number; scene: number };

export const Clips: React.FC<{ clips: Clip[]; scenes: Scene[]; lang: string; until?: number }> = ({ clips, scenes, lang, until = Infinity }) => {
  const { fps } = useVideoConfig(), SW = React.useContext(StageW), at = (s: number) => Math.round(s * fps);
  return (
    <>
      {clips.map((c) => (
        <Sequence key={c.src} from={at(c.start)} durationInFrames={Math.max(1, at(c.end) - at(c.start))} name="KI-Clip">
          <OffthreadVideo muted src={staticFile(c.src)} playbackRate={c.rate} style={{ position: "absolute", width: SW, height: 1920, objectFit: "cover" }} />
        </Sequence>
      ))}
      {[...new Set(clips.map((c) => c.scene))].map((i) => {
        const sc = scenes[i], end = Math.min(sc.end, until), dur = end - sc.start, beat = Math.min(dur - 0.3, Math.max(0.2, (sc.beat ?? 0.5) * dur));
        const who = sc.actors.find((a) => a.id === sc.bubble_actor), right = (who?.x ?? 0) > 0;
        if (dur < 0.6 || !(sc.word || sc.bubble)) return null;
        return (
          <Sequence key={i} from={at(sc.start)} durationInFrames={Math.max(1, at(end) - at(sc.start))} name="Schrift über dem KI-Clip">
            {sc.bubble && (
              <Pop at={0.3} x={Math.max(400, Math.min(SW - 400, SW / 2 + (right ? 120 : -120)))} y={430} rot={right ? 2 : -2} wobble={1.5}>
                <Bubble w={700} h={230} tail={right ? "right" : "left"}>
                  <Comic size={fitSize(sc.bubble, sc.bubble.length > 16 ? 62 : 78, 1100, lang)} color={INK} stroke={0} style={{ textShadow: "none", whiteSpace: "normal", width: 620, lineHeight: 1.05 }}>{upper(sc.bubble, lang)}</Comic>
                </Bubble>
              </Pop>
            )}
            {sc.word && (
              <Pop at={beat} x={SW / 2 + (i % 2 ? -1 : 1) * SW * 0.06} y={sc.bubble ? 720 : 430} rot={i % 2 ? -8 : 8} wobble={6} damping={6}>
                <Comic size={fitSize(upper(sc.word, lang), 150, SW - 300, lang)} color={wordColor(i, sc.bg)}>{upper(sc.word, lang)}</Comic>
              </Pop>
            )}
          </Sequence>
        );
      })}
    </>
  );
};
