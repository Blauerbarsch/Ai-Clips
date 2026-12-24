// Schriften für alle Sprachen. „Luckiest“ kann nur westeuropäische Buchstaben, jede andere Schrift bekommt eine eigene,
// ähnlich dicke Comic-Schrift (alle OFL, aus npm-Paketen, also ohne Internet beim Rendern).
// Die Komponenten benutzen überall „var(--comic, Luckiest)“, gesetzt wird das einmal in AutoStory.
import React from "react";
import { loadFont } from "@remotion/fonts";
import { continueRender, delayRender, staticFile } from "remotion";
import "@fontsource/baloo-2/800.css";
import "@fontsource/baloo-bhai-2/800.css";
import "@fontsource/baloo-bhaijaan-2/800.css";
import "@fontsource/baloo-chettan-2/800.css";
import "@fontsource/baloo-da-2/800.css";
import "@fontsource/baloo-tamma-2/800.css";
import "@fontsource/baloo-tammudu-2/800.css";
import "@fontsource/baloo-thambi-2/800.css";
import "@fontsource/dela-gothic-one/400.css";
import "@fontsource/jua/400.css";
import "@fontsource/noto-sans/900.css";
import "@fontsource/noto-sans-sinhala/900.css";
import "@fontsource/rubik/900.css";
import "@fontsource-variable/noto-sans-sc/index.css";

loadFont({ family: "Luckiest", url: staticFile("luckiest.woff2") });

const BY_FONT: Record<string, string> = {
  "Baloo 2": "cs et hr hu lt lv pl ro sk sl tr cy vi hi mr ne",
  "Baloo Bhaijaan 2": "ar fa",
  "Baloo Bhai 2": "gu", "Baloo Chettan 2": "ml", "Baloo Da 2": "bn", "Baloo Tamma 2": "kn",
  "Baloo Tammudu 2": "te", "Baloo Thambi 2": "ta",
  "Noto Sans": "el", "Dela Gothic One": "ja", Jua: "ko", "Noto Sans Sinhala": "si", Rubik: "bg kk ru uk",
  "Noto Sans SC Variable": "zh",
};
const FONT: Record<string, string> = {};
for (const [name, langs] of Object.entries(BY_FONT)) for (const l of langs.split(" ")) FONT[l] = name;

export const isRtl = (lang: string) => ["ar", "fa"].includes(lang);
export const upper = (text: string, lang: string) => text.toLocaleUpperCase(lang === "no" ? "nb" : lang);
export const comicFamily = (lang: string) =>
  FONT[lang] ? `"${FONT[lang]}", Luckiest` : "Luckiest";

// Abstand zwischen Buchstaben nur dort, wo Buchstaben einzeln stehen (nicht bei Arabisch, Hindi …)
const SPACED = /^(Luckiest|"Baloo 2"|"Dela|"Jua|"Rubik|"Noto Sans"|"Noto Sans SC)/;
export const fontVars = (lang: string) => ({
  "--comic": comicFamily(lang),
  "--comic-dir": isRtl(lang) ? "rtl" : "ltr",
  "--comic-weight": lang === "zh" ? 900 : 400,
  "--comic-line": isRtl(lang) || BY_FONT["Baloo Tammudu 2"] === lang || lang === "vi" ? 1.25 : 1.05,
  "--comic-gap": SPACED.test(comicFamily(lang)) && !["hi", "mr", "ne"].includes(lang) ? "2px" : "0px",
}) as React.CSSProperties;

let ctx: CanvasRenderingContext2D | null = null;
/** Größte Schriftgröße bis max, mit der der Text in eine Zeile der Breite width passt. */
/** Wie weit ein Comic-Wort der Größe size höchstens von der Mitte weg darf, damit es auch beim Aufploppen
 *  (Feder schießt über, Wort ist gedreht) ganz im Bild bleibt. Gleiche Rechnung wie in sprite3d.tsx. */
export const wordShift = (word: string, size: number, lang: string, SW: number, max: number) => {
  const room = word ? (size / fitSize(word, 9999, 100, lang)) * 100 * 0.68 + 80 : 0;
  return Math.max(0, Math.min(max, SW / 2 - room));
};

/** Farbe für Comic-Wörter; Rot nicht auf rotem oder orangem Grund. */
export const wordColor = (idx: number, bg?: string) => {
  const c = ["#ffea00", "#fff", "#ff5252", "#5ec8ff"][idx % 4];
  return c === "#ff5252" && /red|orange|pink/.test(bg ?? "") ? "#fff" : c;
};

export const fitSize = (text: string, max: number, width: number, lang: string) => {
  ctx = ctx ?? document.createElement("canvas").getContext("2d");
  if (!ctx || !text) return max;
  ctx.font = `900 100px ${comicFamily(lang)}`;
  const w = Math.max(...text.split("\n").map((line) => ctx!.measureText(line).width + line.length * 2));
  return Math.min(max, Math.floor((width / w) * 100));
};

/** Lange Texte an der Lücke, die der Mitte am nächsten ist, auf zwei Zeilen verteilen. */
export const twoLines = (text: string, max: number) => {
  const gaps = [...text.matchAll(/ /g)].map((m) => m.index!);
  if (text.length <= max || !gaps.length) return text;
  const cut = gaps.reduce((a, b) => (Math.abs(b - text.length / 2) < Math.abs(a - text.length / 2) ? b : a));
  return text.slice(0, cut) + "\n" + text.slice(cut + 1);
};

/** Wartet mit dem Rendern, bis die Schrift für genau diese Texte geladen ist. false = noch nicht so weit. */
export const useFonts = (lang: string, texts: unknown) => {
  const [handle] = React.useState(() => delayRender("Schriften laden"));
  const [ready, setReady] = React.useState(false);
  React.useEffect(() => {
    const all = JSON.stringify(texts);
    const chars = Array.from(new Set(all + upper(all, lang))).join("");
    Promise.all(["Luckiest", ...comicFamily(lang).split(", ")].map((f) => document.fonts.load(`900 40px ${f}`, chars)))
      .catch((e) => console.error("Schrift fehlt", e))
      .then(() => { setReady(true); continueRender(handle); });
  }, []);
  return ready;
};

/** Schild über der Story: „r/tifu“, oder ein freier Name, wenn er Leerzeichen hat (zum Beispiel „Was wäre, wenn“) */
export const channelTag = (sub?: string) => (sub?.includes(" ") ? sub : `r/${sub || "stories"}`);
