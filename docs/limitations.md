# Limitations and caveats

Read these before quoting any number from this project.

## What the numbers are and are not

* **They are counterfactuals with fixed votes.** Every number assumes each building block's 2024 votes would be cast exactly the same way under different boundaries. Real voters, candidates and alliances respond to new boundaries. Nobody's vote is "predicted" here.
* **They are not forecasts** of the next election, which will have different candidates, alliances and voters.
* **The "best" and "worst" cases are what our optimiser found, not proven extremes.** A stronger optimiser, more compute or finer data could find more extreme maps. The true range of what boundary-drawing can do is therefore **at least** as wide as reported. The three independent rounds show how much the found extremes vary from run to run.

## Data limitations

* **Votes are uniform within each assembly segment.** Results are not public below the AC level in usable form. A real line-drawer with polling-booth data could split ACs along partisan lines, which our optimiser cannot exploit. This pushes our ranges towards **underestimating** what is possible.
* **Population is a 2011 estimate per building block.** It comes from the WorldPop 2011 1 km grid, rescaled to official Census 2011 state totals, because census figures are not published for AC fragments. Small or island UTs needed large rescaling factors (Lakshadweep ×1.69, Chandigarh ×1.36, A&N ×1.22).
* **Boundary files are community-maintained.** They come from DataMeet lineage, ECI results-portal extracts and india-geodata, and contain small misalignments (handled by gap filling and tolerant adjacency). 20 Gujarat and 4 MP city ACs have no separate polygon in the boundary file; their votes go to the covering polygon in the same Lok Sabha seat (see [process_log.md](process_log.md), step 10).
* **Surat 2024** was uncontested, so its votes are imputed from neighbouring Navsari's vote shares.
* **Special polling segments** (J&K migrants, Manipur displaced voters) and postal ballots are spread over their PC rather than placed exactly.

* **Map outline.** National maps show India's outer boundary as drawn in the Census of India 2011 district map, digitised by DataMeet. This is a community digitisation of the official census maps, not a file downloaded from a government website. Its extreme points agree with the official figures within a few km (37°04.7′ N vs 37°6′ N; 97°24.9′ E vs 97°25′ E; 8°04.7′ N vs 8°4′ N; 68°11.2′ E vs 68°7′ E). Inside the hatched areas of J&K and Ladakh, which have no census data, the boundary between the two union territories is not drawn, because the source has no such line.

## Modelling choices that affect results

* **Alliances are fixed at 2024.** Parties are pooled within a state only where they did not stand against each other. A different pooling rule (for example, treating every INDIA party as one bloc everywhere) would change some seat counts.
* **Seat reservation is not modelled.** SC/ST reservation and the women's reservation (2023 Act) change who may stand in a seat, not how party votes add up, so they do not enter a fixed-vote model.
* **Lok Sabha seats are not built from whole assembly constituencies.** A real commission does this, and may redraw the assembly constituencies too. Here current assembly constituencies are split into population-balanced building blocks, which gives finer control than whole ACs would.
* **±10% population band.** A tighter band (e.g. ±5%) gives the optimiser less room. Lakshadweep at 824 seats needed ±15%, because ±10% is impossible with its island populations.
* **Shape plausibility bounds.** Gerrymanders may not be less compact, or split more 2011 districts, than the least compact of 1,000 neutral maps. Without this rule the optimiser could go further, at the cost of visibly odd shapes.
* **Building-block size.** About 16 blocks per constituency in the 824-seat scenario and about 24 at 543. Finer blocks would give the optimiser more freedom.
* **Neutral score weights** (boundary length, district splits, population deviation) are a judgment call, fixed before any vote data was seen and applied identically everywhere. Different weights give different, equally neutral, maps. This is why we also report the 1,000-map neutral ensembles rather than relying on a single neutral map.
* **Optimiser budget** was reduced to limit heat on the laptop used (60 bursts per seat, adaptive length), and the neutral-map budget to 150·k + 500 bursts. See [process_log.md](process_log.md), steps 7d–7f and 12a.

## Not done

* **Whole assembly constituencies as building blocks** were not tested. A real commission builds Lok Sabha seats from whole assembly constituencies, so our smaller pieces give the line-drawer more freedom than a commission has, and the range may be **overstated** for that reason (while uniform votes within segments push the other way). This is the most important open check.
* **Other building-block sizes** were not tested.
* **Other alliance-pooling rules** (for example, every INDIA party as one bloc everywhere) were not tested.
* **No independent recount script** exists yet: the published plans can be rescored with the project's own code (`scripts/06_score_plans.py`), but not with separate, minimal code.
* Coarser votes and a ±5% band **were** tested, at 824 seats only (see the [README](../README.md) and [`results/robustness_s824.md`](../results/robustness_s824.md)).

## Reproducibility

* **GerryChain 1.0's ReCom chains are not bit-for-bit reproducible** even with fixed seeds (step 7c). Re-running the scripts gives statistically similar but not identical maps. The exact maps used are published under `outputs/`, and the blind ones are hash-locked in `outputs/phase1_blind/MANIFEST.sha256`.

## Interpreting the case studies

* An actual map sitting in the tail of the neutral distribution is **consistent with**, but not **proof of**, deliberate design. Tail positions also happen by chance and through geography. In our data, maps drawn in 2008, long before the 2024 vote pattern existed, sit in tails too, in both directions.
* The actual maps were drawn on older census data (2001 for most states and for Assam's 2023 delimitation) and to different rules. Our neutral ensembles use 2011 population and ±10%. Part of any difference reflects this, not intent.
