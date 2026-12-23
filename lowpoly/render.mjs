// Rendert einen Low-Poly-Szenenplan zu einer stummen 1080x1920-Videospur.
// Aufruf: node render.mjs spec.json out.mp4 [--chrome /pfad/zu/chrome]
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const [specPath, outPath] = process.argv.slice(2);
const ci = process.argv.indexOf("--chrome");
const chrome = ci > 0 ? process.argv[ci + 1] : (process.env.CHROME_PATH ||
  ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"].find((p) => fs.existsSync(p)));
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));

const types = { ".html": "text/html", ".js": "text/javascript" };
const server = http.createServer((req, res) => {
  const p = path.join(here, decodeURIComponent(req.url.split("?")[0]));
  if (!p.startsWith(here) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "Content-Type": types[path.extname(p)] || "application/octet-stream" });
  fs.createReadStream(p).pipe(res);
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const port = server.address().port;

const gpu = process.env.LOWPOLY_GPU === "1";
const browser = await puppeteer.launch({
  executablePath: chrome, headless: true,
  args: gpu ? ["--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=vulkan"]
            : ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"],
});
const page = await browser.newPage();
page.on("pageerror", (e) => console.error("PAGE:", e.message));
await page.goto(`http://127.0.0.1:${port}/index.html`);
await page.waitForFunction("window.engineReady === true && typeof window.renderAt === 'function'");
await page.evaluate((s) => window.setup(s), spec);

const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(spec.fps),
  "-i", "-", "-vf", `scale=${spec.outWidth || 1080}:${spec.outHeight || 1920}:flags=lanczos`, "-c:v", "libx264",
  "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", outPath], { stdio: ["pipe", "inherit", "inherit"] });
const n = Math.ceil(spec.duration * spec.fps);
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  const url = await page.evaluate((t) => window.renderAt(t), i / spec.fps);
  const buf = Buffer.from(url.slice(url.indexOf(",") + 1), "base64");
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  if (i % 300 === 0) process.stderr.write(`  frame ${i}/${n} (${((Date.now() - t0) / 1000).toFixed(0)}s)\n`);
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await browser.close();
server.close();
