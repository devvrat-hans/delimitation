/* Same votes, different lines: motion-graphics summary.
 *
 * Every frame is drawn by render(t) from the project's published data
 * (site/data/*.json). No number in this video is typed in by hand except the
 * fixed thresholds of the 824-seat House (majority 413, two-thirds 550).
 * render(t) is deterministic, so render.mjs can step through it frame by frame.
 */
"use strict";

const W = 1920, H = 1080;
const cv = document.getElementById("c");
const ctx = cv.getContext("2d");

const C = {
  bg: "#0a0d13", bg2: "#121722", line: "#252b37", ink: "#f3f4f7", ink2: "#a3a9b4", ink3: "#646b78",
  nda: "#ef6a28", india: "#3a8df0", oth: "#8d8d8d", nodata: "#1b202a",
};
const BLOC = { N: C.nda, I: C.india, O: C.oth };
const FIG = "Figtree", MONO = "'JetBrains Mono'";

// ---------------------------------------------------------------- helpers
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, u) => a + (b - a) * u;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const E = {
  out: (u) => 1 - Math.pow(1 - u, 3),
  expo: (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u)),
  inOut: (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2),
  in: (u) => u * u * u,
  back: (u) => { const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); },
};
const fmt = (n) => Math.round(n).toLocaleString("en-IN");

function font(size, weight = 500, fam = FIG) { return `${weight} ${size}px ${fam}`; }

function text(str, x, y, o = {}) {
  ctx.save();
  ctx.globalAlpha *= o.alpha ?? 1;
  ctx.font = font(o.size ?? 40, o.weight ?? 500, o.fam ?? FIG);
  ctx.fillStyle = o.color ?? C.ink;
  ctx.textAlign = o.align ?? "left";
  ctx.textBaseline = o.base ?? "alphabetic";
  ctx.letterSpacing = `${o.ls ?? 0}px`;
  ctx.fillText(str, x, y);
  ctx.restore();
}
function measure(str, size, weight = 500, fam = FIG, ls = 0) {
  ctx.save();
  ctx.font = font(size, weight, fam);
  ctx.letterSpacing = `${ls}px`;
  const w = ctx.measureText(str).width;
  ctx.restore();
  return w;
}

/* Word-by-word reveal from below a mask line, with a quick exit.
 * parts: [{s: "Same", color}] or a plain string. */
function reveal(str, x, y, t, t0, o = {}) {
  const size = o.size ?? 100, weight = o.weight ?? 600, stagger = o.stagger ?? 0.06, dur = o.dur ?? 0.55;
  const words = Array.isArray(str) ? str : str.split(" ").map((s) => ({ s }));
  const space = measure(" ", size, weight);
  const total = words.reduce((w, p) => w + measure(p.s, size, weight, FIG, o.ls ?? 0), 0) + space * (words.length - 1);
  let cx = o.align === "center" ? x - total / 2 : o.align === "right" ? x - total : x;
  const out = o.out != null ? E.in(seg(t, o.out, o.out + 0.35)) : 0;
  words.forEach((p, i) => {
    const u = E.expo(seg(t, t0 + i * stagger, t0 + i * stagger + dur));
    const w = measure(p.s, size, weight, FIG, o.ls ?? 0);
    if (u > 0 && out < 1) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(cx - 10, y - size * 1.05, w + 20, size * 1.35);
      ctx.clip();
      const dy = (1 - u) * size * 1.1 - out * size * 1.1;
      text(p.s, cx, y + dy, { size, weight, color: p.color ?? o.color ?? C.ink, alpha: o.alpha ?? 1, ls: o.ls ?? 0 });
      ctx.restore();
    }
    cx += w + space;
  });
  return total;
}

// fade + rise for small copy
function fadeText(str, x, y, t, t0, o = {}) {
  const u = E.out(seg(t, t0, t0 + (o.dur ?? 0.45)));
  const out = o.out != null ? seg(t, o.out, o.out + 0.3) : 0;
  const a = u * (1 - out);
  if (a <= 0) return;
  text(str, x, y + (1 - u) * 24 - out * 14, { ...o, alpha: a * (o.alpha ?? 1) });
}

function pill(str, x, y, t, t0, o = {}) {
  const u = E.out(seg(t, t0, t0 + 0.4));
  const out = o.out != null ? seg(t, o.out, o.out + 0.3) : 0;
  const a = u * (1 - out);
  if (a <= 0) return;
  const size = o.size ?? 22, ls = 3;
  const w = measure(str, size, 600, MONO, ls) - ls + 36 + ls;
  const x0 = o.align === "center" ? x - w / 2 : x;
  ctx.save();
  ctx.globalAlpha = a;
  ctx.beginPath();
  ctx.roundRect(x0, y - size - 12, w, size + 24, (size + 24) / 2);
  ctx.fillStyle = o.fill ?? "rgba(255,255,255,0.06)";
  ctx.fill();
  ctx.strokeStyle = o.stroke ?? "rgba(255,255,255,0.14)";
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.restore();
  // centre the caps optically in the box: box centre is y - size / 2
  text(str, x0 + 18 + ls / 2, y - size / 2 + size * 0.36, { size, weight: 600, fam: MONO, color: o.color ?? C.ink2, ls, alpha: a });
}

// ---------------------------------------------------------------- data
let D = null;
async function load() {
  const j = (f) => fetch(`../site/data/${f}`).then((r) => r.json());
  const [res, india, neutral, best, worst] = await Promise.all([
    j("results.json"), j("india.json"), j("map_neutral_s824.json"), j("map_best_s824.json"), j("map_worst_s824.json"),
  ]);
  const rewind = (f) => {
    const g = f.geometry; if (!g) return f;
    const fix = (rings) => { if (d3.geoArea({ type: "Polygon", coordinates: rings }) > 2 * Math.PI) rings.forEach((r) => r.reverse()); };
    if (g.type === "Polygon") fix(g.coordinates);
    if (g.type === "MultiPolygon") g.coordinates.forEach(fix);
    return f;
  };
  const feats = (topo, name) => topojson.feature(topo, topo.objects[name ?? Object.keys(topo.objects)[0]]).features.map(rewind);
  const outline = feats(india, "outline");
  const proj = d3.geoConicConformal().parallels([12, 28]).rotate([-80, 0])
    .fitExtent([[1010, 70], [1850, 1010]], { type: "FeatureCollection", features: outline });
  const path = d3.geoPath(proj);
  const P = (g) => new Path2D(path(g));
  const seatsOf = (topo) => feats(topo).map((f) => ({ p: P(f), w: f.properties.w }));
  const nat = (plan, round = "1") => res.national.find((d) => d.scenario === "s824" && d.plan === plan && String(d.round) === round);
  const planName = { neutral: "neutral map", best: "best-case gerrymander for NDA", worst: "worst-case gerrymander for NDA" };
  const tally = {};
  for (const k of ["neutral", "best", "worst"]) {
    tally[k] = { r: [1, 2, 3].map((r) => nat(planName[k], String(r))) };
  }
  // the seat counts in the map files must match the published table
  const maps = { neutral: seatsOf(neutral), best: seatsOf(best), worst: seatsOf(worst) };
  for (const k of ["neutral", "best", "worst"]) {
    const n = maps[k].filter((s) => s.w === "N").length;
    if (n !== tally[k].r[0].NDA) throw new Error(`map ${k}: ${n} NDA seats vs table ${tally[k].r[0].NDA}`);
  }
  const ens = res.ensembles.s824;
  const hist = Object.entries(ens.NDA).map(([k, v]) => [+k, v]);
  const sr = res.state_ranges.s824;
  const names = Object.fromEntries(res.states.map((s) => [s.code, s.name]));
  const top = [...sr].sort((a, b) => b.swing - a.swing).slice(0, 5).map((d) => ({ ...d, name: names[d.code] }));
  const rob = res.robustness;
  const pcRange = rob.filter((r) => r.variant === "pc").map((r) => r.spread_NDA);
  const mainRange = rob.filter((r) => r.variant === "main").map((r) => r.spread_NDA);
  // hatch for areas with no census data
  const hc = document.createElement("canvas"); hc.width = hc.height = 8;
  const h = hc.getContext("2d");
  h.fillStyle = C.nodata; h.fillRect(0, 0, 8, 8);
  h.strokeStyle = "#39404d"; h.lineWidth = 1.4; h.beginPath(); h.moveTo(0, 8); h.lineTo(8, 0); h.stroke();
  D = {
    res, maps, tally, hist, ensN: ens.n, top, pcRange, mainRange,
    outline: outline.map(P), nodata: feats(india, "nodata").map(P),
    mesh: new Path2D(path(topojson.mesh(india, india.objects.states))),
    hatch: ctx.createPattern(hc, "repeat"),
    votes: res.votes,
    rounds: (k) => tally[k].r.map((d) => d.NDA),
    seats: (k) => tally[k].r[0],
  };
  for (const k of ["neutral", "best", "worst"]) D[k] = tally[k].r[0];
  const ac = res.national.find((d) => d.plan === "actual 2024 map");
  D.actual = ac;
  return D;
}

// ---------------------------------------------------------------- map drawing
function drawBase(alpha) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = C.bg2;
  D.outline.forEach((p) => ctx.fill(p));
  ctx.fillStyle = D.hatch;
  D.nodata.forEach((p) => ctx.fill(p));
  ctx.restore();
}
function drawSeats(key, alpha, clip) {
  ctx.save();
  if (clip) { ctx.beginPath(); clip(); ctx.clip(); }
  ctx.globalAlpha = alpha;
  for (const s of D.maps[key]) { ctx.fillStyle = BLOC[s.w]; ctx.fill(s.p); }
  ctx.strokeStyle = "rgba(10,13,19,0.55)";
  ctx.lineWidth = 0.6;
  for (const s of D.maps[key]) ctx.stroke(s.p);
  ctx.restore();
}
function drawLines(alpha, meshAlpha = 1, draw = 1) {
  ctx.save();
  ctx.globalAlpha = alpha * meshAlpha;
  ctx.strokeStyle = "rgba(10,13,19,0.9)";
  ctx.lineWidth = 1.6;
  ctx.stroke(D.mesh);
  ctx.globalAlpha = alpha;
  ctx.fillStyle = D.hatch;
  D.nodata.forEach((p) => ctx.fill(p));
  ctx.strokeStyle = "rgba(243,244,247,0.55)";
  ctx.lineWidth = 1.4;
  D.outline.forEach((p) => ctx.stroke(p));
  ctx.restore();
}
// a diagonal wipe that "redraws the lines"
function wipeClip(x) {
  return () => { ctx.moveTo(0, 0); ctx.lineTo(x + 160, 0); ctx.lineTo(x - 160, H); ctx.lineTo(0, H); ctx.closePath(); };
}
function wipeLine(x, a) {
  if (a <= 0) return;
  ctx.save();
  ctx.globalAlpha = a;
  const g = ctx.createLinearGradient(x - 40, 0, x + 40, 0);
  g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(0.5, "rgba(255,255,255,0.9)"); g.addColorStop(1, "rgba(255,255,255,0)");
  ctx.strokeStyle = g; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(x + 160, 0); ctx.lineTo(x - 160, H); ctx.stroke();
  ctx.restore();
}

// ---------------------------------------------------------------- seat bar
function seatBar(x, y, w, n, ind, oth, a, t) {
  if (a <= 0) return;
  ctx.save();
  ctx.globalAlpha = a;
  const h = 26, sx = (v) => x + (w * v) / 824;
  ctx.beginPath(); ctx.roundRect(x, y, w, h, 6); ctx.fillStyle = "rgba(255,255,255,0.06)"; ctx.fill();
  ctx.save(); ctx.beginPath(); ctx.roundRect(x, y, w, h, 6); ctx.clip();
  ctx.fillStyle = C.nda; ctx.fillRect(x, y, sx(n) - x, h);
  ctx.fillStyle = C.oth; ctx.fillRect(sx(n) + 2, y, (w * oth) / 824 - 2, h);
  ctx.fillStyle = C.india; ctx.fillRect(x + w - (w * ind) / 824 + 2, y, (w * ind) / 824, h);
  ctx.restore();
  for (const [v, lab] of [[413, "MAJORITY 413"], [550, "TWO-THIRDS 550"]]) {
    ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(sx(v), y - 12); ctx.lineTo(sx(v), y + h + 12); ctx.stroke();
    const hit = n >= v, left = v === 413;
    text(lab, sx(v) + (left ? -8 : 8), y + h + 40, { size: 17, weight: 600, fam: MONO, color: hit ? C.ink : C.ink3, align: left ? "right" : "left", ls: 1.5 });
  }
  ctx.restore();
}

// ---------------------------------------------------------------- scenes
const T = {
  hook: [0, 3.3], bill: [3.3, 7.3], fix: [7.3, 11.3], neutral: [11.3, 17.0], best: [17.0, 22.2], worst: [22.2, 27.4],
  gap: [27.4, 31.6], hist: [31.6, 37.0], states: [37.0, 41.4], checks: [41.4, 46.0], limits: [46.0, 50.6], end: [50.6, 55.5],
};
const DURATION = 55.5;

function background(t) {
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, W, H);
  // slow drifting glows in the two bloc colours
  const gx = 1350 + Math.sin(t * 0.35) * 160, gy = 420 + Math.cos(t * 0.28) * 120;
  let g = ctx.createRadialGradient(gx, gy, 0, gx, gy, 900);
  g.addColorStop(0, "rgba(239,106,40,0.10)"); g.addColorStop(1, "rgba(239,106,40,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const bx = 420 + Math.cos(t * 0.3) * 180, by = 760 + Math.sin(t * 0.4) * 100;
  g = ctx.createRadialGradient(bx, by, 0, bx, by, 900);
  g.addColorStop(0, "rgba(58,141,240,0.09)"); g.addColorStop(1, "rgba(58,141,240,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  // dot grid
  ctx.fillStyle = "rgba(255,255,255,0.045)";
  for (let x = 40; x < W; x += 48) for (let y = 40; y < H; y += 48) ctx.fillRect(x, y, 2, 2);
}

function chrome(t) {
  // brand top-left, progress bottom
  const a = seg(t, 0.2, 0.8) * (1 - seg(t, T.end[0] - 0.2, T.end[0] + 0.3));
  if (a > 0) {
    ctx.save(); ctx.globalAlpha = a;
    const mx = 120, my = 74;
    ctx.strokeStyle = C.ink; ctx.lineWidth = 3; ctx.lineJoin = "round"; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(mx, my + 10); ctx.lineTo(mx + 9, my - 9); ctx.lineTo(mx + 17, my + 3); ctx.lineTo(mx + 23, my - 4); ctx.lineTo(mx + 30, my + 10); ctx.stroke();
    text("SAME VOTES, DIFFERENT LINES", mx + 46, my + 8, { size: 18, weight: 600, fam: MONO, color: C.ink2, ls: 3 });
    ctx.restore();
  }
  ctx.fillStyle = "rgba(255,255,255,0.08)"; ctx.fillRect(0, H - 6, W, 6);
  ctx.fillStyle = C.ink; ctx.fillRect(0, H - 6, (W * t) / DURATION, 6);
}

function footnote(str, t, t0, t1) {
  const a = seg(t, t0, t0 + 0.4) * (1 - seg(t, t1 - 0.3, t1));
  if (a > 0) text(str, 120, H - 46, { size: 18, weight: 500, fam: MONO, color: C.ink3, alpha: a, ls: 0.5 });
}

function sceneHook(t) {
  const [a, b] = T.hook;
  if (t < a || t > b + 0.4) return;
  reveal("Same votes.", W / 2, 480, t, 0.15, { size: 150, weight: 700, align: "center", out: b - 0.35 });
  reveal([{ s: "Different" }, { s: "lines.", color: C.nda }], W / 2, 660, t, 0.85, { size: 150, weight: 700, align: "center", out: b - 0.3 });
  fadeText("A simulation of India's 2026 delimitation", W / 2, 790, t, 1.6, { size: 34, weight: 500, color: C.ink2, align: "center", out: b - 0.3 });
}

function sceneBill(t) {
  const [a, b] = T.bill;
  if (t < a || t > b + 0.4) return;
  pill("THE CONSTITUTION (132ND AMENDMENT) BILL, 2026", W / 2, 300, t, a + 0.1, { align: "center", out: b - 0.3 });
  const u = E.inOut(seg(t, a + 0.7, a + 2.2));
  const n = Math.round(lerp(543, 824, u));
  const out = E.in(seg(t, b - 0.35, b));
  const s = 1 + 0.05 * Math.sin(Math.PI * seg(t, a + 2.1, a + 2.6));
  const ap = E.out(seg(t, a + 0.25, a + 0.75)) * (1 - out);
  ctx.save();
  ctx.translate(W / 2, 620 - out * 40); ctx.scale(s, s);
  text(String(n), 0, 0, { size: 300, weight: 700, align: "center", alpha: ap, color: u >= 1 ? C.ink : C.ink });
  ctx.restore();
  fadeText("543", W / 2 - 560, 620, t, a + 0.3, { size: 90, weight: 600, color: C.ink3, align: "center", out: b - 0.3 });
  fadeText("→", W / 2 - 400, 600, t, a + 0.5, { size: 80, weight: 500, color: C.ink3, align: "center", out: b - 0.3 });
  fadeText("Lok Sabha seats. Every constituency to be redrawn.", W / 2, 760, t, a + 1.3, { size: 40, weight: 500, color: C.ink2, align: "center", out: b - 0.3 });
  fadeText("Each state's seat count is fixed. Only the boundaries are open.", W / 2, 820, t, a + 1.9, { size: 30, weight: 500, color: C.ink3, align: "center", out: b - 0.3 });
}

function sceneFix(t) {
  const [a, b] = T.fix;
  if (t < a || t > b + 0.5) return;
  reveal("What if every 2024 vote", 120, 430, t, a + 0.1, { size: 84, weight: 700, out: b - 0.3 });
  reveal("stayed exactly where", 120, 530, t, a + 0.35, { size: 84, weight: 700, out: b - 0.3 });
  reveal("it was cast…", 120, 630, t, a + 0.6, { size: 84, weight: 700, out: b - 0.3 });
  reveal([{ s: "and" }, { s: "only" }, { s: "the" }, { s: "lines", color: C.nda }, { s: "moved?", color: C.nda }], 120, 760, t, a + 1.6, { size: 84, weight: 700, out: b - 0.3 });
  fadeText("13,331 building blocks of 2011 population · 2024 votes from the Election Commission", 120, 850, t, a + 2.3, { size: 26, weight: 500, fam: MONO, color: C.ink3, out: b - 0.3 });
}

// map layer for the three map scenes (and its entrance in sceneFix)
function mapLayer(t) {
  const a0 = T.fix[0] + 0.8;
  if (t < a0 || t > T.gap[0] + 0.8) return;
  const appear = E.out(seg(t, a0, a0 + 1.2));
  const leave = E.inOut(seg(t, T.gap[0], T.gap[0] + 0.7));
  const alpha = appear * (1 - leave);
  if (alpha <= 0) return;
  ctx.save();
  // gentle push-in during the map scenes
  const z = 1 + 0.035 * seg(t, T.neutral[0], T.worst[1]) - 0.04 * (1 - appear);
  ctx.translate(1430, 540); ctx.scale(z, z); ctx.translate(-1430, -540);
  drawBase(alpha);
  // neutral -> best -> worst, each arriving with a diagonal wipe
  const wipes = [["neutral", T.neutral[0] + 0.1], ["best", T.best[0] + 0.1], ["worst", T.worst[0] + 0.1]];
  let shown = null;
  for (const [k, w0] of wipes) {
    const u = E.inOut(seg(t, w0, w0 + 0.9));
    if (u <= 0) break;
    const x = lerp(900, 2100, u);
    drawSeats(k, alpha, u < 1 ? wipeClip(x) : null);
    if (u < 1) wipeLine(x, alpha * Math.sin(Math.PI * u));
    shown = k;
  }
  drawLines(alpha, shown ? 1 : 0.6);
  ctx.restore();
}

function mapPanel(t, key, a, b, o) {
  if (t < a || t > b + 0.4) return;
  const out = b - 0.3;
  pill(o.tag, 120, 250, t, a + 0.15, { out, color: o.tagColor ?? C.ink2, stroke: o.tagStroke });
  // counter
  const from = o.from ?? D[key].NDA, to = D[key].NDA;
  const u = E.inOut(seg(t, a + 0.25, a + 1.25));
  const n = Math.round(lerp(from, to, u));
  const ap = E.out(seg(t, a + 0.05, a + 0.4)) * (1 - seg(t, out, out + 0.3));
  text(String(n), 112, 520, { size: 230, weight: 700, color: C.ink, alpha: ap });
  text("NDA SEATS OF 824", 124, 580, { size: 24, weight: 600, fam: MONO, color: C.ink2, alpha: ap, ls: 3 });
  const pf = o.prev ? D[o.prev] : D[key];
  seatBar(124, 640, 720, lerp(pf.NDA, D[key].NDA, u), lerp(pf.INDIA, D[key].INDIA, u), lerp(pf.OTHERS, D[key].OTHERS, u), ap);
  reveal(o.head, 124, 830, t, a + 0.9, { size: 52, weight: 700, out });
  fadeText(o.sub, 124, 890, t, a + 1.4, { size: 28, weight: 500, color: C.ink2, out });
  if (o.sub2) fadeText(o.sub2, 124, 934, t, a + 1.6, { size: 28, weight: 500, color: C.ink2, out });
}

function sceneGap(t) {
  const [a, b] = T.gap;
  if (t < a || t > b + 0.4) return;
  const lo = Math.min(...D.mainRange), hi = Math.max(...D.mainRange);
  const r = D.rounds("best").map((v, i) => v - D.rounds("worst")[i]);
  const u = E.expo(seg(t, a + 0.3, a + 1.5));
  const n = Math.round(lerp(0, r[0], u));
  const out = E.in(seg(t, b - 0.35, b));
  const s = lerp(0.85, 1, E.back(seg(t, a + 0.25, a + 0.8)));
  ctx.save();
  ctx.translate(W / 2, 560 - out * 50); ctx.scale(s, s);
  text(String(n), 0, 0, { size: 330, weight: 800, align: "center", alpha: seg(t, a + 0.25, a + 0.5) * (1 - out) });
  ctx.restore();
  reveal("seats decided by where the lines go.", W / 2, 700, t, a + 1.0, { size: 64, weight: 700, align: "center", out: b - 0.35 });
  fadeText(`Best case ${D.best.NDA} − worst case ${D.worst.NDA}, same votes. Across 3 rounds: ${lo} to ${hi}.`, W / 2, 790, t, a + 1.7, { size: 32, weight: 500, color: C.ink2, align: "center", out: b - 0.3 });
  pill("NOT ONE VOTE CHANGED", W / 2, 215, t, a + 0.1, { align: "center", out: b - 0.3, color: C.nda, stroke: "rgba(239,106,40,0.6)", fill: "rgba(239,106,40,0.08)" });
}

function sceneHist(t) {
  const [a, b] = T.hist;
  if (t < a || t > b + 0.4) return;
  const out = b - 0.3, fo = 1 - seg(t, out, out + 0.3);
  pill("HOW UNUSUAL IS THAT?", 120, 210, t, a + 0.05, { out });
  reveal(`${fmt(D.ensN)} random neutral maps agree closely.`, 120, 320, t, a + 0.15, { size: 60, weight: 700, out });
  reveal([{ s: "The" }, { s: "gerrymanders" }, { s: "land" }, { s: "far" }, { s: "outside." }], 120, 395, t, a + 0.55, { size: 60, weight: 700, color: C.ink2, out });
  const x0 = 160, x1 = 1760, y0 = 860, hMax = 330;
  const x = (v) => x0 + ((v - 300) / 300) * (x1 - x0);
  const maxC = Math.max(...D.hist.map((d) => d[1]));
  ctx.save(); ctx.globalAlpha = fo * seg(t, a + 0.3, a + 0.7);
  ctx.strokeStyle = C.line; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y0); ctx.stroke();
  for (let v = 300; v <= 600; v += 50) text(String(v), x(v), y0 + 40, { size: 20, weight: 500, fam: MONO, color: C.ink3, align: "center" });
  for (const [v, lab] of [[413, "MAJORITY 413"], [550, "TWO-THIRDS 550"]]) {
    ctx.setLineDash([6, 8]); ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.beginPath(); ctx.moveTo(x(v), y0); ctx.lineTo(x(v), 470); ctx.stroke(); ctx.setLineDash([]);
    text(lab, x(v) + 10, y0 + 78, { size: 17, weight: 600, fam: MONO, color: C.ink2, ls: 1 });
  }
  ctx.restore();
  // histogram bars grow in
  D.hist.forEach(([v, c], i) => {
    const u = E.out(seg(t, a + 0.6 + i * 0.018, a + 1.1 + i * 0.018));
    const hh = (hMax * c) / maxC * u;
    ctx.save(); ctx.globalAlpha = fo;
    ctx.fillStyle = "rgba(243,244,247,0.78)";
    ctx.fillRect(x(v) - 2.6, y0 - hh, 5.2, hh);
    ctx.restore();
  });
  const lo = D.hist[0][0], hi = D.hist[D.hist.length - 1][0];
  fadeText(`neutral maps: ${lo}–${hi}`, x((lo + hi) / 2), y0 - hMax - 26, t, a + 1.3, { size: 22, weight: 600, fam: MONO, color: C.ink, align: "center", out });
  // the two gerrymanders shoot out to their positions
  for (const [k, col, t0, lab] of [["worst", C.india, a + 1.8, "worst for NDA"], ["best", C.nda, a + 2.1, "best for NDA"]]) {
    const u = E.expo(seg(t, t0, t0 + 0.8));
    if (u <= 0) continue;
    const vx = lerp(x(D.neutral.NDA), x(D[k].NDA), u);
    ctx.save(); ctx.globalAlpha = fo;
    ctx.strokeStyle = col; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x(D.neutral.NDA), y0 - 60); ctx.lineTo(vx, y0 - 60); ctx.stroke();
    ctx.beginPath(); ctx.arc(vx, y0 - 60, 16, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill();
    ctx.lineWidth = 4; ctx.strokeStyle = C.bg; ctx.stroke();
    ctx.restore();
    fadeText(`${D[k].NDA}`, vx, y0 - 100, t, t0 + 0.5, { size: 44, weight: 700, align: "center", out });
    fadeText(lab, vx, y0 - 150, t, t0 + 0.6, { size: 20, weight: 600, fam: MONO, color: col, align: "center", out, ls: 1 });
  }
  footnote("NDA seats of 824 · 3 rounds × 1,000 neutral maps, all drawn without vote data · gerrymanders: round 1", t, a + 0.6, b);
}

function sceneStates(t) {
  const [a, b] = T.states;
  if (t < a || t > b + 0.4) return;
  const out = b - 0.3, fo = 1 - seg(t, out, out + 0.3);
  pill("WHERE THE ROOM IS", 120, 210, t, a + 0.05, { out });
  reveal("A few big, competitive states hold most of the range.", 120, 320, t, a + 0.15, { size: 56, weight: 700, out });
  const x0 = 520, x1 = 1760;
  D.top.forEach((d, i) => {
    const y = 470 + i * 104, t0 = a + 0.5 + i * 0.12;
    const u = E.expo(seg(t, t0, t0 + 0.7));
    if (u <= 0) return;
    const x = (v) => x0 + ((x1 - x0) * v) / d.seats;
    ctx.save(); ctx.globalAlpha = fo * clamp(u * 2);
    text(d.name, 120, y + 12, { size: 40, weight: 600 });
    ctx.fillStyle = "rgba(255,255,255,0.07)"; ctx.beginPath(); ctx.roundRect(x0, y - 10, x1 - x0, 20, 10); ctx.fill();
    const wx = x(d.worst_min), bx = lerp(wx, x(d.best_max), u);
    const g = ctx.createLinearGradient(wx, 0, x(d.best_max), 0);
    g.addColorStop(0, C.india); g.addColorStop(1, C.nda);
    ctx.fillStyle = g; ctx.beginPath(); ctx.roundRect(wx, y - 10, Math.max(20, bx - wx), 20, 10); ctx.fill();
    ctx.restore();
    fadeText(`${d.swing} seats`, x(d.best_max) + 20, y + 12, t, t0 + 0.45, { size: 32, weight: 700, out });
    fadeText(`${d.worst_min} → ${d.best_max} of ${d.seats}`, 120, y + 50, t, t0 + 0.3, { size: 20, weight: 500, fam: MONO, color: C.ink3, out });
  });
  footnote("NDA seats: worst case → best case for the NDA, lowest and highest across 3 rounds · 824-seat House", t, a + 0.6, b);
}

function sceneChecks(t) {
  const [a, b] = T.checks;
  if (t < a || t > b + 0.4) return;
  const out = b - 0.3;
  pill("CAN YOU TRUST IT?", 120, 210, t, a + 0.05, { out });
  reveal("Built to be checked.", 120, 320, t, a + 0.15, { size: 64, weight: 700, out });
  const bestR = D.rounds("best"), worstR = D.rounds("worst"), neuR = D.rounds("neutral");
  const spreadMax = Math.max(Math.max(...bestR) - Math.min(...bestR), Math.max(...worstR) - Math.min(...worstR), Math.max(...neuR) - Math.min(...neuR));
  const cards = [
    ["BLIND", "Neutral maps", "were made public before", "any vote data was downloaded"],
    ["543/543", "2024 winners", "reproduced from the", "Election Commission's vote data"],
    ["3 ROUNDS", `agree within ${spreadMax} seats`, `best ${bestR.join(" / ")}`, `worst ${worstR.join(" / ")}`],
  ];
  const cw = 530, gap = 35;
  cards.forEach((c, i) => {
    const x = 120 + i * (cw + gap), y = 420, t0 = a + 0.45 + i * 0.15;
    const u = E.expo(seg(t, t0, t0 + 0.7)), fo = 1 - seg(t, out, out + 0.3);
    if (u <= 0) return;
    ctx.save(); ctx.globalAlpha = u * fo;
    ctx.translate(0, (1 - u) * 60);
    ctx.beginPath(); ctx.roundRect(x, y, cw, 400, 28);
    ctx.fillStyle = "rgba(255,255,255,0.045)"; ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.5; ctx.stroke();
    text(c[0], x + 44, y + 150, { size: c[0].length > 7 ? 82 : 100, weight: 800 });
    text(c[1], x + 44, y + 240, { size: 36, weight: 600 });
    text(c[2], x + 44, y + 300, { size: 28, weight: 500, color: C.ink2 });
    text(c[3], x + 44, y + 342, { size: 28, weight: 500, color: C.ink2 });
    ctx.restore();
  });
  footnote("Code, data, every map, run logs, timestamps and the AI prompts are public", t, a + 0.8, b);
}

function sceneLimits(t) {
  const [a, b] = T.limits;
  if (t < a || t > b + 0.4) return;
  const out = b - 0.3;
  pill("READ BEFORE QUOTING", 120, 210, t, a + 0.05, { out });
  reveal("What this is, and isn't.", 120, 320, t, a + 0.15, { size: 64, weight: 700, out });
  const pc = D.pcRange;
  const rows = [
    ["Not a forecast.", "Votes and alliances are held fixed on purpose: arithmetic, not prediction."],
    ["No claim about intent.", "It measures what boundaries can do, not what any commission will do."],
    ["The range shrinks with coarser data, but survives.", `Votes known only per Lok Sabha seat: ${Math.min(...pc)}–${Math.max(...pc)} seats. Polling-booth data would likely widen it.`],
  ];
  rows.forEach((r, i) => {
    const y = 470 + i * 150, t0 = a + 0.5 + i * 0.25;
    const u = E.expo(seg(t, t0, t0 + 0.6)), fo = 1 - seg(t, out, out + 0.3);
    if (u <= 0) return;
    ctx.save(); ctx.globalAlpha = fo * u;
    ctx.fillStyle = i === 2 ? C.nda : C.ink; ctx.fillRect(120, y - 40, 6, 96 * u);
    ctx.restore();
    fadeText(r[0], 160, y, t, t0, { size: 46, weight: 700, out });
    fadeText(r[1], 160, y + 50, t, t0 + 0.12, { size: 30, weight: 500, color: C.ink2, out });
  });
}

function sceneEnd(t) {
  const [a] = T.end;
  if (t < a) return;
  reveal("Same votes.", W / 2, 400, t, a + 0.1, { size: 120, weight: 700, align: "center" });
  reveal([{ s: "Different" }, { s: "lines.", color: C.nda }], W / 2, 540, t, a + 0.4, { size: 120, weight: 700, align: "center" });
  const u = E.expo(seg(t, a + 1.0, a + 1.7));
  if (u > 0) {
    const s = "delimitation.devvrathans.com";
    const w = measure(s, 50, 700) + 90;
    ctx.save(); ctx.globalAlpha = u;
    ctx.translate(0, (1 - u) * 30);
    ctx.beginPath(); ctx.roundRect(W / 2 - w / 2, 640, w, 100, 50);
    ctx.fillStyle = C.ink; ctx.fill();
    text(s, W / 2, 707, { size: 50, weight: 700, color: C.bg, align: "center" });
    ctx.restore();
  }
  fadeText("Every map, every number, all code and data: github.com/devvrat-hans/delimitation", W / 2, 820, t, a + 1.5, { size: 28, weight: 500, color: C.ink2, align: "center" });
  fadeText("Independent, non-partisan simulation · analysis code written with Claude Opus 5.5 (Anthropic) as AI assistant", W / 2, 960, t, a + 1.9, { size: 20, weight: 500, fam: MONO, color: C.ink3, align: "center" });
}

function render(t) {
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  background(t);
  mapLayer(t);
  sceneHook(t);
  sceneBill(t);
  sceneFix(t);
  mapPanel(t, "neutral", T.neutral[0], T.neutral[1], {
    tag: "MAP 1 · NEUTRAL, DRAWN BLIND", from: 0,
    head: "Population and geography only.",
    sub: "Equal population (±10%), contiguous, compact.", sub2: "Made public before any vote data was downloaded.",
  });
  mapPanel(t, "best", T.best[0], T.best[1], {
    tag: "MAP 2 · DRAWN FOR THE NDA", tagColor: C.nda, tagStroke: "rgba(239,106,40,0.6)", from: D.neutral.NDA, prev: "neutral",
    head: "Same votes. Above two-thirds.",
    sub: "Same rules: equal population, contiguous, and no less", sub2: "compact than the 1,000 neutral maps of each state.",
  });
  mapPanel(t, "worst", T.worst[0], T.worst[1], {
    tag: "MAP 3 · DRAWN AGAINST THE NDA", tagColor: C.india, tagStroke: "rgba(58,141,240,0.6)", from: D.best.NDA, prev: "best",
    head: "Same votes. No majority.",
    sub: "Same rules, same optimiser, same budget.", sub2: "Only the direction is reversed.",
  });
  if (t >= T.neutral[0] && t < T.gap[0] + 0.3)
    footnote(`2024 Lok Sabha votes held fixed · 824-seat House under the bill · round 1 of 3 · NDA vote share ${D.votes.NDA.toFixed(1)}%`, t, T.neutral[0] + 0.5, T.gap[0] + 0.3);
  sceneGap(t);
  sceneHist(t);
  sceneStates(t);
  sceneChecks(t);
  sceneLimits(t);
  sceneEnd(t);
  chrome(t);
}

window.VIDEO = { duration: DURATION, render, ready: (async () => { await document.fonts.ready; await load(); render(0); return true; })() };

// preview mode: open index.html?play to watch in real time, ?t=12.3 to freeze a frame
const q = new URLSearchParams(location.search);
if (q.has("play") || q.has("t")) {
  document.body.classList.add("preview");
  window.VIDEO.ready.then(() => {
    if (q.has("t")) return render(+q.get("t"));
    const t0 = performance.now();
    const loop = () => { const t = ((performance.now() - t0) / 1000) % DURATION; render(t); requestAnimationFrame(loop); };
    loop();
  });
}

// ---------------------------------------------------------------- social card (og:image)
// Drawn in a 1920x1008 logical space (1.905:1, as 1200x630), at 2x for sharpness.
function renderOG() {
  cv.width = 2400; cv.height = 1260;
  ctx.setTransform(1.25, 0, 0, 1.25, 0, 0);
  const H0 = 1008;
  ctx.fillStyle = C.bg; ctx.fillRect(0, 0, 1920, H0);
  let g = ctx.createRadialGradient(1500, 300, 0, 1500, 300, 900);
  g.addColorStop(0, "rgba(239,106,40,0.13)"); g.addColorStop(1, "rgba(239,106,40,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1920, H0);
  g = ctx.createRadialGradient(300, 850, 0, 300, 850, 900);
  g.addColorStop(0, "rgba(58,141,240,0.11)"); g.addColorStop(1, "rgba(58,141,240,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1920, H0);
  ctx.fillStyle = "rgba(255,255,255,0.045)";
  for (let x = 40; x < 1920; x += 48) for (let y = 40; y < H0; y += 48) ctx.fillRect(x, y, 2, 2);

  // two maps on the right: worst and best for the NDA, same votes
  const maps = [["worst", C.india, "WORST FOR NDA", 985], ["best", C.nda, "BEST FOR NDA", 1440]];
  for (const [k, col, lab, ox] of maps) {
    const sc = 0.52;
    ctx.save();
    ctx.translate(ox, 215); ctx.scale(sc, sc); ctx.translate(-1010, -70);
    drawBase(1); drawSeats(k, 1); drawLines(1);
    ctx.restore();
    text(lab, ox + 10, 150, { size: 22, weight: 600, fam: MONO, color: col, ls: 2 });
    text(String(D[k].NDA), ox + 6, 118, { size: 80, weight: 800 });
  }

  // copy on the left
  const pw = measure("INDIA'S 2026 DELIMITATION · SIMULATED", 22, 600, MONO, 3) + 36;
  ctx.beginPath(); ctx.roundRect(110, 110, pw, 46, 23);
  ctx.fillStyle = "rgba(255,255,255,0.06)"; ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.16)"; ctx.lineWidth = 1.5; ctx.stroke();
  text("INDIA'S 2026 DELIMITATION · SIMULATED", 110 + 18 + 1.5, 110 + 23 + 8, { size: 22, weight: 600, fam: MONO, color: C.ink2, ls: 3 });
  text("Same votes.", 104, 330, { size: 124, weight: 700 });
  text("Different", 104, 470, { size: 124, weight: 700 });
  text("lines.", 104 + measure("Different ", 124, 700), 470, { size: 124, weight: 700, color: C.nda });
  text("With every 2024 vote held fixed, the NDA wins", 110, 590, { size: 36, weight: 500, color: C.ink2 });
  text(`anywhere from ${D.worst.NDA} to ${D.best.NDA} of 824 Lok Sabha seats.`, 110, 640, { size: 36, weight: 500, color: C.ink2 });
  text("Only the constituency boundaries change.", 110, 690, { size: 36, weight: 500, color: C.ink2 });
  // seat bar with thresholds
  const x0 = 110, w = 760, sx = (v) => x0 + (w * v) / 824;
  ctx.beginPath(); ctx.roundRect(x0, 770, w, 22, 6); ctx.fillStyle = "rgba(255,255,255,0.07)"; ctx.fill();
  const gr = ctx.createLinearGradient(sx(D.worst.NDA), 0, sx(D.best.NDA), 0);
  gr.addColorStop(0, C.india); gr.addColorStop(1, C.nda);
  ctx.beginPath(); ctx.roundRect(sx(D.worst.NDA), 770, sx(D.best.NDA) - sx(D.worst.NDA), 22, 6); ctx.fillStyle = gr; ctx.fill();
  for (const [v, lab, al] of [[413, "MAJORITY 413", "right"], [550, "TWO-THIRDS 550", "left"]]) {
    ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.moveTo(sx(v), 760); ctx.lineTo(sx(v), 802); ctx.stroke();
    text(lab, sx(v) + (al === "right" ? -8 : 8), 832, { size: 18, weight: 600, fam: MONO, color: C.ink2, align: al, ls: 1.5 });
  }
  text("delimitation.devvrathans.com", 110, 930, { size: 34, weight: 700 });
  text("Open code & data · 3 independent rounds · non-partisan", 1810, 930, { size: 22, weight: 500, fam: MONO, color: C.ink3, align: "right" });
}
window.VIDEO.og = renderOG;
