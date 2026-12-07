# Process log: what was done, in what order, and why

A chronological record of the work, including dead ends and mistakes, written as it happened. All times are **IST, 7 December 2026**. Exact times come from file creation/modification timestamps (`stat`), run logs (`logs/`, committed) and git commit times; they are collected in [timeline.md](timeline.md). Durations are wall-clock.

---

## Step 0 — Understanding the request (00:50 → 01:02, ~12 min)

* 00:42:48 — the owner created the empty repository.
* ~00:50 — read the owner's request ([prompts.md](prompts.md)).
* 00:51–00:55 — researched the bill: one web search, then a sub-agent read PRS, Wikipedia, Al Jazeera and a Substack explainer (summary in [bill.md](bill.md)). Key facts for the design: the 132nd Amendment gives every state **+50% seats (543 → 824)**, freezes state shares, and has boundaries drawn on **Census 2011** data by a centrally appointed commission.
* 00:53–00:57 — tried to read the YouTube video. The title was available; the transcript download was rate-limited (HTTP 429 at 00:56:50). The description and the linked sources sheet were retrieved later (01:25:54 and 01:26:12; see [video_notes.md](video_notes.md)).
* ~00:58–01:01 — asked four clarifying questions before the owner went to sleep (answers in [prompts.md](prompts.md)): push freely; run **3 independent rounds**; simulate **824 and 543** seats; **optimise NDA, report BJP**; short AI-disclosure note.

## Step 1 — Environment (01:02:43 → 01:03:00, ~20 s)

* Python 3.12 virtual environment via `uv` (the system Python 3.15 lacked geo wheels). GerryChain 1.0 (rustworkx backend), GeoPandas, Shapely 2, rasterio, exactextract. Pinned versions are in `requirements.txt`.
* Machine: Apple M4 Pro (8 performance + 4 efficiency cores), 24 GB RAM.

## Step 2 — Finding boundary data, no vote data (01:03 → 01:13, ~10 min)

Requirement: polygons for the **current** assembly constituencies (ACs) used in the 2024 Lok Sabha election, because 2024 results are reported per AC segment.

| Time | Tried | Outcome |
|---|---|---|
| 01:03–01:07 | DataMeet `maps/assembly-constituencies` via `raw.githubusercontent.com` | ~1 KB/s throughput; the 6 MB file did not finish in 3 minutes. Cancelled. |
| 01:07–01:10 | Search for current-delimitation AC files | Sub-agent found nothing directly usable; a GitHub API search found the candidates below. |
| 01:10:15 | DataMeet `India_AC.shp`, via the jsDelivr CDN mirror | Downloaded in seconds. Its README warns that Assam, J&K, Jharkhand, Manipur, Nagaland and Arunachal are pre-delimitation boundaries (correct for the last four, since their 2008 delimitation was deferred; wrong for Assam and J&K). |
| 01:10:20 | garudadevdataservices/indian_mlas `india_asm.geojson` | Geometry-only file (we printed **only the column names** to confirm it carries no results). Includes **post-2022 J&K** ACs. Assam is still pre-2023. 20 Gujarat ACs (Ahmedabad 45–56, Surat 160–167) and 4 MP ACs (Indore 205–208) have no polygon of their own; their areas are covered by a neighbouring polygon. |
| 01:12:01 | yashveeeeeeer/india-geodata release `electoral-boundaries-2026-11` | 2024-reference **543-seat PC map**, **Assam 2023 PCs**, J&K 2022 ACs/PCs, Sikkim 2024 ACs, Ladakh PC. |
| 01:12:12 | saisantoshv3/assemnbly_gis_files | **Post-2023 Assam ACs** (126), extracted from the ECI 2026 results portal. Geometry only (columns checked). |
| — | Other files in those repos containing election results (`india_asm.xlsx`, results tables) | **Deliberately not downloaded** during the blind phase. |

## Step 3 — Population (01:13 → 01:18, ~5 min)

* 01:13:16–01:15:43 — downloaded the **WorldPop 2011 1 km** gridded population for India (19 MB, CC BY 4.0). The bill uses **Census 2011**, and census population is not published per AC. The raster's national sum is 1.2112 bn against the census figure of 1.2109 bn.
* 01:16–01:18 — a sub-agent retrieved the Census 2011 state table (Wikipedia). Written to `data/reference/states.csv` at 01:18:06; Ladakh and Manipur use full census figures. The table sums exactly to **1,210,854,977**, and the 543 → 824 seat rule (×1.5, odd rounded up) was verified for all 36 states/UTs.
* Raster sums were taken per polygon with exact pixel-coverage weighting (`exactextract`), then **rescaled per state to the official Census 2011 totals**. Scale factors are in `data/processed/state_population_scaling.csv`. Most are within ±2%; small island and city UTs are higher because 1 km pixels clip at coastlines.

## Step 4 — One clean AC layer, `scripts/01_build_ac_layer.py` (01:18 → 01:20, ~2 min; the script runs in ~5 s)

* First attempt failed (mixed geometry types after repairing invalid polygons). Fixed with a polygon-only cleaning helper (`src/delim/geo.py`).
* Base: garudadev ACs. Replaced with better sources for Assam (post-2023), Sikkim (2024 reference) and the UTs without assemblies (A&N, Chandigarh, DNH&DD, Lakshadweep, Ladakh: the Lok Sabha seat polygon is used as one pseudo-AC).
* Gaps against the 2024 PC polygons: one populated gap (>150k people) became a "missing-AC block" (Ahmedabad). 48 small populated slivers were merged into the neighbouring AC.
* Result at 01:19:46: 4,105 polygons covering all 543 seats, with population summing exactly to 1,210,854,977.
* A check showed that the Ahmedabad, Surat and Indore city ACs that lack polygons are absorbed into a neighbouring AC polygon of the same Lok Sabha seat (e.g. one "Ahmedabad West" polygon holds ~4.6 M people).
* **Rule fixed now, applied in phase 2:** when a 2024 results row refers to an AC with no polygon of its own, its votes are assigned to the polygon of the same Lok Sabha seat that covers its area: the missing-AC block if present, otherwise the most populous AC polygon in that seat.

## Step 5 — Building blocks, `scripts/02_build_units.py` (01:20 → 01:21:27, ~1.5 min; the script runs in 10 s)

* Problem: under the bill UP gets 120 seats but has only 403 ACs (~3.4 per seat), too coarse to hit ±10% population equality. So every AC is cut into population-balanced pieces by **recursive population bisection**, sized so that one 824-seat constituency is about **16 pieces** (about 24 at 543 seats). Pieces nest inside ACs, so the real 2024 map is still exactly representable.
* 13,331 pieces. Each gets its 2011 population (exact zonal sum, rescaled to the AC total) and its **2011 census district** (for the "respect administrative boundaries" criterion).
* Adjacency graph per state, tolerant of sliver gaps between sources: two pieces are neighbours if they share at least ~150 m of border. Islands and enclaves are linked to their nearest piece (1 link in DNH&DD, 4 in Puducherry, 1 in West Bengal).
* Known modelling assumption (documented in [methodology.md](methodology.md)): votes are later spread **uniformly within each AC**, because results are not public below the AC level.

## Step 6 — Algorithm choice and benchmark (01:22 → 01:25, ~3 min)

* GerryChain **ReCom** (recombination) proposals: merge two adjacent constituencies, draw a random spanning tree, and cut it into two population-balanced halves. This is the standard tool in academic redistricting analysis.
* First benchmark crashed: GerryChain 1.0 relabels nodes internally (rustworkx), so node data must be looked up through a mapping. Fixed in `StateContext.arr`.
* Benchmark: ~1 ms per ReCom step on UP (120 districts, 1,918 pieces).
* Hard rules for **every** plan: contiguity, and population within **±10%** of the state ideal.
* The neutral score was fixed before any vote data existed: boundary length / typical constituency width + 1 × (2011-district splits) + 100 × (mean |population deviation|). The population weight was raised from 20 to 100 before the full run so that equal population counts for more.

## Step 7 — Blind phase, run 1 (01:25:18 → 01:52:36, 27 min, **crashed**)

* 2 scenarios × 3 rounds × 36 states/UTs = 216 independent tasks, each with its own seed derived from `(round seed, scenario, state)`.
* Per task: (a) a 1,000-plan neutral ensemble (ReCom random walk after burn-in); (b) a neutral map from short-burst optimisation of the vote-blind score.
* 11 parallel workers (all performance and efficiency cores).
* While it ran: wrote the docs, and committed and pushed **Phase 0** (code + docs, no outputs) at **01:31:04** as `6cde88d`.
* 01:26:12 — the video's linked sources sheet named a West Bengal simulation by Yogendra Yadav with Prateik Mahajan (Yale) and a Harvard team. **Added a replication experiment for phase 3.**
* **Crash:** after 27 minutes and 51 finished tasks, **Lakshadweep (2 seats under the bill)** could not produce a valid starting plan at ±10%, because its population sits on a few indivisible islands. One worker's exception aborted the whole process pool, and all finished results (held in memory) were lost.

## Step 7a — Fixes (01:52 → 01:57, ~5 min)

All made **before any vote data was touched**:
1. Each task writes its result to disk as soon as it finishes, and the script resumes from those files.
2. A failing task is reported and the others carry on.
3. A random starting plan is retried with fresh seeds (Gujarat at 543 seats failed 1 time in 3 by chance).
4. Only if ±10% is infeasible for a state, its band is widened step by step (±15%, ±20%, ±30%, ±50%). The tolerance used is recorded per state in `neutral_plan_metrics.csv`. Tested: Lakshadweep at 824 seats needs ±15% (01:55:52); Gujarat succeeds at ±10% on retry (01:57:41).

## Step 7b — Run 2 (01:57:49 → 02:05:01, stopped by us)

* Relaunched with 11 workers. At ~02:04 the owner reported the Mac **running hot (CPU cores at 90–99 °C)** and asked for a cooler approach, accepting a longer run.
* Stopped run 2. Its in-flight tasks were lost (about 7 minutes of work); the two saved tasks were kept.

## Step 7c — Cool mode (02:05:10 → 02:09:02)

* Run 3 relaunched with **4 workers under macOS background QoS** (`taskpolicy -b`). This keeps the work on the efficiency cores at the lowest scheduling priority; each worker shows ~50–60% CPU.
* Meanwhile (02:06) the neutral optimiser was made cheaper per step: the plan array is updated from GerryChain's per-step `flips` instead of being rebuilt from all nodes. Verified correct: 0 mismatches against the full rebuild over 200 steps × 2 runs.
* **Reproducibility finding:** that check showed that **GerryChain 1.0 ReCom chains are not bit-for-bit reproducible even with fixed seeds**. Two runs of the original, unmodified code from the same seed diverged. The starting plans *are* reproducible. Consequence: re-running gives statistically equivalent plans, not identical ones. This is why the exact plans produced are published and the three independent rounds are reported separately.
* Run 3 was stopped after 4 minutes (02:09:00), and **run 4** started at **02:09:02** with the faster code (4 workers, background QoS).

## Step 7d — Too slow on efficiency cores; final configuration (02:09 → 02:43)

* Run 4 completed no task in 34 minutes. A benchmark (02:42) showed ReCom steps take **~11 ms on background-QoS efficiency cores versus ~1 ms on a performance core**. At that speed the blind phase alone would need about 7 hours.
* Final configuration, chosen to balance heat against time (the owner accepted a longer run):
  * **3 workers** at reduced priority (`nice`) on any core: about a quarter of the original 11-worker load;
  * neutral-map optimiser budget reduced from 400·k + 1,000 to **150·k + 500 bursts** (k = seats in the state). Ensemble settings are unchanged.
* The two tasks saved under the old budget were deleted and re-run, so every state and round uses identical settings.
* **Run 5** started at **02:43:22**.

## Step 7e — Still too hot; one worker (03:10)

* Run 5 was fast (UP at 120 seats in ~4 min per round; 65 of 216 tasks done by 03:09), but at ~03:09 the owner reported performance cores at **95–103 °C** even with 3 workers.
* Stopped run 5 (its 65 finished tasks are kept) and started **run 6 at 03:10:13 with a single worker** at the lowest practical priority (`nice -n 15`). Same parameters, so results are identical in kind to the tasks already finished.

## Step 7f — Thermal guard (03:15 → 03:22)

* At the owner's request, temperatures are now monitored so no core exceeds 95 °C.
* `tools/cpu_temps.py` reads the HID "PMU tdie" sensors, but these under-report relative to the per-core readings in the owner's monitoring app. `tools/smc_temps.py` instead reads the Apple SMC per-core sensors (the `Tp*`/`Te*` keys, no sudo needed), which match the app. With one worker the hottest sensor read 83.5 °C.
* `tools/thermal_guard.py`, started at 03:22:26, checks the hottest SMC CPU sensor every 3 s. It **pauses (SIGSTOP)** every Python process from this repository's virtualenv when any sensor reaches **90 °C** and **resumes** them below **80 °C**. Every minute's reading and every pause/resume is logged to `logs/thermal_guard.log`.

## Step 8 — Blind phase complete (03:46:37) and phase-1 outputs (03:53 → 03:55)

* Run 6 finished the remaining 151 tasks in 2,184 s (36 min) on one worker. During it the hottest CPU sensor stayed at 82–84 °C, and the guard never needed to pause.
* `scripts/04_phase1_maps.py` (~20 s): maps, summary and SHA-256 manifest. The first version of the maps showed hairline gaps between building blocks from different source files; these are closed for display only (300 m buffer in and out).
* Vote-blind summary (`outputs/phase1_blind/summary.csv`):

| Plan | Seats | Mean abs. population deviation (seat-weighted) | Worst constituency deviation | 2011-district splits | Boundary length (km) |
|---|---:|---:|---:|---:|---:|
| Neutral, 543 seats, rounds 1/2/3 | 543 | 2.9% / 2.8% / 3.1% | ±9.5% | 435 / 455 / 433 | 83,399 / 83,000 / 83,351 |
| Neutral, 824 seats, rounds 1/2/3 | 824 | 3.4% / 3.3% / 3.3% | ±9.8% (Lakshadweep, ±15% band) | 761 / 768 / 781 | 104,856 / 104,756 / 104,904 |
| **Current 2024 map** (2008 delimitation), measured on 2011 population | 543 | **10.0%** | **+107%** (Telangana's Malkajgiri) | 466 | 100,417 |

* Observation (vote-blind): on Census 2011 population, today's constituencies are far less equal than the neutral maps. Their average deviation is about 10%, and one seat has more than twice its state's ideal population, because the current map was drawn on 2001 data.

## Step 9 — Phase 1 committed, vote data enters (03:54:46 → 04:13)

* **03:54:46 — commit `cc050f5` pushed**: all neutral plans, ensembles, metrics, maps and `MANIFEST.sha256`. Only after this push were election results looked for or downloaded.
* 03:55 — searched for 2024 results by assembly segment. Findings:
  * OpenCity's "Assembly Segment Level Voting Data … 2024" (source: ECI) sits behind a Cloudflare bot check. An automated download with browser-like headers was **refused by the assistant's safety classifier**, and in the built-in browser the site showed a bot-verification page. **We did not try to bypass it.**
  * The ECI 2024 results portal pages tried returned 404.
  * A background sub-agent was started at ~03:57 to look for other open sources (GitHub, ECI statistical reports, data.gov.in, Dataverse/Zenodo).
* 03:57:15 — downloaded the **official PC-level 2024 results** (ECI, "Constituency-wise Detailed Result", data.gov.in, GODL licence; archived in the india-geodata release `electoral-results-eci-2026-11-28`). 8,901 candidate rows, 542 PCs (Surat was uncontested), EVM and postal votes per candidate.
* 03:59 — alliance tables written (`data/reference/alliances_2024.csv`, Kerala UDF/LDF override). Pooling rule: parties of one alliance are pooled in a state only where they did not stand against each other.
* **Validation:** candidate totals give NDA 292 + Surat (unopposed BJP) = **293**, INDIA **234**, others **16**, BJP 239 + 1 = **240**, matching the official 2024 result.
* 04:01 — the end-to-end scoring pipeline was tested on the PC-level path (votes spread by population inside each PC). Scoring the actual 2024 map reproduces **all 543 winners exactly** (0 mismatches).
* Speed fixes for the optimiser (04:02–04:09):
  * Competitors under 3% statewide that won no 2024 seat are merged into one "Minor" competitor. UP had 428 competitors, mostly independents; this changes no outcome.
  * The burst length is adaptive: 10 → 100 steps while stalled. Tested on UP (120 seats, PC-level votes): the plain version plateaued at 74 NDA seats; the adaptive one reached 77 (best case) and 39 (worst case), from a neutral 57.

## Step 10 — Assembly-segment results found and checked (04:14 → 04:21)

* 04:16 — the sub-agent (19.5 min, 90 tool calls) found **ECI Statistical Report 34, "Details of Assembly Segment of PC"** (2024 and 2019): EVM votes per candidate per assembly segment. The official `.xls` is on eci.gov.in behind a click-through agreement pop-up, and data.gov.in republishes it under GODL-India. We used a **tidy CSV derived from that .xls** on GitHub (repository `Axelpuff/cs2380-final-project`, which also holds a byte-identical copy of the ECI .xls), fetched via jsDelivr at 04:17 (SHA-256 in `data/raw_manifest_phase2.sha256`).
* 04:14–04:17 — while waiting, a PC-level-vote gerrymander run had started as a robustness variant. It was stopped once segment data arrived (1 task finished, kept) and will be resumed if time allows. (It was resumed later, in step 15.)
* **Checks** (`scripts/05a_parse_ac_results.py`):
  * Summed per PC and party, the segment EVM votes equal ECI Report 33's EVM votes **exactly for all 8,356 party-PC pairs (0 votes difference)**. This would have caught any swapped rows.
  * 4,134 segment records in 542 PCs. Surat is absent because it was uncontested. 11 virtual "special polling" segments (J&K migrant and Manipur displaced voters) have no territory, so their votes are spread over their PC.
  * 17 ACs carry a different PC number in the boundary file than in the official results. The official numbering is used (`data/processed/ac_pc_corrections_2024.csv`).
  * 19 ACs have no polygon of their own: 15 in Ahmedabad and Surat, 4 in Indore. They follow the phase-1 rule (the most populous AC polygon of the same PC). In practice that is each city's large polygon, except Surat's Limbayat, Udhna and Majura (Navsari PC), which go to neighbouring Choryasi. That is a few km off but inside the same urban area.
* **Validation:** rebuilding the actual 2024 map from building-block votes reproduces **all 543 winners** (NDA 293, INDIA 234, others 16, BJP 240).
* 2019 (West Bengal only, for the replication): reproduces the 2019 result (TMC 22, BJP 18, INC 2).

## Step 11 — Scoring the blind plans (04:20)

* `scripts/06_score_plans.py 2024`: every neutral map and all 6,000 ensemble maps scored with 2024 votes. The phase-1 files were read but not modified; their hashes still match `MANIFEST.sha256`.

## Step 12 — Gerrymander runs (04:20:39 → 04:24)

* `scripts/07_gerrymander.py 60 2024`: 432 tasks (2 scenarios × 3 rounds × 36 states × 2 directions), 60 bursts per seat with adaptive length. Each run starts from that round's neutral map; shape bounds come from the same round's ensemble. 2 workers.
* `scripts/07_gerrymander.py 60 2019 WB`: West Bengal replication, 1 worker.
* Thermal guard tightened at 04:21 to a 1 s interval, pause at 88 °C, resume at 75 °C. Observed peaks ~91 °C, because a hot spot climbs from ~60 to ~90 °C within a second of resuming. That is below the owner's 95 °C limit, at roughly 50% duty.

### Step 12a — Temperature overshoot and the final one-worker setup (04:23 → 04:27)

* **04:23:15–04:23:53 — the guard logged 6 readings at or above 95 °C (peak 95.8 °C)**, above the owner's 95 °C limit. Three busy processes (2 main + 1 West Bengal worker) were running. The guard paused everything at that reading. The sensor is a hot spot that climbs from ~60 °C to ~90 °C within a second whenever several cores run at full speed, so a polling guard alone cannot hold it below 95 °C with three processes.
* Response:
  * stopped the West Bengal run (finished task kept; to be resumed afterwards);
  * guard tightened to 0.5 s polling, pause at 85 °C, resume at 72 °C;
  * with 2 workers, peaks were still ~90 °C, so the main run restarted at 04:24:29 with **1 worker** (2 finished tasks kept).
* With one worker the hottest reading peaks at 85–86 °C, and the guard pauses about 1 s in every 5–10 s. From 04:24:30 to the end of the run the highest logged reading was 91.4 °C (2567 readings). Over the whole night: 2,761 readings logged, 1,290 pauses, and 6 readings ≥ 95 °C, all within 04:23:15–04:23:53. Throughput is similar to two workers paused half the time, with much lower peaks.

## Step 13 — Gerrymanders complete (04:24:29 → 06:20:10)

* Main run (1 worker): all 430 remaining tasks finished at **06:15:23** after 6,648 s of wall-clock time. The summed per-task optimiser time over all 432 tasks was 6,945 s.
* **One task failed:** Bihar, 824 seats, round 1, best case. GerryChain could not split one district pair: "Could not find a possible cut after 100000 attempts". The optimiser was changed so that such a failure ends the current burst and restarts from the best plan so far. The task was re-run at 06:15:23–06:16:04 and succeeded. This change applies only to that task; the other 431 ran without hitting the failure.
* West Bengal 2019 replication (6 tasks) finished at **06:20:08**. Combine and replication tables were written at 06:20:10.
* Diagnostics (`outputs/phase3_gerrymander/diagnostics_2024.csv`):
  * the compactness bound was binding (within 2%) in 36% of tasks, and the district-split bound in 42%;
  * the worst population deviation in any gerrymandered constituency was 9.8%;
  * 6 tasks (Lakshadweep, 824 seats) used the ±15% band.

## Step 14 — Report (06:20:47 → 06:23:55)

* `scripts/08_case_studies.py` (run at 04:22), `scripts/09_report.py` (06:20:47, re-run 06:21:44 after fixing a legend label and map titles), `scripts/10_replication_wb.py` (06:20:10).
* Headline (824 seats, NDA; rounds 1/2/3): neutral 460/453/458; best case 561/566/564; worst case 334/333/328. At 543 seats: neutral 302/301/301; best case 374/375/376; worst case 218/213/216; actual 2024 map 293.
* PC-level vote variant: only the neutral-map scoring was done (neutral maps 458/461/459 at 824 seats). The PC-level gerrymander run (stopped at 04:17 with 1 of 432 tasks done) was not resumed at that point, to save time and heat. It was run in full later (steps 15 and 22).
* The README, results pages and documentation were written and the project committed and pushed.


## Step 15 — Robustness checks (11:18:56 → 15:09; finished in step 22)

The owner answered "Yes, run them" at 11:18:56 to the extra robustness checks: the 824-seat gerrymanders repeated, for all three rounds, (A) with PC-level votes and (B) with a ±5% population band. Method: [methodology.md](methodology.md), §5b.

* **11:19–11:30 — code.**
  * `scripts/07_gerrymander.py` gained `SCEN`, `ROUNDS` and `TOL` options. The main run's settings and seeds are unchanged when they are not set.
  * The ±5% starting maps come from `StateContext.rebalance` (vote-blind).
  * A first version picked district pairs at random and stalled on the last one or two out-of-band constituencies: UP took 96 s, and Karnataka had not finished after 100 s. The final version always redraws an out-of-band constituency with one of its neighbours: UP 35 s, Karnataka 20 s, Himachal 0 s (already in band). The rebalanced maps are within the shape bounds (UP: 14,578 km of boundary against a bound of 17,563).
  * At ±5%, GerryChain sometimes cannot split a district pair ("Could not find a possible cut after 100000 attempts"). For the ±5% runs only, it now tries another pair instead (`allow_pair_reselection`).
* **Thermal guard.**
  * The guard recognised only processes started with the virtualenv's full path. A test started at 11:20 with a relative path ran unguarded and reached **86.2 °C** at 11:22:53 (the guard logged a pause with 0 processes stopped).
  * The guard was fixed at 11:24:41 to also recognise relative-path launches from this folder, and from 11:31:22 it logs **every reading ≥ 90 °C**. On start it now also resumes any process a previous guard left paused.
* **11:30:40 — run started** (`scripts/11_robustness.sh`, 1 worker, niced; rounds interleaved: round 1 A, round 1 B, round 2 A, …). One PC-level task finished at 04:17 (UP, round 1, worst case, same settings) was kept.
* **11:39:48–11:39:57 — four readings between 92.4 and 94.4 °C** while this project's processes were already paused by the guard. The heat came from another app: VS Code's file search (ripgrep) was using ~7 CPU cores at that moment. The guard can pause only this project's processes. The readings stayed below the owner's 95 °C limit.
* Round 1, PC-level votes: 11:30:41 → 11:59:11 (28 min 30 s). Round 1, ±5% band: 11:59:11 → 12:28:18. Round 2, PC-level votes: 12:28:18 → 13:01:53. The rest: step 22.

## Step 16 — Maps redrawn on India's full official outline (12:00 → 12:05)

* The owner pointed out that the national maps cut Jammu & Kashmir and Ladakh off at the edge of their constituencies, and asked for the full map of India as per the Government of India.
* **Source.** The Census of India 2011 district map (DataMeet digitisation, already in `data/raw/census2011_districts/`, used since phase 0 for district splits) shows the whole of J&K and Ladakh. Two areas of it have no 2011 census data or electoral rolls, and so no building blocks: 77,339 km² in the north and west (marked "Data Not Available" in the census map) and 10,252 km² in the east of Ladakh. `src/delim/maps.py` now draws them, hatched and labelled, under every national map, and closes the J&K and Ladakh outlines along India's outer boundary. The areas are cached in `data/processed/india_no_data_areas.gpkg`.
* **Check against official figures.** The outline's extreme points are 37°04.7′ N, 8°04.7′ N (mainland), 6°45.4′ N (Indira Point), 68°11.2′ E and 97°24.9′ E. The Government of India's figures are 37°6′ N, 8°4′ N, 6°45′ N, 68°7′ E and 97°25′ E. This is a digitisation of official census maps, not a file downloaded from a government website (see [limitations](limitations.md)).
* **Not drawn.** The boundary between the two union territories inside the hatched areas, which the source does not contain.
* **Redrawn** (12:02:51–12:04:35): the 14 national maps (7 in `outputs/phase1_blind/maps/`, via the new `--maps-only` option of `scripts/04_phase1_maps.py`, and 7 in `results/figures/`). State maps (UP, West Bengal) and all tables came out byte-identical. The 7 phase-1 images therefore no longer match `MANIFEST.sha256`; the plans and data still do (see [blind_protocol.md](blind_protocol.md)).

## Step 17 — Conclusions page (12:07 → 12:09:27)

* At the owner's request, all conclusions were collected in bullet points in [`CONCLUSIONS.md`](../CONCLUSIONS.md), with a ten-bullet summary ("Conclusions at a glance") placed in the README right after the description of the experiments.
* Every number was re-read from the result files (`results/national_results.csv`, `results/state_ranges_*.csv`, `results/replication_west_bengal.csv`, `results/case_studies.md`, `outputs/phase2_scored/ensemble_national_*`). The vote shares (NDA 44.2%, INDIA 41.8%, BJP 36.9% of valid votes excluding NOTA) were recomputed from ECI Report 33.
* Some figures were newly derived for this page: the share of neutral maps with an NDA majority (100% at 824 seats) or two-thirds (0%), the BJP range across all neutral maps (355–391 at 824 seats; 231–261 at 543), and where the actual 2024 map sits (92.4% of neutral maps give the NDA more than 293, 4.5% fewer, 3.0% equal).
* Two caveats were added to [limitations](limitations.md): seat reservation is not modelled, and Lok Sabha seats are not built from whole assembly constituencies.

## Step 18 — Project website (12:10 → 12:31)

* **Reference.** The owner asked for a visual website and gave https://labs.s1d.me/the-eci-project as a reference for presentation, not for content or design copying. The reference was viewed in the browser. Its presentation ideas were used here:
  * a dark/light theme toggle;
  * a sticky full-India map that changes as the reader scrolls, with short captions;
  * big headline numbers;
  * a stepper under the map;
  * drill-down maps.
  None of its code, text or graphics were copied.
* **Data** (`scripts/13_site_data.py`, 28 s; new dependency `topojson`):
  * 7 constituency maps as TopoJSON, each constituency with its winner, NDA share, margin and 2011 population: the actual 2024 map, plus neutral, best and worst for 824 and 543 seats (round 1);
  * an India base layer (state outlines, India's full outline, the no-data areas of J&K and Ladakh);
  * `results.json` (national and state results, ensembles, case studies, West Bengal, robustness).
  The seat counts in the map files were checked against the published results: all 7 match exactly (e.g. 293/240, 460/381, 561/463, 334/269).
* **Site** (`site/`: one HTML page, one stylesheet, one script; D3 and topojson-client loaded from a CDN; no build step). Sections:
  * hero;
  * the bill;
  * the scroll-through story (2024 result → neutral → best → worst, with a seat bar and majority and two-thirds marks);
  * the range of 3,000 neutral maps;
  * the House (hemicycle) and seats versus votes;
  * a state explorer (worst, neutral and best maps side by side, with tooltips);
  * the video's experiments;
  * robustness;
  * method;
  * open data and timeline;
  * limitations.
* **Neutral design.** Party colours are used only on data marks; all buttons and decoration are black and white. The dark-mode colours were checked with the dataviz palette validator: the only flag is that the grey used for "Others" has low chroma, which is intended for a neutral category.
* **Checked in the browser** at 1400 px (dark and light themes), at 375 px (mobile), and with constituency tooltips. Fixes made while checking:
  * missing values were written as `NaN` (invalid JSON);
  * `round` was read as text, which broke one chart;
  * steps were skipped on fast scrolling;
  * labels were clipped or collided in two charts;
  * on mobile, the story cards covered the map.
* **Publishing.** A GitHub Pages workflow was added first, then replaced at the owner's request by Cloudflare hosting at delimitation.devvrathans.com (step 19).

## Step 19 — Website hosted on Cloudflare (12:33 → 12:41)

* The owner asked to host the site at delimitation.devvrathans.com instead of GitHub Pages, deployed with Wrangler, and to remove the GitHub Pages address. The Pages workflow and the README link were removed.
* **Setup.** `package.json` pins Wrangler 4.171.0 as the only dependency (`npm run deploy`). `wrangler.jsonc` configures a static-assets Worker named `delimitation`: no Worker code, assets from `site/`, a custom domain `delimitation.devvrathans.com`, and no `*.workers.dev` or preview URLs. The configuration follows Cloudflare's docs for static assets and custom domains.
* **Upload check.** A dry run read the 12 files in `site/` (page, stylesheet, script, 9 data files). Nothing else from the repository is uploaded.
* **12:36:48 — first deploy.** The files uploaded, but the custom domain could not be attached ("Can't infer zone from route", code 10082). The domain uses Cloudflare nameservers, but `devvrathans.com` is not a zone in the Cloudflare account Wrangler was logged into. The owner logged Wrangler into the account that owns the domain.
* **12:40:10–12:40:27 — second deploy.** Succeeded: custom domain `delimitation.devvrathans.com` attached (Worker version `c66488de`).
* **Checked live.** The page and data files return HTTP 200 and are served gzip-compressed. The site loads in a browser with the maps drawn and no console errors.
* **Leftover.** The first attempt left an unreachable Worker named `delimitation` in the other account (no domain, no workers.dev URL). It can be deleted at the owner's choice.

## Step 20 — Moved to classic Cloudflare Pages (12:42 → 12:45)

* The owner asked for Cloudflare Pages instead of a Worker.
* **12:42–12:43 — first attempt.** In Wrangler 4.171, `wrangler pages project create` no longer creates a classic Pages project by default. It re-deployed the existing Worker instead (version `446fbfce`, same files). Its notice said that this is now "the latest version of Cloudflare Pages, which is now part of Cloudflare Workers", and that `--force` deploys to the previous version of Pages.
* **The owner chose classic Pages** when asked.
* **Pages project.** `wrangler.jsonc` was switched to a Pages configuration (`pages_build_output_dir: ./site`). At 12:44:10 the project `delimitation` was created with `--force`; it was needed only once. At 12:44:26 the site was deployed (12 files) to `delimitation-bso.pages.dev`. The page and data files return HTTP 200 there.
* **12:44:57 — Worker deleted.** The `delimitation` Worker was deleted to free the custom domain (run from an empty folder, after a dry run, because Wrangler refuses Worker commands in a folder with a Pages config). The custom domain returned 530 until it was attached to the Pages project.
* **Custom domain.** Wrangler cannot attach custom domains to Pages projects, so the owner adds `delimitation.devvrathans.com` under the project's **Custom domains** tab in the dashboard. Cloudflare then creates the DNS record.
* `package.json` now deploys with `wrangler pages deploy --branch main` (`npm run deploy`).

## Step 21 — Thermal guard lowered (13:29)

* At 13:28:50 the hottest sensor read **93.9 °C** while the run was already paused. The temperature had jumped from 64 °C to 89.6 °C within two seconds of resuming, with other apps (Chrome, the window server) also busy.
* To keep more margin below 95 °C, the guard was restarted at 13:29:05 to pause at **80 °C** and resume at **68 °C**. The run continues more slowly. The owner then said they would watch the temperature themselves; the guard kept running as a safety net until 13:32 (step 22).

## Step 22 — Robustness runs finished (13:32 → 15:09)

* **13:32 — more workers.** At the owner's request the remaining runs were restarted on 6 workers, with the thermal guard stopped. The owner said they would watch the temperature. At 13:33 it went back to 2 workers because the laptop heated up too much. Finished tasks were kept at each restart.
* **Maharashtra, round 3, ±5% band.** Both tasks failed: the neutral map could not be brought inside ±5% within the step limit ("MH: could not reach +/-5%").
  * A vote-blind fallback was added: start from a fresh random ±5% map.
  * The two tasks were rerun from 14:33 to 15:08.
  * The fresh map is less compact than the shape limits allow (131 district splits against a bound of 93), so the optimiser could not accept any change. Maharashtra stayed at 31 NDA seats in both directions. Round 3 at ±5% is therefore understated; this is flagged everywhere it is reported.
* **Results** (824 seats, NDA; rounds 1/2/3):
  * PC-level votes: neutral 458/461/459, best 531/528/530, worst 381/386/383; range 150/142/147.
  * ±5% band: neutral reference 460/451/449, best 561/556/543, worst 350/342/352; range 211/214/191 (round 3 understated). *Superseded in step 24: round 3 is now 454 / 558 / 337, range 221.*
  * Main run, for comparison: range 227/233/236.
* All 216 tasks of each version were combined with `scripts/07b_combine.py`; the table was written by `scripts/12_robustness_report.py`.

## Step 23 — Site redesign live, custom domain, final proofreading (15:10 → 16:15)

* **Redesign.** The website (`site/index.html`, `site/assets/style.css`, `site/assets/app.js`, new `site/assets/aback-mark.png`) was redesigned by the owner, outside this log. The data, the charts' figures and the findings did not change. Because `npm run deploy` uploads the whole `site/` folder, the step-22 deploy published the redesign.
* **Custom domain.** The owner attached `delimitation.devvrathans.com` to the Pages project in the dashboard. It returns HTTP 200.
* **Proofreading** (owner's request: "make sure everything is written correctly"). The site, README, conclusions and docs were re-read against the result files. Corrections:
  * The README still said the gerrymanders had not been repeated with PC-level votes. It now gives the robustness results.
  * "Shapes no less compact than ordinary neutral maps" was imprecise. The rule is: no less compact, and no more district splits, than the least compact of 1,000 neutral maps of the same state.
  * Seat shares: the worst-to-best range across rounds is 39.8–68.7%, so the site heading now says 40% to 69% (it said 68%).
  * Wording: the bill "would" enlarge the House (it awaits state ratification); 50% more seats applies to states and UTs; building blocks are of *roughly* equal population; "votes even inside each segment" now reads "votes assumed to be spread evenly within each assembly segment"; plain-language labels in the robustness chart.
  * This log and the timeline: open time ranges filled in, a duplicated timeline row removed, rows put in order.

## Step 24 — Gaps closed before publication; video, share card, assumptions (16:20 → 18:00)

The owner asked to "fix everything which needs to be fixed" so that the experiment has no gaps, and then for a motion-graphics video and a tweet.

* **Maharashtra, round 3, ±5% band: fixed instead of footnoted.**
  * 16:20–16:40 — a test of `rebalance` with 8× the step budget and other seeds still could not bring Maharashtra's round-3 neutral map inside ±5% (26 of 72 seats outside the band at the start).
  * A second test took the fresh random ±5% map (131 district splits) and ran the **phase-1 neutral optimiser** on it under ±5% (vote-blind, same score, same budget of 150k + 500 bursts; 109 s). The result was within every shape bound: 87 splits (bound 93), 10,888 km of boundary (bound 15,003), worst deviation 4.7%. This became the new fallback in `scripts/07_gerrymander.py`.
  * 16:41:56–17:18 — first rerun. Both tasks optimised normally, but each had run the neutral optimiser itself and, because GerryChain is not bit-for-bit reproducible, the two directions started from **different** maps (NDA 36 and 31). Everywhere else both directions share one start (checked: all 104 other ±5% task pairs had identical starts), so these results were set aside (`outputs/phase3_gerrymander_tol05/_superseded/v2_separate_starts/`). The v1 tasks from step 22 are in `_superseded/v1_fresh_random_start/`.
  * 17:18:54–17:55:49 — final rerun. The start is computed once, saved (`_tasks/start_s824_r3_MH.npz`, under a file lock) and shared by both directions. Start: 36 NDA seats, 87 splits, 4.7% deviation. Best case 46, worst case 16 (main run: 50 and 14). Both end within all bounds.
  * Result: ±5% band, round 3: neutral 454, best 558, worst 337, **range 221** (was 191, understated). All three ±5% rounds: 211 / 214 / 221, against 227 / 233 / 236 in the main run. Combined with `scripts/07b_combine.py`; report and figure regenerated by `scripts/12_robustness_report.py`; `site/data/results.json` regenerated.
* **Assumptions written out in full.** A list of every assumption behind the numbers (votes fixed, alliances, votes even within a segment, Census 2011, seats per state, rules, building blocks, meaning of "neutral", optimiser limits, first past the post, what is not modelled) was added to the README ("Assumptions behind every number"), to `CONCLUSIONS.md` ("What every number assumes") and to the website (ten cards before the limitations).
* **West Bengal replication credited and qualified.** The website and `CONCLUSIONS.md` now name who prepared the PTI-reported simulation, link the report, and state that their code and maps are not public, so the comparison is of results, not methods.
* **Other fixes.** West Bengal chart axis spacing on the site; `CITATION.cff` and a "How to cite" section; later commits added to the blind-protocol table.
* **Summary video** (`video/`). A 55.5 s, 1920×1080, 60 fps motion-graphics video, drawn frame by frame on a canvas from `site/data/*.json` and rendered with headless Chrome (puppeteer-core) and ffmpeg. The page refuses to render if the seat counts in the map files differ from the published table. The soundtrack (`video/music.py`) is synthesised from scratch with numpy/scipy (no samples, no third-party recordings), 128 BPM, with hits timed to the scene changes; loudness normalised to −14 LUFS. At the owner's request the boxed labels were re-centred after a first render.
* **Share card.** `site/assets/og.png` (1200×630), drawn by the same code from the same data (`video/og.mjs`), with Open Graph and Twitter card tags in `site/index.html`.
* **Not done (stated in the limitations):** a test with whole assembly constituencies as building blocks, an alternative alliance-pooling rule, and an independent recount script.

