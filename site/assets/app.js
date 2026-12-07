// Same votes, different lines: interactive maps and charts.
// Data: site/data/*.json, written by scripts/13_site_data.py from the project's outputs.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import * as topojson from "https://cdn.jsdelivr.net/npm/topojson-client@3/+esm";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const fmt = d3.format(",");
const BLOC = { N: "NDA", I: "INDIA", O: "Others" };
const VAR = { N: "var(--nda)", I: "var(--india)", O: "var(--others)" };
const majority = (n) => Math.floor(n / 2) + 1;
const twoThirds = (n) => Math.ceil((2 * n) / 3);

// ---------- theme (light unless the visitor picks dark; remembered) ----------
function syncTheme() {
  const t = document.documentElement.dataset.theme;
  $$("[data-set-theme]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.setTheme === t)));
  const tg = $("[data-theme-toggle]");
  if (tg) tg.setAttribute("aria-label", t === "dark" ? "Switch to light theme" : "Switch to dark theme");
  const meta = $('meta[name="theme-color"]');
  if (meta) meta.content = t === "dark" ? "#0e1118" : "#fdfbfb";
}
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem("theme", t); } catch (e) {}
  syncTheme();
}
$$("[data-set-theme]").forEach((b) => b.addEventListener("click", () => setTheme(b.dataset.setTheme)));
$("[data-theme-toggle]")?.addEventListener("click", () =>
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
syncTheme();

// ---------- header: background once scrolled, phone menu, current section ----------
const header = $("[data-header]");
const onHeaderScroll = () => header.toggleAttribute("data-scrolled", scrollY > 8);
addEventListener("scroll", onHeaderScroll, { passive: true });
onHeaderScroll();

const menuBtn = $("[data-menu-btn]"), sheet = $("#menu");
function setMenu(open) {
  sheet.hidden = !open;
  header.toggleAttribute("data-open", open);
  menuBtn.setAttribute("aria-expanded", String(open));
  menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  document.body.style.overflow = open ? "hidden" : "";
}
menuBtn.addEventListener("click", () => setMenu(sheet.hidden));
$$("#menu a").forEach((a) => a.addEventListener("click", () => setMenu(false)));
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !sheet.hidden) { setMenu(false); menuBtn.focus(); }
});
matchMedia("(min-width: 1100px)").addEventListener("change", (m) => { if (m.matches) setMenu(false); });

// sections without a nav link of their own light up the link they sit under
const NAV_FOR = { hero: null, bill: null, story: "story", range: "range", house: "range", states: "states", video: "video", robust: "video", method: "method", open: "open", limits: "open" };
const navLinks = $$(".nav a");
const navObs = new IntersectionObserver((entries) => {
  entries.forEach((e) => {
    if (!e.isIntersecting) return;
    const id = NAV_FOR[e.target.id || e.target.dataset.nav];
    navLinks.forEach((a) => {
      if (id && a.getAttribute("href") === `#${id}`) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  });
}, { rootMargin: "-45% 0px -50% 0px" });
Object.keys(NAV_FOR).forEach((id) => {
  const s = document.getElementById(id) || $(`[data-nav="${id}"]`);
  if (s) navObs.observe(s);
});

// charts that scroll sideways on narrow screens join the tab order only while they overflow
const chartBoxes = $$(".chart-x");
const markScroll = () => chartBoxes.forEach((c) => {
  const over = c.scrollWidth > c.clientWidth + 1;
  if (over) {
    c.tabIndex = 0;
    c.setAttribute("role", "region");
    c.setAttribute("aria-label", (c.querySelector("svg")?.getAttribute("aria-label") || "Chart") + " (scrolls sideways)");
  } else {
    c.removeAttribute("tabindex");
    c.removeAttribute("role");
    c.removeAttribute("aria-label");
  }
});
new ResizeObserver(markScroll).observe(document.body);

// ---------- tooltip (built with textContent: labels come from data files) ----------
const tip = $("#tip");
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
function showTip(evt, build) {
  tip.replaceChildren();
  build(tip);
  tip.hidden = false;
  moveTip(evt);
}
function moveTip(evt) {
  const pad = 14, r = tip.getBoundingClientRect();
  let x = evt.clientX + pad, y = evt.clientY + pad;
  if (x + r.width > innerWidth - 8) x = evt.clientX - r.width - pad;
  if (y + r.height > innerHeight - 8) y = evt.clientY - r.height - pad;
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}
const hideTip = () => (tip.hidden = true);
function tipRow(parent, label, value) {
  const r = el("div", "t-row");
  r.append(document.createTextNode(label + " "), el("b", null, value));
  parent.append(r);
}

// ---------- data ----------
const cache = {};
const load = (f) => (cache[f] ??= d3.json(`data/${f}`, { cache: "no-cache" }));

// d3-geo wants clockwise exterior rings; fix any part that would cover the globe
function rewind(f) {
  const g = f.geometry;
  if (!g) return f;
  const fixPoly = (rings) => {
    if (d3.geoArea({ type: "Polygon", coordinates: rings }) > 2 * Math.PI) rings.forEach((r) => r.reverse());
  };
  if (g.type === "Polygon") fixPoly(g.coordinates);
  if (g.type === "MultiPolygon") g.coordinates.forEach(fixPoly);
  return f;
}
const features = (topo, name) => {
  const key = name ?? Object.keys(topo.objects)[0];
  return topojson.feature(topo, topo.objects[key]).features.map(rewind);
};
const mapCache = {};
async function seatFeatures(key) {
  if (!mapCache[key]) mapCache[key] = features(await load(`map_${key}.json`));
  return mapCache[key];
}

const [res, india] = await Promise.all([load("results.json"), load("india.json")]);
const STATE = Object.fromEntries(res.states.map((s) => [s.code, s]));
const outlineF = features(india, "outline");
const nodataF = features(india, "nodata");
const outlineFC = { type: "FeatureCollection", features: outlineF };
const stateMesh = topojson.mesh(india, india.objects.states);

// one shared hatch pattern for the no-data areas
const defs = d3.select("body").append("svg").attr("width", 0).attr("height", 0).style("position", "absolute")
  .append("defs");
const pat = defs.append("pattern").attr("id", "hatch").attr("patternUnits", "userSpaceOnUse")
  .attr("width", 5).attr("height", 5).attr("patternTransform", "rotate(45)");
pat.append("rect").attr("width", 5).attr("height", 5).style("fill", "var(--nodata)");
pat.append("line").attr("x1", 0).attr("y1", 0).attr("x2", 0).attr("y2", 5).style("stroke", "var(--hatch)").style("stroke-width", 1.2);

const projFor = (w, h, fc, pad = 10) =>
  d3.geoConicConformal().parallels([12, 28]).rotate([-80, 0]).fitExtent([[pad, pad], [w - pad, h - pad]], fc);

// ---------- seat tooltip ----------
function seatTip(evt, p) {
  showTip(evt, (t) => {
    const st = STATE[p.code];
    t.append(el("div", "t-head", `${st ? st.name : p.code} · constituency ${p.district + 1}`));
    const v = el("div", "t-val");
    const k = el("i", "t-key");
    k.style.background = VAR[p.w];
    v.append(k, document.createTextNode(p.w === "N" && p.b ? `NDA (${p.b})` : p.p));
    t.append(v);
    tipRow(t, "NDA vote share", `${p.n}%`);
    tipRow(t, "Margin", `${p.m} pts over ${p.r}`);
    tipRow(t, "Population (2011)", `${fmt(p.pop)} (${p.dev > 0 ? "+" : ""}${p.dev}% vs ideal)`);
  });
}

// ---------- seat hover ----------
// The hovered seat is redrawn on a layer above everything else. Styling it in place
// leaves half its outline under the neighbours (and state lines) painted after it.
function seatHover(svg, seats) {
  const hl = svg.append("path").attr("class", "seat-hl").style("display", "none");
  seats
    .on("pointerenter", function (e, d) {
      hl.attr("d", this.getAttribute("d")).style("display", null);
      seatTip(e, d.properties);
    })
    .on("pointermove", moveTip)
    .on("pointerleave", () => { hl.style("display", "none"); hideTip(); });
  return hl;
}

// ---------- national map ----------
function nationalMap(svgSel, W, H) {
  const svg = d3.select(svgSel).attr("viewBox", `0 0 ${W} ${H}`).attr("preserveAspectRatio", "xMidYMid meet");
  const proj = projFor(W, H, outlineFC, 12);
  const path = d3.geoPath(proj);
  const seats = svg.append("g");
  svg.append("path").attr("class", "state-lines").attr("d", path(stateMesh));
  svg.append("g").selectAll("path").data(nodataF).join("path").attr("class", "nodata").attr("d", path);
  svg.append("g").selectAll("path").data(outlineF).join("path").attr("class", "outline").attr("d", path);
  const top = svg.append("g"); // hover highlights sit above the state lines and outline
  const layers = {};
  return {
    async add(key, visible = true) {
      const f = await seatFeatures(key);
      const g = seats.append("g").attr("class", "layer seat" + (visible ? "" : " off"));
      const p = g.selectAll("path").data(f).join("path")
        .attr("d", path)
        .style("fill", (d) => VAR[d.properties.w]);
      g.node()._hl = seatHover(top, p);
      layers[key] = g;
      return g;
    },
    show(key) {
      Object.entries(layers).forEach(([k, g]) => {
        g.classed("off", k !== key);
        if (k !== key) g.node()._hl.style("display", "none");
      });
    },
  };
}

// ---------- count-up numbers ----------
function countUp(node, to, { prefix = "", dur = 1200, from = 0 } = {}) {
  const token = (node._countUp = {}); // a newer count on the same node wins
  const done = () => { if (node._countUp === token) node.textContent = prefix + fmt(to); };
  if (document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) return done();
  d3.select(node).transition().duration(dur).ease(d3.easeCubicOut)
    .tween("text", () => { const i = d3.interpolateRound(from, to); return (t) => (node.textContent = prefix + fmt(i(t))); })
    .on("end", done);
  setTimeout(done, dur + 400); // never leave a half-counted number (e.g. timers paused in a background tab)
}
const seen = new IntersectionObserver((entries) => {
  entries.forEach((e) => {
    if (!e.isIntersecting) return;
    const n = e.target;
    countUp(n, +n.dataset.count, { prefix: n.dataset.prefix || "" });
    seen.unobserve(n);
  });
}, { threshold: 0.6 });
$$("[data-count]").forEach((n) => seen.observe(n));

// ---------- hero ----------
const hero = nationalMap("#hero-map", 800, 820);
hero.add("neutral_s824");

// ---------- bill chart ----------
(function billChart() {
  const top = [...res.states].sort((a, b) => b.seats_bill2026 - a.seats_bill2026).slice(0, 10);
  const W = 560, rowH = 30, H = top.length * rowH + 24, L = 120, R = 40;
  const x = d3.scaleLinear().domain([0, 125]).range([L, W - R]);
  const svg = d3.select("#bill-chart").attr("viewBox", `0 0 ${W} ${H}`);
  const g = svg.selectAll("g").data(top).join("g").attr("transform", (d, i) => `translate(0,${i * rowH + 6})`);
  g.append("text").attr("class", "chart-text").attr("x", L - 10).attr("y", 13).attr("text-anchor", "end").text((d) => d.name);
  const bar = (y, h, key, fill) => g.append("path")
    .attr("d", (d) => { const w = x(d[key]) - L; const r = Math.min(3, w); return `M${L},${y}h${w - r}a${r},${r} 0 0 1 ${r},${r}v${h - 2 * r}a${r},${r} 0 0 1 -${r},${r}h-${w - r}z`; })
    .style("fill", fill);
  bar(2, 8, "seats_2024", "var(--axis)");
  bar(12, 10, "seats_bill2026", "var(--ink)");
  g.append("text").attr("class", "chart-text").attr("x", (d) => x(d.seats_bill2026) + 6).attr("y", 21)
    .text((d) => `${d.seats_2024} → ${d.seats_bill2026}`);
  const lg = svg.append("g").attr("transform", `translate(${L},${H - 6})`);
  [["today", "var(--axis)"], ["under the bill", "var(--ink)"]].forEach(([t, c], i) => {
    lg.append("rect").attr("x", i * 120).attr("y", -9).attr("width", 10).attr("height", 10).attr("rx", 2).style("fill", c);
    lg.append("text").attr("class", "chart-text").attr("x", i * 120 + 15).attr("y", 0).text(t);
  });
})();

// ---------- story: scrolly map + seat bar ----------
const STEPS = [
  { key: "actual_s543", total: 543 },
  { key: "neutral_s824", total: 824 },
  { key: "best_s824", total: 824 },
  { key: "worst_s824", total: 824 },
];
const story = nationalMap("#story-map", 800, 820);
const counts = {};
await Promise.all(STEPS.map(async (s, i) => {
  await story.add(s.key, i === 0);
  const f = await seatFeatures(s.key);
  counts[s.key] = d3.rollup(f, (v) => v.length, (d) => d.properties.w);
}));

const bar = (() => {
  const W = 600, H = 64, y = 22, h = 18;
  const svg = d3.select("#story-bar").attr("viewBox", `0 0 ${W} ${H}`);
  const segs = svg.append("g");
  const marks = svg.append("g");
  return (key, total) => {
    const c = counts[key];
    const parts = [["N", c.get("N") || 0], ["O", c.get("O") || 0], ["I", c.get("I") || 0]];
    const x = d3.scaleLinear().domain([0, total]).range([0, W]);
    let acc = 0;
    const data = parts.map(([b, n]) => { const d = { b, n, x0: acc }; acc += n; return d; });
    segs.selectAll("rect").data(data, (d) => d.b).join("rect")
      .attr("y", y).attr("height", h).attr("rx", 3).style("fill", (d) => VAR[d.b])
      .on("pointerenter", (e, d) => showTip(e, (t) => {
        t.append(el("div", "t-head", `${total} seats`));
        t.append(el("div", "t-val", `${d.n} ${BLOC[d.b]}`));
        tipRow(t, "Share of seats", `${((100 * d.n) / total).toFixed(1)}%`);
      }))
      .on("pointermove", moveTip).on("pointerleave", hideTip)
      .transition().duration(700)
      .attr("x", (d) => x(d.x0) + (d.x0 ? 1 : 0)).attr("width", (d) => Math.max(0, x(d.n) - (d.x0 ? 2 : 1)));
    const m = [[majority(total), `majority ${majority(total)}`], [twoThirds(total), `two-thirds ${twoThirds(total)}`]];
    const mk = marks.selectAll("g").data(m).join((en) => { const g = en.append("g"); g.append("line"); g.append("text"); return g; });
    mk.transition().duration(700).attr("transform", (d) => `translate(${x(d[0])},0)`);
    mk.select("line").attr("y1", y - 6).attr("y2", y + h + 6).style("stroke", "var(--ink)").style("stroke-width", 1.5);
    // majority reads to the left of its marker, two-thirds to the right, so they never collide
    mk.select("text").attr("y", y - 9).attr("x", (d, i) => (i ? 4 : -4)).attr("text-anchor", (d, i) => (i ? "start" : "end"))
      .attr("class", "chart-text").text((d) => d[1]);
    const nda = c.get("N") || 0;
    const node = $("#story-nda");
    countUp(node, nda, { from: +node.textContent.replace(/,/g, "") || 0, dur: 700 });
  };
})();

let current = -1;
function setStep(i) {
  if (i === current) return;
  current = i;
  story.show(STEPS[i].key);
  bar(STEPS[i].key, STEPS[i].total);
  $$(".stepper button").forEach((b) => b.setAttribute("aria-selected", String(+b.dataset.step === i)));
  $$(".step").forEach((s) => s.classList.toggle("active", +s.dataset.step === i));
}
setStep(0);
// the active step is the last card whose top has passed 60% of the viewport
// (robust to fast scrolling and keyboard jumps, which can skip a narrow trigger band)
const stepCards = $$(".step");
let ticking = false;
function onScroll() {
  ticking = false;
  const line = innerHeight * 0.6;
  let i = 0;
  stepCards.forEach((c) => { if (c.getBoundingClientRect().top < line) i = +c.dataset.step; });
  setStep(i);
}
addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
$$(".stepper button").forEach((b) => b.addEventListener("click", () => {
  const i = +b.dataset.step;
  setStep(i);
  $(`.step[data-step="${i}"]`).scrollIntoView({ behavior: "smooth", block: "center" });
}));

// ---------- range chart ----------
function nat(sc, plan) {
  return res.national.filter((r) => r.scenario === sc && r.plan === plan);
}
function rangeChart(sc) {
  const total = sc === "s824" ? 824 : 543;
  const ens = Object.entries(res.ensembles[sc].NDA).map(([k, v]) => ({ s: +k, n: v }));
  const best = nat(sc, "best-case gerrymander for NDA"), worst = nat(sc, "worst-case gerrymander for NDA");
  const neu = nat(sc, "neutral map"), act = nat(sc, "actual 2024 map");
  const lo = d3.min(worst, (d) => d.NDA) - 20, hi = Math.max(d3.max(best, (d) => d.NDA), twoThirds(total)) + 20;
  const W = 1000, H = 400, L = 20, R = 20, T = 40, histH = 180;
  const x = d3.scaleLinear().domain([lo, hi]).range([L, W - R]);
  const y = d3.scaleLinear().domain([0, d3.max(ens, (d) => d.n)]).range([T + histH, T]);
  const svg = d3.select("#range-chart").attr("viewBox", `0 0 ${W} ${H}`);
  svg.selectAll("*").remove();
  const bw = Math.max(1.5, x(lo + 1) - x(lo) - 1);
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - 30})`)
    .call(d3.axisBottom(x).ticks(10).tickSizeOuter(0));
  // reference lines
  [[majority(total), `majority ${majority(total)}`], [twoThirds(total), `two-thirds ${twoThirds(total)}`]].forEach(([v, t]) => {
    svg.append("line").attr("class", "ref").attr("x1", x(v)).attr("x2", x(v)).attr("y1", T - 14).attr("y2", H - 30);
    svg.append("text").attr("class", "label-2").attr("x", x(v) + 5).attr("y", T - 4).text(t);
  });
  if (act.length) {
    const v = act[0].NDA;
    svg.append("line").attr("class", "ref dim").attr("x1", x(v)).attr("x2", x(v)).attr("y1", T).attr("y2", H - 30);
    svg.append("text").attr("class", "label-2").attr("x", x(v) - 5).attr("y", T + histH + 14).attr("text-anchor", "end").text(`actual 2024 map: ${v}`);
  }
  // histogram
  svg.append("g").selectAll("rect").data(ens).join("rect")
    .attr("x", (d) => x(d.s) - bw / 2).attr("width", bw).attr("y", (d) => y(d.n)).attr("height", (d) => y(0) - y(d.n))
    .attr("rx", 1).style("fill", "var(--ink-2)").style("opacity", 0.75)
    .on("pointerenter", (e, d) => showTip(e, (t) => {
      t.append(el("div", "t-head", "Neutral maps"));
      t.append(el("div", "t-val", `${d.n} of ${fmt(res.ensembles[sc].n)}`));
      tipRow(t, "give the NDA", `${d.s} seats`);
    }))
    .on("pointermove", moveTip).on("pointerleave", hideTip);
  const eMin = d3.min(ens, (d) => d.s), eMax = d3.max(ens, (d) => d.s);
  svg.append("text").attr("class", "label").attr("x", x(eMax) + 10).attr("y", T + histH * 0.45)
    .text(`${fmt(res.ensembles[sc].n)} neutral maps`);
  svg.append("text").attr("class", "label-2").attr("x", x(eMax) + 10).attr("y", T + histH * 0.45 + 16)
    .text(`NDA ${eMin} to ${eMax}`);
  // dots: one row per plan, three rounds each
  const rows = [
    { name: "Worst for NDA", d: worst, c: VAR.I, y: T + histH + 34 },
    { name: "Neutral map", d: neu, c: "var(--ink)", y: T + histH + 58 },
    { name: "Best for NDA", d: best, c: VAR.N, y: T + histH + 82 },
  ];
  rows.forEach((r) => {
    const g = svg.append("g");
    g.selectAll("circle").data(r.d).join("circle")
      .attr("cx", (d) => x(d.NDA)).attr("cy", r.y).attr("r", 6)
      .style("fill", r.c).style("stroke", "var(--surface)").style("stroke-width", 2)
      .on("pointerenter", (e, d) => showTip(e, (t) => {
        t.append(el("div", "t-head", `${r.name} · round ${d.round}`));
        t.append(el("div", "t-val", `${d.NDA} NDA seats`));
        tipRow(t, "BJP", `${d.BJP}`);
        tipRow(t, "INDIA", `${d.INDIA}`);
      }))
      .on("pointermove", moveTip).on("pointerleave", hideTip);
    const vals = r.d.map((d) => d.NDA);
    // labels point inwards so they never run off the chart
    const toLeft = !r.name.startsWith("Worst");
    g.append("text").attr("class", "chart-text").attr("y", r.y + 4)
      .attr("x", toLeft ? x(d3.min(vals)) - 12 : x(d3.max(vals)) + 12).attr("text-anchor", toLeft ? "end" : "start")
      .text(`${r.name}: ${vals.join(" / ")}`);
  });
  // tiles
  const n0 = neu.map((d) => d.NDA), b0 = best.map((d) => d.NDA), w0 = worst.map((d) => d.NDA);
  const up = b0.map((v, i) => v - n0[i]), dn = w0.map((v, i) => n0[i] - v);
  const tiles = [
    [`${eMin} to ${eMax}`, `NDA seats in all ${fmt(res.ensembles[sc].n)} random neutral maps (${total} seats)`],
    [`+${d3.min(up)} to +${d3.max(up)}`, "seats for the NDA in the best case, compared with the neutral map"],
    [`−${d3.min(dn)} to −${d3.max(dn)}`, "seats for the NDA in the worst case, compared with the neutral map"],
  ];
  d3.select("#range-tiles").selectAll(".tile").data(tiles).join((en) => {
    const t = en.append("div").attr("class", "tile");
    t.append("span").attr("class", "v");
    t.append("span").attr("class", "l");
    return t;
  }).call((t) => { t.select(".v").text((d) => d[0]); t.select(".l").text((d) => d[1]); });
}
rangeChart("s824");
$$("[data-range]").forEach((b) => b.addEventListener("click", () => {
  $$("[data-range]").forEach((x) => x.classList.toggle("on", x === b));
  rangeChart(b.dataset.range);
}));

// ---------- house (hemicycle) ----------
const house = (() => {
  const N = 824, W = 600, H = 330, cx = W / 2, cy = H - 20, r0 = 110, r1 = 285, rows = 14;
  const radii = d3.range(rows).map((i) => r0 + ((r1 - r0) * i) / (rows - 1));
  const sum = d3.sum(radii);
  let per = radii.map((r) => Math.round((N * r) / sum));
  let diff = N - d3.sum(per);
  for (let i = rows - 1; diff !== 0; i = (i - 1 + rows) % rows) { per[i] += Math.sign(diff); diff -= Math.sign(diff); }
  const pts = [];
  radii.forEach((r, i) => {
    for (let j = 0; j < per[i]; j++) {
      const a = Math.PI - (Math.PI * j) / (per[i] - 1);
      pts.push({ a, x: cx + r * Math.cos(a), y: cy - r * Math.sin(a) });
    }
  });
  pts.sort((p, q) => q.a - p.a); // left to right
  const svg = d3.select("#house-chart").attr("viewBox", `0 0 ${W} ${H}`);
  const dots = svg.append("g").selectAll("circle").data(pts).join("circle")
    .attr("cx", (d) => d.x).attr("cy", (d) => d.y).attr("r", 4.6);
  const big = svg.append("text").attr("class", "hemi-num").attr("x", cx).attr("y", cy - 34).attr("text-anchor", "middle");
  svg.append("text").attr("x", cx).attr("y", cy - 8).attr("text-anchor", "middle").attr("class", "chart-text").text("NDA seats of 824 · majority 413");
  return async (key) => {
    const f = await seatFeatures(`${key}_s824`);
    const c = d3.rollup(f, (v) => v.length, (d) => d.properties.w);
    const nN = c.get("N") || 0, nO = c.get("O") || 0;
    dots.transition().duration(600).delay((d, i) => i * 0.6)
      .style("fill", (d, i) => (i < nN ? VAR.N : i < nN + nO ? VAR.O : VAR.I));
    big.text(nN);
    $("#house-note").textContent = `Round 1. NDA ${nN} · others ${nO} · INDIA ${c.get("I") || 0}. Seats are filled left to right in that order.`;
  };
})();
house("neutral");
$$("[data-house]").forEach((b) => b.addEventListener("click", () => {
  $$("[data-house]").forEach((x) => x.classList.toggle("on", x === b));
  house(b.dataset.house);
}));

// ---------- seats vs votes ----------
(function shareChart() {
  const r1 = (plan) => nat("s824", plan).find((d) => String(d.round) === "1");
  const rows = [
    { name: "Votes, 2024", v: res.votes.NDA, kind: "votes" },
    { name: "Seats · neutral map", v: (100 * r1("neutral map").NDA) / 824 },
    { name: "Seats · best for NDA", v: (100 * r1("best-case gerrymander for NDA").NDA) / 824 },
    { name: "Seats · worst for NDA", v: (100 * r1("worst-case gerrymander for NDA").NDA) / 824 },
  ];
  const W = 560, rowH = 44, T = 26, H = T + rows.length * rowH + 10, L = 150, R = 50;
  const x = d3.scaleLinear().domain([0, 80]).range([L, W - R]);
  const svg = d3.select("#share-chart").attr("viewBox", `0 0 ${W} ${H}`);
  svg.append("line").attr("class", "ref").attr("x1", x(50)).attr("x2", x(50)).attr("y1", T - 8).attr("y2", H - 6);
  svg.append("text").attr("class", "label-2").attr("x", x(50) + 5).attr("y", T - 12).text("50%");
  const g = svg.selectAll("g.r").data(rows).join("g").attr("class", "r").attr("transform", (d, i) => `translate(0,${T + i * rowH})`);
  g.append("text").attr("class", "chart-text").attr("x", L - 10).attr("y", 18).attr("text-anchor", "end").text((d) => d.name);
  g.append("rect").attr("x", L).attr("y", 6).attr("height", 18).attr("rx", 3)
    .attr("width", (d) => x(d.v) - L)
    .style("fill", (d) => (d.kind === "votes" ? "var(--ink-2)" : "var(--nda)"));
  g.append("text").attr("class", "label").attr("x", (d) => x(d.v) + 6).attr("y", 20).text((d) => `${d.v.toFixed(1)}%`);
  svg.append("text").attr("class", "label-2").attr("x", L).attr("y", H - 2).text("NDA share · round 1, 824 seats");
})();

// ---------- state explorer ----------
let SC = "s824", SEL = "UP";
function stateList() {
  const rows = res.state_ranges[SC].filter((d) => d.seats >= (SC === "s824" ? 5 : 4)).sort((a, b) => b.swing - a.swing || b.seats - a.seats);
  const host = d3.select("#state-list");
  host.selectAll("*").remove();
  const x = d3.scaleLinear().domain([0, 100]).range([4, 196]);
  const row = host.selectAll(".srow").data(rows).join("div").attr("class", "srow").attr("role", "option")
    .classed("on", (d) => d.code === SEL)
    .attr("tabindex", 0)
    .on("click", (e, d) => selectState(d.code))
    .on("keydown", (e, d) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectState(d.code); } });
  row.append("span").text((d) => `${STATE[d.code].name}`);
  const s = row.append("svg").attr("viewBox", "0 0 200 16").attr("preserveAspectRatio", "none");
  s.append("line").attr("x1", 4).attr("x2", 196).attr("y1", 8).attr("y2", 8).style("stroke", "var(--grid)");
  s.append("line").attr("x1", (d) => x((100 * d.worst_min) / d.seats)).attr("x2", (d) => x((100 * d.best_max) / d.seats))
    .attr("y1", 8).attr("y2", 8).style("stroke", "var(--axis)").style("stroke-width", 3);
  s.append("circle").attr("cx", (d) => x((100 * d.worst_min) / d.seats)).attr("cy", 8).attr("r", 4).style("fill", VAR.I);
  s.append("rect").attr("x", (d) => x((100 * d.ensemble_median) / d.seats) - 1).attr("y", 2).attr("width", 2).attr("height", 12).style("fill", "var(--ink)");
  s.append("circle").attr("cx", (d) => x((100 * d.best_max) / d.seats)).attr("cy", 8).attr("r", 4).style("fill", VAR.N);
  row.append("span").attr("class", "sw-num").text((d) => d.swing);
  row.on("pointerenter", (e, d) => showTip(e, (t) => {
    t.append(el("div", "t-head", `${STATE[d.code].name} · ${d.seats} seats`));
    t.append(el("div", "t-val", `${d.worst_min} to ${d.best_max} NDA seats`));
    tipRow(t, "Worst case (rounds 1/2/3)", d.worst_rounds);
    tipRow(t, "Neutral map", d.neutral_rounds);
    tipRow(t, "Best case", d.best_rounds);
  })).on("pointermove", moveTip).on("pointerleave", hideTip);
}
async function selectState(code) {
  SEL = code;
  d3.selectAll(".srow").classed("on", (d) => d.code === code);
  const st = STATE[code];
  $("#state-name").textContent = st.name;
  $("#state-seats").textContent = `${SC === "s824" ? st.seats_bill2026 : st.seats_2024} seats`;
  const sets = await Promise.all(["worst", "neutral", "best"].map(async (k) => (await seatFeatures(`${k}_${SC}`)).filter((f) => f.properties.code === code)));
  const fc = { type: "FeatureCollection", features: sets[1] };
  const W = 300, H = 440;
  const proj = projFor(W, H, fc, 6);
  const path = d3.geoPath(proj);
  ["worst", "neutral", "best"].forEach((k, i) => {
    const svg = d3.select(`#sm-${k}`).attr("viewBox", `0 0 ${W} ${H}`);
    svg.selectAll("*").remove();
    if (code === "JK" || code === "LA") svg.append("g").selectAll("path").data(nodataF).join("path").attr("class", "nodata").attr("d", path);
    const p = svg.append("g").attr("class", "seat").selectAll("path").data(sets[i]).join("path")
      .attr("d", path).style("fill", (d) => VAR[d.properties.w]);
    seatHover(svg, p);
    const n = sets[i].filter((f) => f.properties.w === "N").length;
    $(`#cnt-${k}`).textContent = `${n} NDA`;
  });
}
function initStates() { stateList(); selectState(SEL); }
initStates();
$$("[data-sc]").forEach((b) => b.addEventListener("click", () => {
  $$("[data-sc]").forEach((x) => x.classList.toggle("on", x === b));
  SC = b.dataset.sc;
  initStates();
}));

// ---------- West Bengal replication ----------
(function wbChart() {
  const d19 = res.wb.filter((d) => d.election === 2019);
  const band = d19.filter((d) => d.plan === "neutral ensemble median");
  const lo = d3.min(band, (d) => +d.BJP_range.split("-")[0]), hi = d3.max(band, (d) => +d.BJP_range.split("-")[1]);
  const rows = [
    { name: "Lines favouring BJP", plan: "best case for BJP", rep: 36 },
    { name: "Neutral map", plan: "neutral map", rep: 28, band: true },
    { name: "Lines against BJP", plan: "worst case for BJP", rep: 17 },
  ];
  const W = 560, rowH = 64, T = 34, H = T + rows.length * rowH + 34, L = 170, R = 16;
  const x = d3.scaleLinear().domain([0, 63]).range([L, W - R]);
  const svg = d3.select("#wb-chart").attr("viewBox", `0 0 ${W} ${H}`);
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - 30})`)
    .call(d3.axisBottom(x).tickValues([0, 10, 20, 32, 40, 50, 63]).tickSizeOuter(0));
  svg.append("line").attr("class", "ref").attr("x1", x(32)).attr("x2", x(32)).attr("y1", T - 12).attr("y2", H - 30);
  svg.append("text").attr("class", "label-2").attr("x", x(32) + 5).attr("y", T - 16).text("majority 32");
  rows.forEach((r, i) => {
    const y = T + i * rowH + 24;
    const ours = d19.filter((d) => d.plan === r.plan);
    svg.append("text").attr("class", "label").attr("x", L - 14).attr("y", y - 2).attr("text-anchor", "end").text(r.name);
    svg.append("text").attr("class", "label-2").attr("x", L - 14).attr("y", y + 13).attr("text-anchor", "end")
      .text(`reported ${r.rep} · ours ${ours.map((d) => d.BJP).join(" / ")}`);
    svg.append("line").attr("x1", L).attr("x2", W - R).attr("y1", y).attr("y2", y).style("stroke", "var(--grid)");
    if (r.band) {
      svg.append("rect").attr("x", x(lo)).attr("width", x(hi) - x(lo)).attr("y", y - 9).attr("height", 18).attr("rx", 4)
        .style("fill", "var(--grid)")
        .on("pointerenter", (e) => showTip(e, (t) => {
          t.append(el("div", "t-head", "3,000 neutral maps (3 rounds)"));
          t.append(el("div", "t-val", `BJP ${lo} to ${hi}`));
        })).on("pointermove", moveTip).on("pointerleave", hideTip);
    }
    svg.append("g").selectAll("circle").data(ours).join("circle")
      .attr("cx", (d) => x(d.BJP)).attr("cy", (d, j) => y + (j - 1) * 5).attr("r", 5)
      .style("fill", "var(--ink)").style("stroke", "var(--surface)").style("stroke-width", 2)
      .on("pointerenter", (e, d) => showTip(e, (t) => {
        t.append(el("div", "t-head", `${r.name} · round ${d.round}`));
        t.append(el("div", "t-val", `BJP ${d.BJP} · TMC ${d.TMC}`));
      })).on("pointermove", moveTip).on("pointerleave", hideTip);
    svg.append("rect").attr("x", x(r.rep) - 6).attr("y", y - 6).attr("width", 12).attr("height", 12)
      .attr("transform", `rotate(45,${x(r.rep)},${y})`).style("fill", "none").style("stroke", "var(--ink)").style("stroke-width", 2)
      .on("pointerenter", (e) => showTip(e, (t) => {
        t.append(el("div", "t-head", `${r.name} · reported by PTI`));
        t.append(el("div", "t-val", `BJP ${r.rep}`));
      })).on("pointermove", moveTip).on("pointerleave", hideTip);
  });
  svg.append("text").attr("class", "label-2").attr("x", L).attr("y", H - 2).text("BJP seats of 63 (2019 votes)");
})();

// ---------- are real maps outliers? (diverging lollipop, one row per state) ----------
(function outlierChart() {
  const year = { AS: "2023", JK: "2022" };
  const pos = (r) => 100 * (r.share_of_ensemble_below + r.share_of_ensemble_equal / 2);
  const d = res.case_studies.filter((r) => r.seats >= 4).map((r) => ({ ...r, p: pos(r) })).sort((a, b) => b.p - a.p);
  const rowH = 17, T = 30, W = 560, L = 190, R = 16, H = T + d.length * rowH + 40;
  const x = d3.scaleLinear().domain([0, 100]).range([L, W - R]);
  const svg = d3.select("#outlier-chart").attr("viewBox", `0 0 ${W} ${H}`);
  svg.append("line").attr("x1", x(50)).attr("x2", x(50)).attr("y1", T - 8).attr("y2", H - 34).style("stroke", "var(--axis)");
  [0, 50, 100].forEach((v) => svg.append("text").attr("class", "chart-text").attr("x", x(v)).attr("y", H - 20)
    .attr("text-anchor", v === 0 ? "start" : v === 100 ? "end" : "middle").text(`${v}%`));
  svg.append("text").attr("class", "label-2").attr("x", L).attr("y", H - 4).text("← fewer NDA seats than neutral maps");
  svg.append("text").attr("class", "label-2").attr("x", W - R).attr("y", H - 4).attr("text-anchor", "end").text("more →");
  svg.append("text").attr("class", "label-2").attr("x", x(50)).attr("y", T - 14).attr("text-anchor", "middle").text("typical");
  const g = svg.selectAll("g.o").data(d).join("g").attr("class", "o").attr("transform", (r, i) => `translate(0,${T + i * rowH + 6})`);
  const strong = (r) => r.p >= 84 || r.p <= 16;
  g.append("text").attr("class", (r) => (year[r.code] ? "label" : "chart-text")).attr("x", L - 10).attr("y", 4).attr("text-anchor", "end")
    .text((r) => `${STATE[r.code].name} (${year[r.code] || "2008"})`);
  g.append("line").attr("x1", x(50)).attr("x2", (r) => x(r.p)).attr("y1", 0).attr("y2", 0)
    .style("stroke", (r) => (strong(r) ? "var(--ink)" : "var(--axis)")).style("stroke-width", 2);
  g.append("circle").attr("cx", (r) => x(r.p)).attr("r", 4.5)
    .style("fill", (r) => (strong(r) ? "var(--ink)" : "var(--axis)")).style("stroke", "var(--surface)").style("stroke-width", 2);
  g.append("rect").attr("x", 0).attr("y", -8).attr("width", W - R).attr("height", rowH).style("fill", "transparent")
    .on("pointerenter", (e, r) => showTip(e, (t) => {
      t.append(el("div", "t-head", `${STATE[r.code].name} · actual map (${year[r.code] || "2008"}) · ${r.seats} seats`));
      t.append(el("div", "t-val", `NDA ${r.actual_map_nda} · neutral median ${r.ensemble_median}`));
      tipRow(t, "Neutral maps giving the NDA fewer", `${(100 * r.share_of_ensemble_below).toFixed(0)}%`);
      tipRow(t, "Equal", `${(100 * r.share_of_ensemble_equal).toFixed(0)}%`);
      tipRow(t, "More", `${(100 * r.share_of_ensemble_above).toFixed(0)}%`);
    })).on("pointermove", moveTip).on("pointerleave", hideTip);
})();

// ---------- robustness ----------
(function robustChart() {
  const variants = [
    ["main", "Assembly-segment votes, ±10% (main run)"],
    ["pc", "Votes per Lok Sabha seat only, ±10%"],
    ["tol05", "Assembly-segment votes, ±5% band"],
  ];
  const rb = res.robustness;
  const W = 1000, rowH = 78, T = 34, H = T + variants.length * rowH + 30, L = 270, R = 30;
  const all = rb.flatMap((r) => [r.worst_NDA, r.best_NDA]);
  const x = d3.scaleLinear().domain([Math.min(300, d3.min(all) || 300) - 10, Math.max(580, d3.max(all) || 580) + 10]).range([L, W - R]);
  const svg = d3.select("#robust-chart").attr("viewBox", `0 0 ${W} ${H}`);
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - 26})`).call(d3.axisBottom(x).ticks(10).tickSizeOuter(0));
  [[413, "majority 413"], [550, "two-thirds 550"]].forEach(([v, t]) => {
    svg.append("line").attr("class", "ref").attr("x1", x(v)).attr("x2", x(v)).attr("y1", T - 14).attr("y2", H - 26);
    svg.append("text").attr("class", "label-2").attr("x", x(v) + 5).attr("y", T - 6).text(t);
  });
  const missing = [];
  variants.forEach(([k, name], i) => {
    const y0 = T + i * rowH + 18;
    svg.append("text").attr("class", "chart-text").attr("x", L - 14).attr("y", y0 + 16).attr("text-anchor", "end").text(name);
    const rows = rb.filter((r) => r.variant === k);
    if (!rows.length) {
      missing.push(name);
      svg.append("text").attr("class", "label-2").attr("x", x(450)).attr("y", y0 + 16).attr("text-anchor", "middle").text("running, results soon");
      return;
    }
    rows.forEach((r, j) => {
      const y = y0 + j * 14;
      svg.append("line").attr("x1", x(r.worst_NDA)).attr("x2", x(r.best_NDA)).attr("y1", y).attr("y2", y).style("stroke", "var(--grid)").style("stroke-width", 4);
      [[r.worst_NDA, VAR.I, "Worst for NDA"], [r.neutral_NDA, "var(--ink)", r.neutral_reference], [r.best_NDA, VAR.N, "Best for NDA"]].forEach(([v, c, lab]) =>
        svg.append("circle").attr("cx", x(v)).attr("cy", y).attr("r", 5.5).style("fill", c).style("stroke", "var(--surface)").style("stroke-width", 2)
          .on("pointerenter", (e) => showTip(e, (t) => {
            t.append(el("div", "t-head", `${name} · round ${r.round}`));
            t.append(el("div", "t-val", `${v} NDA seats`));
            tipRow(t, "", lab);
          })).on("pointermove", moveTip).on("pointerleave", hideTip));
    });
  });
  $("#robust-note").textContent = missing.length
    ? `Still running: ${missing.join("; ")}. Finished rounds appear here as soon as they complete.`
    : "Each line is one independent round. With coarser vote data the range shrinks from about 230 to about 145 seats; a ±5% band changes it little. Round 3 at ±5% is understated: Maharashtra's map could not be optimised in that round (see results/robustness_s824.md).";
})();
