// Standbilder ohne Video: node stills.mjs <props.json> <ordner> <sekunde,sekunde,...> [maßstab]
import { bundle } from "@remotion/bundler";
import { openBrowser, renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [propsFile, out, at, scale] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsFile, "utf8"));
const chrome = process.env.REMOTION_CHROME || "/usr/bin/google-chrome";
const browserExecutable = fs.existsSync(chrome) ? chrome : null;
const serveUrl = await bundle({ entryPoint: path.join(here, "src", "index.ts"), publicDir: path.join(here, "public") });
const browser = await openBrowser("chrome", { browserExecutable });
const composition = await selectComposition({ serveUrl, id: "AutoStory", inputProps, puppeteerInstance: browser });
const todo = at.split(",").map(Number).map((s, i) => [s, i]);
await Promise.all([0, 1, 2].map(async () => {
  for (let n; (n = todo.shift()); ) {
    await renderStill({
      composition, serveUrl, inputProps, puppeteerInstance: browser, scale: Number(scale || 0.5), imageFormat: "jpeg", jpegQuality: 88,
      frame: Math.min(composition.durationInFrames - 1, Math.round(n[0] * 30)), output: path.join(out, `${String(n[1]).padStart(2, "0")}.jpg`),
    });
  }
}));
await browser.close({ silent: true });
