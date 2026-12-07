# Conclusions

Everything this study found, in bullet points, with the numbers behind each statement and where to check them. Numbers from the three independent rounds are written **round 1 / round 2 / round 3**. Details: [README](README.md) · [methodology](docs/methodology.md) · [limitations](docs/limitations.md).

## What every number assumes

Read these before quoting any number. More detail: [limitations](docs/limitations.md) and [methodology](docs/methodology.md).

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
* **No position is taken** on the bill, on any party, or on what the Delimitation Commission will do.

## 1. Under the bill: 824 seats (majority 413, two-thirds 550)

* **Boundaries alone can move about 230 seats.** With identical votes, the NDA gets 561 / 566 / 564 seats in the best case for it and 334 / 333 / 328 in the worst case: a gap of 227 / 233 / 236 seats.
* **That range crosses every threshold.** The worst case is short of a majority (413). The best case is above the two-thirds majority (550) needed to amend the Constitution.
* **Neutral maps give a stable answer.** The neutral map gives the NDA 460 / 453 / 458 seats. 3,000 random neutral maps give 436–470, and 90% of them give 448–463. Every neutral map gives the NDA a majority, and none gives it two-thirds.
* **Gerrymanders go far outside that neutral range.** The best case is 101 / 113 / 106 seats above the neutral map and the worst case 126 / 120 / 130 below it. The best-to-worst range is about 7 times as wide as the spread of all 3,000 neutral maps (34 seats).
* **Seats versus votes.** With 44.2% of the votes, the NDA gets 55.0–55.8% of seats on neutral maps, the usual first-past-the-post bonus for the largest bloc. The best case gives it 68.1–68.7% and the worst case 39.8–40.5%.
* **BJP on its own.** Neutral maps give the BJP 381 / 373 / 376 seats, short of a majority. Across all 3,000 neutral maps it gets 355–391, never a majority. It crosses 413 only in the best-case gerrymanders (463 / 470 / 465). The worst case gives it 269 / 268 / 261.
* **Where the room is.** Most of the national range comes from a few large, competitive states. The gap between the worst and best case for the NDA is:
  * Uttar Pradesh, 48 seats (31 to 79 of 120);
  * Maharashtra, 36 (14 to 50 of 72);
  * West Bengal, 22 (7 to 29 of 63);
  * Karnataka, 17;
  * Rajasthan, 16.
* **Where there is little room.** States where one side leads almost everywhere barely move: Tamil Nadu (NDA 0–1 of 59), Madhya Pradesh (39–44 of 44), Gujarat (33–39 of 39).

Sources: [`results/national_results.csv`](results/national_results.csv), [`results/state_ranges_s824.csv`](results/state_ranges_s824.csv).

## 2. Today's allocation: 543 seats (majority 272, two-thirds 362)

* **Same pattern at a smaller scale.** The NDA gets 374 / 375 / 376 seats in the best case (above two-thirds) and 218 / 213 / 216 in the worst case (below a majority). The neutral map gives 302 / 301 / 301, and 3,000 neutral maps give 286–311.
* **The actual 2024 map** gave the NDA 293 seats. That is inside the neutral range, but 92% of neutral maps give the NDA more (4.5% give fewer, 3% exactly 293). It is 6 seats below the neutral median of 299. The actual map was drawn in 2008 on 2001 census data and under different rules, so this is a comparison, not a verdict.
* **BJP:** 247 / 250 / 246 on the neutral map (231–261 across all neutral maps, never a majority), 317 / 311 / 313 in the best case and 174 / 171 / 173 in the worst case.

Sources: [`results/national_results.csv`](results/national_results.csv), [`results/state_ranges_s543.csv`](results/state_ranges_s543.csv).

## 3. The three independent rounds agree

* National totals differ by at most 7 seats between rounds: best case 561–566, worst case 328–334, neutral map 453–460.
* State results are nearly identical, for example Uttar Pradesh: best case 78 / 79 / 79, worst case 32 / 33 / 31.

## 4. Experiments suggested by the video

* **The West Bengal simulation reported by PTI was reproduced** (63 seats, 2019 votes). It was presented by Yogendra Yadav and prepared with Prateik Mahajan (Yale) and a Harvard team ([PTI via ThePrint, 29 Nov 2026](https://theprint.in/india/delimitation-could-alter-poll-outcomes-without-vote-shift-enable-gerrymandering-yogendra-yadav/3112605/)). We ran the same design (63 seats, ±10% population band, 2019 assembly-segment votes) with our own blind maps and optimiser; their code and maps are not public, so this compares results, not methods.
  * Our best case for the BJP gives 34 / 35 / 36 seats and our worst case 17 / 17 / 16. The reported figures were 36 and 17.
  * Our neutral maps give 24 / 26 / 25 (1,000-map ranges 21–28, 21–28 and 22–29), against a reported 28 for the even-handed map: the reported figure is at the top of our neutral range.
* **West Bengal with 2024 votes:** the BJP gets 27–29 seats in the best case, 7–8 in the worst case and 17–19 on neutral maps.
* **Are real delimitations outliers?** Each actual map was compared with 3,000 neutral maps, using 2024 votes.
  * **Assam** (redrawn in 2023): the actual map gives the NDA 11 of 14 seats. 84% of neutral maps give fewer and 1% give more.
  * **Jammu & Kashmir** (redrawn in 2022): the actual map gives 2 of 5. 90% of neutral maps give fewer and none give more.
  * **Maps drawn in 2008** also sit at the edges of the neutral range, before the 2024 vote pattern existed and in both directions. West Bengal (93% of neutral maps give fewer) and Odisha (87%) favour the NDA. In Bihar, Andhra Pradesh and Maharashtra, 95–100% of neutral maps give the NDA more.
  * **Conclusion:** an unusual map is consistent with deliberate design but does not prove it. Unusual maps also arise from geography and chance.
* **Assam assembly constituencies** (after 2023, on 2011 population estimates): the largest has about 8.1 times the population of the smallest, and only 28% are within ±10% of the average. These are raster-based estimates, and the 2023 exercise used the 2001 census.

Sources: [`results/replication_west_bengal.csv`](results/replication_west_bengal.csv), [`results/case_studies.md`](results/case_studies.md).

## 5. Robustness checks

All at 824 seats, three rounds each. Full table: [`results/robustness_s824.md`](results/robustness_s824.md).

* **The range shrinks with coarser vote data but stays wide.** With votes known only per Lok Sabha seat (spread by population), the neutral maps barely change: 458 / 461 / 459, against 460 / 453 / 458. But the best case falls to 531 / 528 / 530 and the worst case rises to 381 / 386 / 383. The range shrinks from about 230 to 150 / 142 / 147 seats. It still runs from short of a majority (413) to well above it, but no longer reaches two-thirds (550). Finer vote data gives a line-drawer more room, so polling-booth data would likely widen the range beyond the main run.
* **A tighter population band changes little.** With every constituency within ±5% instead of ±10%, the range is 211 / 214 / 221 seats (best 561 / 556 / 558, worst 350 / 342 / 337). That is close to the main run's 227–236.
* **One start map had to be redrawn.** In round 3, Maharashtra's neutral map could not be brought inside ±5%. Its ±5% start is instead a fresh random ±5% map improved by the same vote-blind neutral optimiser used for every phase-1 map, shared by both directions and within all shape limits ([methodology](docs/methodology.md) §5b). An earlier version that skipped the neutral optimiser could not be optimised at all (range 191, understated); it is kept for the record in `outputs/phase3_gerrymander_tol05/_superseded/`.

## 6. What this study does not show

* **It is not a forecast.** Real voters, candidates and alliances react to new boundaries, so fixed votes are a simplification by design.
* **The best and worst cases are not the true limits.** They are what our optimiser found within its budget, with votes assumed even within each assembly segment and with compactness limits that were binding in about 40% of state runs. A line-drawer with polling-booth data, more computing time or looser shape limits could likely go further. The real range is therefore probably **at least** as wide as reported.
* **It says nothing about intent,** neither of any past Delimitation Commission nor of the next one.
* **Some features of real delimitation are not modelled.**
  * Seat reservation (SC/ST, and women under the 2023 Act) changes who may stand, not how party votes add up, so it does not enter this fixed-vote model.
  * A real commission builds Lok Sabha seats from whole assembly constituencies, which may themselves be redrawn. Here the current assembly constituencies are split into smaller population-balanced pieces (about 16 per seat at 824 seats).
* **Other modelling choices matter,** all documented in [limitations](docs/limitations.md): alliances fixed as in 2024, the ±10% band, building-block size, shape limits, and a reduced optimiser budget (to keep the laptop cool).
* **Runs are not bit-for-bit reproducible.** The redistricting library (GerryChain 1.0) gives statistically similar but not identical maps on re-runs, even with fixed seeds. The exact maps used are published.

## 7. Why the numbers can be checked

* **The neutral maps were drawn blind.** They were committed and pushed ([`cc050f5`](https://github.com/devvrat-hans/delimitation/commit/cc050f5), 03:54:46 IST, 7 Dec 2026) before any election result was downloaded. Their data files are hash-locked ([blind protocol](docs/blind_protocol.md)).
* **The vote data was validated.** It matches the Election Commission's official totals for every party in every Lok Sabha seat. Rebuilding the actual 2024 map reproduces all 543 winners (NDA 293, INDIA 234, others 16, BJP 240).
* **Both directions were treated the same.** The best and worst cases used the same rules, optimiser, budget and starting maps.
* **Everything is public:** code, data, every map (as tables), run logs, the step-by-step [process log](docs/process_log.md) with [timestamps](docs/timeline.md), and the [prompts](docs/prompts.md) given to the AI assistant (Claude Opus 5.5) that wrote the code.
