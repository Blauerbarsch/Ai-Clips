// Rendert die Komposition AutoStory mit Fortschrittsmeldungen (eine JSON-Zeile pro Schritt).
// Aufruf: node render.mjs <props.json> <out.mp4> [concurrency]
// Steht in den props "stills": [{at, out}], entstehen statt des Videos nur diese Bilder (Startbilder für KI-Clips, rvf/clips.py).
import { bundle } from "@remotion/bundler";
import { ensureBrowser, renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [propsFile, out, conc] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsFile, "utf8"));
const say = (o) => process.stdout.write(JSON.stringify(o) + "\n");
// Wie remotion.config.ts: eigener Chrome nur, wenn vorhanden; sonst Remotions Headless-Shell.
const chrome = process.env.REMOTION_CHROME || "/usr/bin/google-chrome";
const browserExecutable = fs.existsSync(chrome) ? chrome : null;
// Jeder Lauf legt eine Kopie von public/ (über 100 MB) in /tmp an. Die muss am Ende weg, sonst füllt sich der Speicher.
let bundleDir = null;
const cleanup = () => {
  if (bundleDir) {
    try { fs.rmSync(bundleDir, { recursive: true, force: true }); } catch {}
    bundleDir = null;
  }
};
const fail = (e) => {
  say({ step: "error", error: String(e && e.stack ? e.stack : e).slice(0, 3000) });
  cleanup();
  process.exit(1);
};
for (const sig of ["SIGTERM", "SIGINT", "SIGHUP"]) process.on(sig, () => { cleanup(); process.exit(130); });
process.on("uncaughtException", fail);
process.on("unhandledRejection", fail);

try {
  say({ step: "browser", pct: 0 });
  await ensureBrowser({ browserExecutable });
  say({ step: "bundle", pct: 0 });
  const serveUrl = await bundle({
    entryPoint: path.join(here, "src", "index.ts"),
    publicDir: path.join(here, "public"),
    onProgress: (p) => say({ step: "bundle", pct: p }),
  });
  bundleDir = serveUrl;
  say({ step: "bundled", dir: serveUrl });   // factory.py räumt den Ordner auch dann weg, wenn dieser Prozess hart beendet wird
  const composition = await selectComposition({ serveUrl, id: "AutoStory", inputProps, browserExecutable });
  if (inputProps.stills) {
    for (const [i, s] of inputProps.stills.entries()) {
      say({ step: "render", pct: Math.floor((100 * i) / inputProps.stills.length) });
      const frame = Math.min(composition.durationInFrames - 1, Math.round(s.at * composition.fps));
      await renderStill({ composition, serveUrl, frame, output: s.out, inputProps, browserExecutable });
    }
    cleanup();
    say({ step: "done", pct: 100 });
    process.exit(0);
  }
  say({ step: "render", pct: 0, frames: composition.durationInFrames });
  let last = -1;
  await renderMedia({
    composition, serveUrl, codec: "h264", crf: 20, outputLocation: out, inputProps, browserExecutable,
    concurrency: conc ? Number(conc) : null,
    onProgress: ({ progress, renderedFrames, encodedFrames }) => {
      const pct = Math.floor(progress * 100);
      if (pct !== last) {
        last = pct;
        say({ step: "render", pct, rendered: renderedFrames, encoded: encodedFrames, frames: composition.durationInFrames });
      }
    },
  });
  cleanup();
  say({ step: "done", pct: 100 });
} catch (e) {
  fail(e);
}
