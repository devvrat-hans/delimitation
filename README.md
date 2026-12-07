# Same votes, different lines: simulating India's 2026 delimitation

**How many Lok Sabha seats can boundary-drawing alone move, if every vote stays exactly where it was cast in 2024?**

The Constitution (132nd Amendment) Bill, 2026 would raise the Lok Sabha from 543 to **824 seats**: every state and UT gets 50% more, with state shares frozen until 2051. A Delimitation Commission will redraw every constituency inside each state on Census 2011 data ([what the bill says](docs/bill.md)). Since the bill fixes how many seats each state gets, the one remaining political variable is **where the lines go**. This project measures how much that variable matters.

For every state we drew:

1. **Neutral maps, drawn blind.** Population and geography only: equal population (±10%), contiguous, compact, respecting district boundaries. These maps were committed and pushed to GitHub ([`cc050f5`](https://github.com/devvrat-hans/delimitation/commit/cc050f5), 03:54 IST, 7 Dec 2026) before any election result was downloaded ([blind protocol](docs/blind_protocol.md)).
2. **The same 2024 votes on the neutral maps**, plus 1,000 random neutral maps per state in each round, to show the normal variation.
3. **A best-case and a worst-case gerrymander for the NDA**, under the *same* rules: equal population, contiguity, and shapes no less compact (and with no more district splits) than the least compact of the 1,000 neutral maps.

Everything was run in **three independent rounds**, with different random seeds, for **824 seats** (the bill) and **543 seats** (today's allocation).

**Interactive website: [delimitation.devvrathans.com](https://delimitation.devvrathans.com)**, with maps, the scroll-through story, a state explorer and every chart. The source is in [`site/`](site/), hosted on Cloudflare Pages (project `delimitation`, configured in `wrangler.jsonc`, deployed with `npm run deploy`). To view it locally, run `python3 -m http.server 8765 --directory site` and open http://localhost:8765.

**Summary video** (55 s, 1080p): its source is in [`video/`](video/). Every frame is drawn from the website's data files, and the renderer checks that the maps' seat counts match the published results. Render it with `cd video && npm install && npm run render`.

## Conclusions at a glance

Same 2024 votes throughout (NDA 44.2%, INDIA 41.8%, BJP 36.9%). Numbers are round 1 / round 2 / round 3. All conclusions, with sources and caveats: **[CONCLUSIONS.md](CONCLUSIONS.md)**.

* **Boundaries alone can move about 230 of 824 seats.** The NDA gets 561 / 566 / 564 in the best case for it and 334 / 333 / 328 in the worst case. That runs from short of a majority (413) to above two-thirds (550).
* **Neutral maps give a stable answer.** The neutral map gives the NDA 460 / 453 / 458. All 3,000 random neutral maps give 436–470: always a majority, never two-thirds. The gerrymanders reach about 7 times further than this neutral spread.
* **Seats versus votes.** With 44.2% of votes, the NDA gets ~55% of seats on neutral maps, ~68% in the best case and ~40% in the worst case.
* **The BJP alone** wins a majority only in the best-case gerrymanders (463 / 470 / 465). It gets 373–381 on neutral maps (355–391 across all of them) and 261–269 in the worst case.
* **Most of the range comes from a few states:** Uttar Pradesh (48-seat gap between the worst and best case), Maharashtra (36), West Bengal (22), Karnataka (17), Rajasthan (16).
* **At today's 543 seats the pattern is the same:** best case 374–376, worst case 213–218, neutral maps 286–311. The actual 2024 map's 293 is inside the neutral range, but 92% of neutral maps give the NDA more.
* **The West Bengal simulation reported by PTI was reproduced:** BJP 34–36 seats (reported 36) and 16–17 (reported 17) out of 63, with 2019 votes.
* **Real maps can look unusual without proving intent.** Assam's 2023 map and J&K's 2022 map favour the NDA more than 84% and 90% of neutral maps. But maps drawn in 2008 sit at the edges too, in both directions.
* **Robustness:** with votes known only per Lok Sabha seat, the range shrinks from ~230 to ~145 seats (best 528–531, worst 381–386), still from short of a majority to well above it. A tighter ±5% population band barely changes it (211–221 seats). The neutral results hardly move. Details: [`results/robustness_s824.md`](results/robustness_s824.md).
* **Not a forecast.** Votes and alliances are held fixed, and the best and worst cases are what our optimiser found, so the true range is probably wider. The study takes no position on the bill or any party ([limitations](docs/limitations.md)).

## Assumptions behind every number

* **Votes are held fixed.** Every 2024 Lok Sabha vote stays where it was cast. Voters, turnout, candidates and alliances do not react to new boundaries. This is arithmetic, not a forecast.
* **Alliances are as in 2024.** NDA and INDIA parties are pooled in a state only where they did not stand against each other; Kerala's UDF and LDF are kept apart. A party or independent under 3% of a state's vote that won no seat there cannot win a constituency. Vote shares (valid votes, excluding NOTA): NDA 44.2%, INDIA bloc 41.8%, BJP 36.9%.
* **Votes are spread evenly within each assembly segment**, in proportion to 2011 population, because results below the segment level are not published in usable form. When a new seat takes only part of a segment, its votes are estimated, not known. Postal votes and special polling segments (J&K migrants, Manipur displaced voters) are spread over their Lok Sabha seat. Surat, uncontested in 2024, gets imputed votes based on neighbouring Navsari. *Tested:* with votes known only per Lok Sabha seat, the best-to-worst range shrinks from about 230 to about 145 seats.
* **Population is Census 2011,** the census the bill uses. Per building block it is estimated from the WorldPop 2011 grid, rescaled to the official census total of each state.
* **Seats per state are fixed** by the bill (each state's seats × 1.5, odd counts rounded up; 824 in total) or by today's allocation (543). Boundaries are redrawn only inside each state.
* **Every map follows the same rules:** each constituency within ±10% of its state's ideal population (±15% for Lakshadweep at 824 seats, where ±10% is impossible) and in one connected piece. The gerrymanders must also be no less compact, and split no more 2011 districts, than the least compact of 1,000 neutral maps of the same state. The bill gives no numeric population tolerance; ±10% is our choice. *Tested:* a ±5% band changes the range little.
* **Seats are built from pieces of today's assembly constituencies** (13,331 pieces, about 16 per seat at 824 seats). A real commission builds Lok Sabha seats from whole assembly constituencies, which it may also redraw.
* **"Neutral" means vote-blind:** neutral maps minimise boundary length, district splits and population deviation, with weights fixed before any vote data was seen. Other weights would give other, equally neutral, maps, which is why 3,000 random neutral maps are also reported.
* **Best and worst cases are what our optimiser found** within a fixed computing budget, not proven extremes. Both directions use the same rules, optimiser, budget and starting maps.
* **Winners are decided by first past the post** on alliance totals. The BJP count credits each NDA-won seat to the NDA party with the most votes in it.
* **Not modelled:** seat reservation (SC/ST, and women under the 2023 Act), which changes who may stand rather than how votes add up; and the parts of J&K and Ladakh with no 2011 census data or electoral rolls, where no seats are simulated.

Details and further caveats: [limitations](docs/limitations.md).

---

## Results (2024 votes held fixed)

### Under the bill: 824 seats (majority = 413)

![824-seat results](results/figures/headline_s824.png)

| NDA seats (BJP seats in brackets) | Round 1 | Round 2 | Round 3 |
|---|---:|---:|---:|
| Neutral map | **460** (381) | **453** (373) | **458** (376) |
| 1,000 random neutral maps: median [min–max] | 454 [436–470] | 456 [441–468] | 456 [443–468] |
| **Best case for NDA** (gerrymander) | **561** (463) | **566** (470) | **564** (465) |
| **Worst case for NDA** (gerrymander) | **334** (269) | **333** (268) | **328** (261) |

INDIA-bloc seats in the same maps: neutral 348 / 354 / 349; best case for NDA 255 / 248 / 252; worst case for NDA 458 / 461 / 463.

### Today's allocation: 543 seats (majority = 272)

![543-seat results](results/figures/headline_s543.png)

| NDA seats (BJP seats in brackets) | Round 1 | Round 2 | Round 3 |
|---|---:|---:|---:|
| Actual 2024 map (real result) | 293 (240) | | |
| Neutral map | **302** (247) | **301** (250) | **301** (246) |
| 1,000 random neutral maps: median [min–max] | 299 [289–311] | 300 [289–309] | 298 [286–310] |
| **Best case for NDA** | **374** (317) | **375** (311) | **376** (313) |
| **Worst case for NDA** | **218** (174) | **213** (171) | **216** (173) |

Full tables: [`results/national_results.csv`](results/national_results.csv); per state: [`results/state_ranges_s824.csv`](results/state_ranges_s824.csv) and [`results/state_ranges_s543.csv`](results/state_ranges_s543.csv).

### What the numbers say

1. **Boundaries alone span a range of about 230 seats under the bill.** With identical 2024 votes, the NDA's tally runs from ~330 (short of the 413 majority) to ~565 (above the 550 needed for a two-thirds majority) out of 824. At 543 seats it runs from ~215 to ~375, also from no majority to above two-thirds (362).
2. **Neutral maps barely vary.** 3,000 neutral maps put the NDA between 436 and 470, about ±17 seats around 454. The gerrymanders move it ~105 seats up or ~125 seats down from the neutral map; the best-to-worst range is about 7 times the neutral spread (34 seats).
3. **Seats versus votes.** The NDA polled 44.2% of votes (excluding NOTA). Neutral maps give it ~55% of seats, the usual first-past-the-post bonus for the largest bloc. The best case gives ~68% and the worst case ~40%.
4. **BJP alone:** 373–381 of 824 on neutral maps (short of 413). It crosses a majority on its own only in the best-case gerrymanders (463–470). The worst case leaves it at 261–269.
5. **Where the room is:** Uttar Pradesh (gap of 48 seats between the worst-case and best-case maps), Maharashtra (36), West Bengal (22), Karnataka (17) and Rajasthan (16) account for most of the national range. Gaps are small where one side dominates every area (e.g. Tamil Nadu, Kerala, Madhya Pradesh, Gujarat).
6. **The rounds agree.** National totals from the three independent rounds are within 7 seats of each other, and state results nearly match (UP best case 78 / 79 / 79, worst case 32 / 33 / 31).
7. **Robustness checks** (824 seats, three rounds each; [`results/robustness_s824.md`](results/robustness_s824.md)). Spreading votes evenly within each *Lok Sabha seat* instead of each assembly segment gives almost the same neutral results (458 / 461 / 459), but narrows the best-to-worst range to 150 / 142 / 147 seats (best 531 / 528 / 530, worst 381 / 386 / 383). A ±5% population band instead of ±10% gives 211 / 214 / 221 seats (best 561 / 556 / 558, worst 350 / 342 / 337).
8. **These ranges are conservative.** Votes are assumed uniform inside each assembly segment, the optimiser had a limited budget, and the shape limits were binding in ~40% of state runs. A line-drawer with polling-booth data and no compactness limit could go further ([limitations](docs/limitations.md)).

### Maps (round 1, 824 seats)

| Neutral map | Best case for NDA | Worst case for NDA |
|---|---|---|
| ![](results/figures/map_neutral_s824_r1.png) | ![](results/figures/map_best_s824_r1.png) | ![](results/figures/map_worst_s824_r1.png) |
| ![](results/figures/map_UP_neutral_s824_r1.png) | ![](results/figures/map_UP_best_s824_r1.png) | ![](results/figures/map_UP_worst_s824_r1.png) |
| ![](results/figures/map_WB_neutral_s824_r1.png) | ![](results/figures/map_WB_best_s824_r1.png) | ![](results/figures/map_WB_worst_s824_r1.png) |

National maps show India's full outline, including all of Jammu & Kashmir and Ladakh (Census of India 2011 district map). The hatched areas have no 2011 census data or electoral rolls, so no seats are simulated there.

All plans are in `outputs/` as `uid → constituency` tables. `data/processed/units.gpkg` holds the building-block geometry.

---

## Experiments suggested by the video

The project was inspired by [this video](https://www.youtube.com/watch?v=XSFXrGVOaZI) with Yogendra Yadav ([notes](docs/video_notes.md)).

### Replication: West Bengal, 63 seats, 2019 votes

[PTI (29 Nov 2026)](https://theprint.in/india/delimitation-could-alter-poll-outcomes-without-vote-shift-enable-gerrymandering-yogendra-yadav/3112605/) reported a simulation presented by Yogendra Yadav, prepared with Prateik Mahajan (Yale) and a Harvard team. Their code and maps are not public, so this compares results, not methods. We ran the same design with our own blind maps, a ±10% population band and 2019 assembly-segment votes ([`results/replication_west_bengal.csv`](results/replication_west_bengal.csv)):

| BJP / TMC seats out of 63 | Reported (PTI) | This project: round 1 | round 2 | round 3 |
|---|---|---|---|---|
| Even-handed / neutral map | 28 / 33 | 24 / 37 | 26 / 35 | 25 / 35 |
| 1,000 neutral maps (BJP range) | — | 21–28 | 21–28 | 22–29 |
| Lines favouring BJP | 36 / 27 | 34 / 29 | 35 / 28 | 36 / 27 |
| Lines against BJP | 17 / 46 | 17 / 44 | 17 / 44 | 16 / 45 |

Our extremes **closely reproduce the reported 36 and 17**. Our neutral maps give the BJP slightly fewer seats than the reported even-handed 28, which sits at the top of our neutral range. With 2024 votes, West Bengal ranges from 7–8 seats (worst case) to 27–29 (best case) for the BJP, with neutral maps at 17–19.

### Case study: are real delimitations outliers?

For each state we asked where the **actual** current map falls among 3,000 neutral maps with the same seat count and the same 2024 votes ([table](results/case_studies.md)):

* **Assam** (re-delimited 2023): the actual map gives the NDA **11 of 14** seats. 84% of neutral maps give fewer and 1% give more.
* **Jammu & Kashmir** (re-delimited 2022): the actual map gives **2 of 5**. 90% of neutral maps give fewer and none give more.
* But maps drawn in **2008**, before these vote patterns existed, also sit in the tails: **West Bengal** (93% of neutral maps give the NDA fewer) and **Odisha** (87%). Others sit in the opposite tail: in **Bihar, Andhra Pradesh and Maharashtra** 95–100% of neutral maps give the NDA *more*.
* **Reading:** a tail position is consistent with deliberate design but is not proof of it. It also arises from geography and chance, and the real maps were drawn on older census data and to different rules. Nationally, the current map's 293 sits inside the neutral range (286–311), slightly below its median.
* **Assam assembly constituencies:** on our 2011-population estimates for the post-2023 ACs, the largest has about 8× the population of the smallest, and only 28% are within ±10% of the average. The video cited 1 lakh to 3 lakh. Our estimates are raster-based and approximate, and the 2023 exercise used the 2001 census.

---

## How it works (short version)

* **Building blocks:** 4,105 current assembly constituencies, each split into population-balanced pieces (13,331 in total) using the WorldPop 2011 grid rescaled to Census 2011 totals. That gives ~16 pieces per Lok Sabha seat at 824 seats.
* **Votes:** ECI Statistical Report 34 (2024 EVM votes per candidate per assembly segment) plus postal votes from Report 33. It matches Report 33 exactly for every party in every PC. Rebuilding the actual 2024 map reproduces **all 543 winners** (NDA 293, INDIA 234, others 16, BJP 240).
* **Alliances:** NDA and INDIA parties are pooled in a state only where they did not stand against each other (Kerala's UDF and LDF are kept apart). An NDA-won seat is credited to its largest NDA party, which gives the BJP count.
* **Engine:** GerryChain ReCom (recombination). Neutral maps come from short-burst optimisation of a vote-blind score (boundary length + district splits + population deviation). Ensembles are unbiased ReCom walks. Gerrymanders use short-burst optimisation of NDA seats with adaptive burst length.
* **Rules for every map:** contiguous; within ±10% of the state's ideal population (±15% only for Lakshadweep at 824 seats, where ±10% is impossible). Gerrymanders must also be no less compact, and split no more 2011 districts, than the least compact of the 1,000 neutral maps.

Details: [methodology](docs/methodology.md) · [limitations](docs/limitations.md) · [data sources and licences](docs/data_sources.md).

## Transparency

* **Blind protocol:** neutral maps were committed and pushed before any vote data was downloaded; their hashes are in [`outputs/phase1_blind/MANIFEST.sha256`](outputs/phase1_blind/MANIFEST.sha256). See [blind_protocol.md](docs/blind_protocol.md).
* **Every step, with timestamps,** including crashes, overheating, abandoned approaches and fixes: [process log](docs/process_log.md) and [timeline](docs/timeline.md). Raw run logs are in [`logs/`](logs/).
* **The prompts given to the AI assistant:** [prompts.md](docs/prompts.md).
* **Neutrality:** the same rules, optimiser and budget were applied in both directions (best and worst case for the NDA). The project takes no position on the bill.
* **AI assistance:** the analysis code and documents were produced with the AI coding assistant Claude Opus 5.5 (Anthropic), working from the prompts above.

## Reproduce

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate && uv pip install -r requirements.txt
bash scripts/00_download_data.sh            # geometry + population (verifies SHA-256)
python scripts/01_build_ac_layer.py         # current AC layer with 2011 population
python scripts/02_build_units.py            # building blocks + adjacency graphs
WORKERS=1 python scripts/03_blind_phase.py  # neutral maps + ensembles (blind)
python scripts/04_phase1_maps.py            # maps + manifest
# --- phase 2: results (download URLs and hashes in docs/data_sources.md, data/raw_manifest_phase2.sha256)
python scripts/05a_parse_ac_results.py 2024 && python scripts/05_build_votes.py ac 2024
python scripts/06_score_plans.py 2024
WORKERS=1 python scripts/07_gerrymander.py 60 2024
python scripts/08_case_studies.py && python scripts/09_report.py
python scripts/05a_parse_ac_results.py 2019 && python scripts/05_build_votes.py ac 2019
WORKERS=1 python scripts/07_gerrymander.py 60 2019 WB && python scripts/10_replication_wb.py
bash scripts/11_robustness.sh && python scripts/12_robustness_report.py   # robustness checks (824 seats)
python scripts/13_site_data.py              # data for the website (site/data/)
```

GerryChain 1.0's ReCom chains are not bit-for-bit reproducible even with fixed seeds, so a re-run gives statistically similar maps, not identical ones. The exact maps used are published.

## Repository layout

```
CONCLUSIONS.md           all conclusions in bullet points, with sources and caveats
src/delim/               engine: config, geometry, ReCom plans, votes, scoring, maps
scripts/                 numbered pipeline (00 download ... 13 website data)
data/reference/          seats per state, census totals, alliance tables
data/processed/          AC layer, building blocks, adjacency graphs, parsed segment votes
outputs/phase1_blind/    neutral maps + ensembles (committed before any vote data)
outputs/phase2_scored/   seats for neutral maps and ensembles; data checks
outputs/phase3_gerrymander*/  best/worst-case plans and diagnostics
outputs/case_studies/    outlier tests of actual maps
results/                 headline tables and figures
docs/                    bill, methodology, limitations, blind protocol, process log, timeline, prompts
site/                    the project website (static HTML/CSS/JS; data in site/data/)
video/                   source of the summary video (drawn from site/data/, rendered with headless Chrome + ffmpeg)
wrangler.jsonc           Cloudflare Pages configuration for site/ (delimitation.devvrathans.com)
tools/                   thermal guard used to keep the laptop under 95 °C during runs
logs/                    raw run logs
```

## How to cite

Devvrat Hans (2026), *Same votes, different lines: simulating India's 2026 delimitation*. https://github.com/devvrat-hans/delimitation (see [`CITATION.cff`](CITATION.cff)). Please cite the commit you used, and quote numbers with their caveats ([limitations](docs/limitations.md)).

Code: MIT. Derived data and figures: CC BY-SA 4.0 (see [data sources](docs/data_sources.md)).
