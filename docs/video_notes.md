# The video that inspired this project, and which of its claims we test

**Video:** "The dark reality of Delimitation Bill ft. Yogendra Yadav", *KK Create* (host Kavya Karnatac), uploaded 6 Dec 2026, ~56 minutes. <https://www.youtube.com/watch?v=XSFXrGVOaZI>

We could not retrieve a transcript (YouTube rate-limited automated caption downloads). This page is built from the video's public description and its linked fact-check/sources sheet, plus contemporaneous news reports of the same arguments. We summarise the claims; we do not endorse or reject them.

## Claims relevant to this project

| Claim (as presented in or alongside the video) | Testable here? | Where we test it |
|---|---|---|
| Redrawing map lines can flip 100+ seats "without a vote changing" (video description). | **Yes.** This is the core experiment: the gap between the best-case and worst-case gerrymander for the same votes. | `results/` → "range of outcomes" |
| A West Bengal simulation on 2019 Lok Sabha votes, prepared with Prateik Mahajan (Yale) and a Harvard team. With ~50% more seats (63): even-handed lines give BJP 28 / TMC 33; BJP-favouring lines (≤10% population difference) give BJP 36 / TMC 27; TMC-favouring lines give BJP 17 / TMC 46 (PTI, 29 Nov 2026). | **Partly.** We run the same design (63 seats, ±10%) on West Bengal. If 2019 segment-level votes are obtainable we use them as a replication; otherwise we use 2024 votes. | `results/replication_west_bengal.md` |
| Assam 2023 delimitation: Muslim-concentrated areas were "packed" into some constituencies and "cracked" elsewhere; assembly constituency sizes range from ~1 lakh to ~3 lakh people. | **Partly.** We cannot test intent, and we use no religion data. We can (a) measure 2011-population inequality of the post-2023 Assam ACs, and (b) check where the actual 2023 Assam Lok Sabha map falls within our neutral ensemble for the same votes (an "outlier test"). | `results/case_studies.md` |
| J&K 2022: a Lok Sabha seat (Anantnag–Rajouri) was drawn across the Pir Panjal range. | **Partly.** Outlier test of the actual J&K map against the neutral ensemble (5 seats). | `results/case_studies.md` |
| Delimitation orders cannot be challenged in court. | Legal; not testable here. See [bill.md](bill.md) for the 2024 Supreme Court qualification noted in the video's own fact-check sheet. | — |
| States where the BJP is strong grew faster in population. | Not relevant to the 132nd Amendment, which freezes state shares. Noted only. | — |

## Design ideas we adopted from the video's argument

1. **Same votes, different lines.** Every comparison holds each building block's votes fixed and changes only the boundaries.
2. **A population-equality rule a real commission could defend.** The PTI report's BJP-favouring West Bengal scenario used a ≤10% population difference. We use ±10% from the state's ideal for **every** plan, neutral or gerrymandered.
3. **Compare against neutral maps, not one map.** Instead of one "fair" map we also generate thousands of random, valid, vote-blind maps. A gerrymander's effect is then measured against what neutral line-drawing normally produces.

## Sources

* Video description and sources sheet (linked from the description): <https://docs.google.com/document/d/1Oz4w_cOG47abM53wiB3FEEUSxEz-Vd9zGpolI5riuDY>
* PTI via ThePrint (29 Nov 2026): <https://theprint.in/india/delimitation-could-alter-poll-outcomes-without-vote-shift-enable-gerrymandering-yogendra-yadav/3112605/>
* Onmanorama explainer (1 Dec 2026): <https://www.onmanorama.com/news/india/2026/12/01/delimitation-and-gerrymandering-how-redrawing-constituency-boundaries-can-influence-elections.amp.html>
