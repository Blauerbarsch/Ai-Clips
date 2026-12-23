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
await browser.close({ silent: true });
const todo = at.split(",").map((t, i) => ({ t: Number(t), i, tries: 0 }));
// Jeder Arbeiter hat einen eigenen Browser und wechselt ihn alle 20 Bilder: Mit sehr vielen Seiten hängt Chrome sonst ab und zu.
await Promise.all([0, 1, 2].map(async () => {
  let own = null, used = 0;
  for (let n; (n = todo.shift()); ) {
    if (!own || used++ >= 20) { await own?.close({ silent: true }); own = await openBrowser("chrome", { browserExecutable }); used = 0; }
    try {
      await renderStill({
        composition, serveUrl, inputProps, puppeteerInstance: own, scale: Number(scale || 0.5), imageFormat: "jpeg", jpegQuality: 88, timeoutInMilliseconds: 15000,
        frame: Math.min(composition.durationInFrames - 1, Math.round(n.t * 30)), output: path.join(out, `${String(n.i).padStart(2, "0")}.jpg`),
      });
    } catch (e) {
      if (n.tries++ || !/delayRender/.test(String(e))) throw e;
      todo.push(n);
      used = 99;
    }
  }
  await own?.close({ silent: true });
}));
