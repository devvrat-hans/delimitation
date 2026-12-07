# Blind protocol: how we kept vote data away from the neutral maps

The project owner required that the first (neutral) maps be drawn with **no access to election results**, not in the files and not in the AI assistant's working context, so they could not be gerrymandered even by accident.

## Rules followed

1. **Phase 1 inputs are geometry and population only.** These are listed in [data_sources.md](data_sources.md). Every downloaded file was checked by printing only its **column names** before use. Files known to contain results (e.g. `india_asm.xlsx` in one boundary repository) were not downloaded.
2. **Every parameter is fixed in code before phase 2.** This covers the population tolerance, building-block size, neutral-score weights, ensemble length and random seeds (`src/delim/config.py`, `src/delim/plans.py`, `scripts/03_blind_phase.py`).
3. **The neutral maps and neutral ensembles are generated, committed and pushed to GitHub before any results file is downloaded.** GitHub's push timestamps and the commit order are public evidence.
4. **SHA-256 hashes of the phase-1 outputs** (neutral plans and ensembles) are recorded in `outputs/phase1_blind/MANIFEST.sha256` in the same commit. Phase 2 code reads these files without modifying them.

## What this protocol can and cannot guarantee

* **Can:** the neutral maps are outputs of published code, parameters and seeds that take no vote input, and the git history shows they existed before any results were added. Note that GerryChain 1.0's ReCom chains turned out **not** to be bit-for-bit reproducible even with fixed seeds (see [process_log.md](process_log.md), step 7c). Re-running `scripts/03_blind_phase.py` gives statistically equivalent maps, not identical ones. The exact maps used are therefore published and hash-locked in `MANIFEST.sha256`.
* **Cannot:** erase background knowledge. Like any analyst, the AI model that wrote the code has general knowledge of Indian election outcomes from its training. This is why the neutral procedure is a fixed algorithm with no hand-tuning and no case-by-case choices. The only judgment calls (score weights, ±10% tolerance, block size) are documented with their reasons and apply identically to every state.

## Timeline (filled in as commits are pushed)

| Phase | Commit | Contents |
|---|---|---|
| 0 | `6cde88d` (01:31:04 IST) | Data pipeline, building blocks, vote-blind algorithms, docs |
| 0 | `17b668c` (02:10:57), `9721203` (02:43:45) | Runner fixes, logs, cooler configuration (still no votes) |
| 1 | **`cc050f5` (03:54:46)** | Neutral maps (3 rounds × 2 scenarios) + neutral ensembles + `MANIFEST.sha256` |
| 2 | `abbb668` (04:10:09), `e464819` (04:22:34) | First election-results downloads (from 03:57:15 onward), checks, scoring |
| 3 | `7d22191` (06:23:55) | Gerrymanders, case studies, replication, report |
| Later | `29d8e26` (12:06:07) to `97eab72` (15:10:19), and after | Robustness checks (PC-level votes, ±5% band), website. These use only already-published phase-1 maps; the ±5% starting maps are derived from them without vote data |

All phase-1 hashes were re-verified after scoring (04:22, all 25 files OK).

**Map images redrawn later (7 Dec 2026, 12:02–12:05 IST).** At the owner's request, the seven national map images in `outputs/phase1_blind/maps/` were redrawn on India's full official outline, including all of Jammu & Kashmir and Ladakh (`python scripts/04_phase1_maps.py --maps-only`). Only the pictures changed. The neutral plans, ensembles and metrics they show are untouched. So `shasum -a 256 -c outputs/phase1_blind/MANIFEST.sha256` now reports those 7 PNG files as changed and the other 18 files as OK. The original images are in commit `cc050f5` (`git show cc050f5:outputs/phase1_blind/maps/neutral_s824_r1.png > original.png`).
