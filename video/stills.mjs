// Saves single frames for review: node stills.mjs 1.5 12 20 ...
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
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
await page.setViewport({ width: 1920, height: 1080 });
page.on("pageerror", (e) => console.error("page error:", e.message));
await page.goto(`http://localhost:${server.address().port}/video/index.html`, { waitUntil: "networkidle0" });
await page.evaluate(() => window.VIDEO.ready);
const dir = process.env.OUT || path.join(here, "out", "stills"); fs.mkdirSync(dir, { recursive: true });
for (const t of process.argv.slice(2)) {
  await page.evaluate((t) => window.VIDEO.render(t), +t);
  await page.screenshot({ path: path.join(dir, `t${String(t).padStart(5, "0")}.jpg`), type: "jpeg", quality: 85 });
}
await browser.close(); server.close(); console.log("ok", dir);
