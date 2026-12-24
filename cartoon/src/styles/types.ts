// Ein Stil zeichnet denselben Szenenplan mit eigenen Bausteinen. Was fehlt, kommt aus dem 2D-Comic. Anleitung: README.md
import type React from "react";
import type { AutoProps, Scene, SceneProps } from "../Auto";
import type { Brush } from "../furniture";
import type { ToonProps } from "../kit";

// index = Platz in der Besetzung (0 = erste Figur), cast = alle Figuren der Story
export type ActorProps = ToonProps & { id: string; index: number; cast: AutoProps["cast"] };
export type BackdropProps = { bg: string; setting: string; c1: string; c2: string; floor?: string; floorY?: number; burst?: boolean; spin?: number };

export type Style = {
  Actor?: React.FC<ActorProps>;
  Backdrop?: React.FC<BackdropProps>;
  Setting?: React.FC<{ bg: string; kind: string; label?: string; floorY: number }>;
  Item?: React.FC<{ kind: string; label?: string }>;
  itemY?: number; // Höhe der Gegenstände (Mitte), sonst 1130
  Scene?: React.FC<SceneProps>; // ersetzt die ganze Szene (Figuren, Hintergrund, Wörter)
  Overlay?: React.FC; // liegt über allen Szenen, unter Untertiteln und Titelkarte (Korn, Papier, Vignette)
  Captions?: React.FC<{ words: AutoProps["words"]; from: number; hot?: RegExp | null; lang: string }>;
  TitleCard?: React.FC<{ title: string; sub: string; part?: string; end: number; lang: string }>;
  TopBar?: React.FC<{ sub: string; hideUntil: number }>;
  sounds?: Record<string, string>; // eigene Töne statt sfx_<name>.wav, "music" ersetzt die Musik (Pfade ab cartoon/public)
  brush?: Brush; // Pinsel für Dinge aus dem festen Vorrat (stock.tsx), sonst der des 2D-Comics
  viewer?: boolean; // die Hauptfigur ist der Zuschauer und nur mit den Händen im Bild (POV)
  flash?: boolean; // false = kein weißer Blitz beim Schnitt
  expand?: (scenes: Scene[]) => Scene[]; // eigene Schnittfolge
};
