# Process log: what was done, in what order, and why

This is a chronological record of the work, including dead ends, written as it happened. Times are IST on 7 December 2026. Git commit hashes (added as each phase is committed) are the authoritative timeline: GitHub records when each commit was pushed.

---

## Step 0 — Understanding the request (~00:50)

* Read the owner's request (see [prompts.md](prompts.md)).
* Researched the bill: web search, then PRS, Wikipedia, Al Jazeera and a Substack explainer (summary in [bill.md](bill.md)). Key facts for the design: the 132nd Amendment gives every state **+50% seats (543 → 824)**, freezes state shares, and has boundaries drawn on **Census 2011** data by a centrally appointed commission.
* Tried to read the YouTube video. The title was available; transcripts were rate-limited (HTTP 429). The description and linked sources sheet were retrieved later (see [video_notes.md](video_notes.md)).
* Asked four clarifying questions before the owner went to sleep (answers in [prompts.md](prompts.md)): push freely; run **3 independent rounds**; simulate **824 and 543** seats; **optimise NDA, report BJP**; short AI-disclosure note.

## Step 1 — Environment (~01:00)

* Python 3.12 virtual environment via `uv`. GerryChain 1.0 (rustworkx backend), GeoPandas, Shapely 2, rasterio, exactextract. Pinned versions are in `requirements.txt`.
* Machine: Apple M4 Pro, 12 cores, 24 GB RAM.

## Step 2 — Finding boundary data (no vote data) (~01:03–01:13)

Requirement: polygons for the **current** assembly constituencies (ACs) used in the 2024 Lok Sabha election, because 2024 results are reported per AC segment.

| Tried | Outcome |
|---|---|
| DataMeet `maps/assembly-constituencies` (`India_AC.shp`) | Downloaded. Its README warns that Assam, J&K, Jharkhand, Manipur, Nagaland and Arunachal are pre-delimitation boundaries (correct for the last four, since their 2008 delimitation was deferred; wrong for Assam and J&K). |
| `raw.githubusercontent.com` | ~1 KB/s throughput. Switched to the jsDelivr CDN mirror of the same commits. |
| garudadevdataservices/indian_mlas `india_asm.geojson` | Geometry-only file (we printed **only the column names** to confirm it carries no results). Includes **post-2022 J&K** ACs. Assam is still pre-2023. Missing 20 Gujarat ACs (Ahmedabad 45–56, Surat 160–167) and 4 MP ACs (Indore 205–208); those areas are covered by a neighbouring polygon. |
| yashveeeeeeer/india-geodata release `electoral-boundaries-2026-11` | 2024-reference **543-seat PC map**, **Assam 2023 PCs**, J&K 2022 ACs/PCs, Sikkim 2024 ACs, Ladakh PC. |
| saisantoshv3/assemnbly_gis_files | **Post-2023 Assam ACs** (126), extracted from the ECI 2026 results portal. Geometry only (columns checked). |
| Other files in those repos containing election results (`india_asm.xlsx`, results tables) | **Deliberately not downloaded** during the blind phase. |

## Step 3 — Population (~01:15)

* The bill uses **Census 2011**. Census population is not published per AC, so we used the **WorldPop 2011 1 km** gridded population for India (CC BY 4.0). Its national sum is 1.2112 bn against the census figure of 1.2109 bn.
* Raster sums were taken per polygon with exact pixel-coverage weighting (`exactextract`), then **rescaled per state to the official Census 2011 totals** (`data/reference/states.csv`, checked against Wikipedia's census table; Ladakh and Manipur use full census figures). Scale factors are in `data/processed/state_population_scaling.csv`. Most are within ±2%; small island and city UTs are higher because 1 km pixels clip at coastlines.

## Step 4 — One clean AC layer (`scripts/01_build_ac_layer.py`) (~01:20)

* Base: garudadev ACs. Replaced with better sources for Assam (post-2023), Sikkim (2024 reference) and the UTs without assemblies (A&N, Chandigarh, DNH&DD, Lakshadweep, Ladakh: the Lok Sabha seat polygon is used as one pseudo-AC).
* Gaps against the 2024 PC polygons: one populated gap (>150k people) became a "missing-AC block" (Ahmedabad). 48 small populated slivers were merged into the neighbouring AC.
* Result: 4,105 polygons covering all 543 seats, with population summing exactly to 1,210,854,977.
* **Rule fixed now, applied in phase 2:** when a 2024 results row refers to an AC that has no polygon of its own (e.g. Ahmedabad, Surat, Indore city ACs), its votes are assigned to the polygon of the same Lok Sabha seat that covers its area (the missing-AC block if present, otherwise the most populous AC polygon in that seat).

## Step 5 — Building blocks (`scripts/02_build_units.py`) (~01:25)

* Problem: under the bill UP gets 120 seats but has only 403 ACs (~3.4 per seat), too coarse to hit ±10% population equality. So every AC is cut into population-balanced pieces by **recursive population bisection**, sized so that one 824-seat constituency is about **16 pieces** (about 24 at 543 seats). Pieces nest inside ACs, so the real 2024 map is still exactly representable.
* 13,331 pieces. Each gets its 2011 population (exact zonal sum, rescaled to the AC total) and its **2011 census district** (for the "respect administrative boundaries" criterion).
* Adjacency graph per state, tolerant of sliver gaps between sources: two pieces are neighbours if they share at least ~150 m of border. Islands and enclaves are linked to their nearest piece (1 link in DNH&DD, 4 in Puducherry, 1 in West Bengal).
* Known modelling assumption (documented in [methodology.md](methodology.md)): votes are later spread **uniformly within each AC**, because results are not public below the AC level.

## Step 6 — Algorithm choice and benchmark (~01:30)

* GerryChain **ReCom** (recombination) proposals: merge two adjacent constituencies, draw a random spanning tree, and cut it into two population-balanced halves. This is the standard tool in academic redistricting analysis. Each step takes ~1 ms on UP.
* Hard rules for **every** plan: contiguity, and population within **±10%** of the state ideal.
* The neutral score was fixed before any vote data existed: boundary length / typical constituency width + 1 × (2011-district splits) + 100 × (mean |population deviation|).

## Step 7 — Blind phase run (`scripts/03_blind_phase.py`) (~01:35, running)

* 2 scenarios × 3 rounds × 36 states/UTs = 216 independent tasks, each with its own seed derived from `(round seed, scenario, state)`.
* Per task: (a) 1,000-plan neutral ensemble (ReCom random walk after burn-in); (b) neutral map from short-burst optimisation of the vote-blind score.
* Inspiration from the video's linked sources: the West Bengal simulation by Yogendra Yadav with Prateik Mahajan (Yale) and a Harvard team. **Added a replication experiment for phase 3.**

*(log continues below as phases complete)*
