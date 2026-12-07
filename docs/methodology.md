# Methodology

## 1. Question

Hold every vote of the 2024 Lok Sabha election fixed. How many seats would each alliance win if constituency boundaries were redrawn under the 2026 delimitation bill:

* by a **neutral** process (population and geography only)?
* by a process trying to **maximise** NDA seats?
* by a process trying to **minimise** NDA seats?

The gap between the last two is the **range that boundary-drawing alone controls** for these votes and these rules.

## 2. Seats per state

* **s824**: the 132nd Amendment allocation, each state's 2024 seats × 1.5 with odd counts rounded up (824 total).
* **s543**: today's allocation (543). This isolates the boundary effect and makes the actual 2024 map a valid comparison point.

Seats are never moved between states. Every experiment is done state by state and summed.

## 3. Building blocks

* **Population:** WorldPop 2011 1 km grid, rescaled so each state's total equals Census 2011, the census the bill uses.
* **Assembly constituencies (ACs):** the current ACs used to report 2024 results (post-2023 Assam, post-2022 J&K; UTs without assemblies use their seat polygon).
* **Pieces:** each AC is split by recursive population bisection into k roughly equal-population pieces, with k chosen so a constituency in the 824-seat scenario contains about 16 pieces. This gives 13,331 pieces nationally.
* **Votes per piece** (phase 2): each AC's votes are spread over its pieces in proportion to 2011 population. This assumes votes are **uniform within an AC**, because finer results (polling-booth level) are not published in usable form. The consequence is that our gerrymanders can only exploit differences **between** ACs, not within them. A line-drawer with booth-level data could do more, so our ranges are likely **conservative** (an underestimate of what is possible).

## 3b. Votes and competitors

* **Results:** 2024 Lok Sabha, official ECI figures (EVM + postal votes per candidate).
* **Competitors:** parties of one alliance (NDA / INDIA / AIADMK front) are pooled in a state only where they did not stand against each other. Kerala's UDF and LDF are kept separate. The tables are `data/reference/alliances_2024.csv` and `alliance_state_overrides_2024.csv`.
* **Minor parties:** a party or independent with under 3% of the statewide vote that won no 2024 seat in the state cannot win a constituency. Its votes are kept out of the seat contest, which keeps the optimiser fast.
* **BJP seats:** a seat won by the NDA is credited to the NDA party with the most votes inside it.
* **Surat** (BJP elected unopposed, so no votes were cast): we impute votes at Gujarat's average votes per person, using the shares of neighbouring Navsari.
* **Validation:** scoring the actual 2024 map with this machinery reproduces all 543 winners (NDA 293, INDIA 234, others 16, BJP 240).

## 4. Rules every plan must obey

1. **Contiguity:** every constituency is one connected piece. Islands and enclaves are linked to the nearest piece of their state.
2. **Population equality:** every constituency within **±10%** of its state's ideal (state population ÷ seats). ±10% is the band commonly cited for the 2002–08 Delimitation Commission. The PTI-reported West Bengal simulation by Yogendra Yadav and collaborators used the same band.
3. **Shape plausibility** (gerrymanders only): no worse than the **least compact** of the 1,000 neutral-ensemble maps of that state, round and scenario on two measures, total internal boundary length and number of 2011 census districts split. So no gerrymandered map could be flagged as unusual by shape alone.

## 5. The redistricting engine

* **ReCom** (recombination; DeFord, Duchin & Solomon 2021) via GerryChain 1.0. At each step, two adjacent constituencies are merged and a random spanning tree is drawn on their pieces. The tree is cut at an edge that leaves two population-balanced halves. Spanning trees get a small surcharge for crossing 2011 district lines (`region_surcharge = 0.5`), a standard way to favour keeping administrative units whole.
* **Neutral ensemble:** an unbiased ReCom random walk. After a burn-in of max(2,000, 30k) steps, 1,000 plans are kept at even spacing. These are the maps a neutral, rules-following process could plausibly produce.
* **Neutral map ("best possible delimitation"):** short-burst optimisation (Cannon et al. 2022) that **minimises** a vote-blind score:

  `score = boundary_km / L0 + 1 × district_splits + 100 × mean |population deviation|`

  Here L0 is the typical width of one constituency, √(state area / seats). In words: one unnecessary district split costs as much as one constituency-width of extra boundary, and every 1% of average population deviation costs as much as one split. Budget: 150k + 500 bursts of 10 ReCom steps per state (reduced from 400k + 1,000 to limit heat; see process log 7d).
* **Gerrymanders** (phase 3): short-burst ReCom optimisation, starting from that round's neutral map. It maximises (or minimises) the number of seats the NDA wins.
  * **Objective:** NDA seats first. A smooth tie-breaker, Σ sigmoid(margin / 2%) / (k+1), rewards pushing close races towards the desired side without ever trading away a seat.
  * **Adaptive bursts:** bursts start at 10 steps and grow by 10 for every k bursts without improvement (max 100). This escapes local optima; on UP the plain version plateaued at 74 NDA seats and the adaptive one reached 77.
  * **Budget:** 60 × k bursts' worth of steps per state and direction (k = seats).
  * **Constraints:** the same ±10% and contiguity rules, plus the shape-plausibility bounds (§4). A candidate plan that would break a bound is simply not accepted.
  * **Robustness:** if GerryChain fails to split a district pair (rare), that burst ends and the next one restarts from the best plan so far.

## 5b. Robustness checks (824 seats)

The 824-seat gerrymanders were repeated for all three rounds with one change at a time (`scripts/11_robustness.sh`, summarised by `scripts/12_robustness_report.py`):

1. **PC-level votes.** Each building block gets its Lok Sabha constituency's votes in proportion to its population, instead of its assembly segment's votes. This is coarser information (a median of seven segments per PC): the optimiser cannot see vote differences inside a PC.
2. **±5% population band** instead of ±10%, with AC-segment votes.
   * Each round's neutral map is first brought inside ±5% by a vote-blind procedure (`StateContext.rebalance` in `src/delim/plans.py`). A constituency outside ±5% is redrawn together with one neighbour by a ReCom tree split within ±4.75%, so both come out in band. If no neighbour pair can be split, a neighbour is first redrawn with one of its own neighbours. Constituencies already in band and away from the problem are kept.
   * The optimiser then runs exactly as in the main run, but under ±5%. When GerryChain cannot split a district pair at ±5%, it tries another pair (GerryChain's `allow_pair_reselection`) instead of failing.
   * The shape bounds are the same as in the main run (from the ±10% ensembles). Lakshadweep keeps its ±15% band.
   * If a neutral map cannot be brought inside ±5% (this happened once: Maharashtra, round 3), the run starts from a fresh random ±5% map that is then improved by the phase-1 neutral optimiser (same vote-blind score, same budget of 150k + 500 bursts) under ±5%. The result is a neutral map in the same sense as the phase-1 maps, and it is within the shape bounds. This is recorded in the task file. The start is computed once and shared by both directions, as everywhere else. (Two earlier versions are kept in `outputs/phase3_gerrymander_tol05/_superseded/`: one started from the fresh random map alone, which broke the shape bounds so the optimiser could not move it; the other ran the neutral optimiser separately in each direction, which gave the two directions different starts.)
   * No ±5% neutral ensemble was drawn. The neutral reference for this version is the rebalanced neutral map.

Everything else is unchanged: the same 60 bursts per seat, adaptive burst length, starting maps and shape bounds. Seeds follow the same scheme, with the variant name added.

## 6. Independence: three rounds

Each round uses a different master seed (`ROUND_SEEDS` in `src/delim/config.py`). Each (scenario, state, purpose) gets its own seed derived from it. Round results are reported **separately**, as requested, so their agreement or disagreement is visible.

## 7. AI assistance

This analysis was designed and coded with the AI assistant Claude Opus 5.5 (Anthropic). The prompts are in [prompts.md](prompts.md), and the full chronology is in [process_log.md](process_log.md).

## References

* DeFord, Duchin & Solomon (2021), *Recombination: A Family of Markov Chains for Redistricting*, Harvard Data Science Review.
* Cannon, Goldbloom-Helzner, Gupta, Matthews & Suwal (2022), *Voting Rights, Markov Chains, and Optimization by Short Bursts*, Methodology and Computing in Applied Probability.
* MGGG Redistricting Lab, GerryChain: <https://github.com/mggg/gerrychain>
