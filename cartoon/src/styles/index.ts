// Findet alle Stile von selbst: jeder Ordner styles/<id>/ mit index.tsx (Zeichnung) und style.json (Name, Text).
import React from "react";
import type { Style } from "./types";

declare const require: any; // webpack
const files = require.context("./", true, /^\.\/[a-z0-9_]+\/index\.tsx$/);
const STYLES: Record<string, Style> = {};
for (const k of files.keys() as string[]) STYLES[k.split("/")[1]] = files(k).default;

export const getStyle = (id?: string): Style => {
  if (id && !STYLES[id]) throw new Error(`Unbekannter Stil: ${id}`);
  return STYLES[id ?? "cartoon"];
};
export const StyleContext = React.createContext<Style>({});
