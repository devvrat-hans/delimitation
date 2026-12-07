// Renders the social card to site/assets/og.png (1200x630): node og.mjs
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url"; import puppeteer from "puppeteer-core";
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, "..");
const types = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(new URL(req.url, "http://x").pathname));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": types[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(res);
}).listen(0);
const browser = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
const page = await browser.newPage();
await page.setViewport({ width: 2400, height: 1260 });
page.on("pageerror", (e) => { console.error("page error:", e.message); process.exit(1); });
await page.goto(`http://localhost:${server.address().port}/video/index.html`, { waitUntil: "networkidle0" });
await page.evaluate(() => window.VIDEO.ready);
await page.evaluate(() => window.VIDEO.og());
const big = path.join(here, "out", "og@2x.png");
fs.mkdirSync(path.dirname(big), { recursive: true });
await page.screenshot({ path: big, clip: { x: 0, y: 0, width: 2400, height: 1260 } });
await browser.close(); server.close();
const out = path.join(root, "site", "assets", "og.png");
execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", big, "-vf", "scale=1200:630:flags=lanczos", out]);
console.log("wrote", out);
