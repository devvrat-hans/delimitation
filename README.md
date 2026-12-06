# Same votes, different lines: simulating India's 2026 delimitation

**How many Lok Sabha seats can boundary-drawing alone move, if every vote stays exactly where it was cast?**

The Constitution (132nd Amendment) Bill, 2026 raises the Lok Sabha from 543 to 824 seats. Every state gets 50% more seats, and a Delimitation Commission will redraw all constituency boundaries on Census 2011 data. This repository simulates that redrawing:

1. **Neutral maps, drawn blind.** Constituencies are drawn from population and geography only. No election data existed anywhere in this repository or the analysis environment until these maps were committed and pushed.
2. **The same 2024 votes on the neutral maps.** How many seats would each alliance win?
3. **Best-case gerrymander for the NDA.** Every map obeys the same rules: contiguous constituencies within ±10% of equal population, and shapes no less compact than ordinary neutral maps.
4. **Worst-case gerrymander for the NDA**, under the same rules.

Each experiment is run in **three independent rounds**, for both **824 seats** (the bill) and **543 seats** (today's allocation).

> 🚧 Work in progress: results are being added phase by phase. See the [process log](docs/process_log.md).

## Repository layout

```
config / src/delim/       shared parameters and the redistricting engine (GerryChain ReCom)
scripts/                  numbered pipeline steps (00 download → 01 AC layer → 02 building blocks → 03 blind phase → ...)
data/reference/           small hand-checked tables (census totals, seats per state)
data/processed/           derived layers: AC polygons, building blocks, adjacency graphs
outputs/phase1_blind/     neutral maps + neutral ensembles (committed before any vote data)
docs/                     bill summary, methodology, blind protocol, process log, prompts, data sources
```

## Documentation

* [What the bill says](docs/bill.md)
* [The video that inspired this, and which of its claims we test](docs/video_notes.md)
* [Process log: every step, in order](docs/process_log.md)
* [Data sources and licences](docs/data_sources.md)
* [The prompts given to the AI assistant](docs/prompts.md)

## Transparency note

The analysis code and documents were produced with the AI coding assistant Claude Opus 5.5 (Anthropic), working from the prompts in [docs/prompts.md](docs/prompts.md) and reviewed by the repository owner. The project takes no political position. The same rules and the same optimiser are applied in both directions (best and worst case for the NDA), and all code, parameters, random seeds and intermediate outputs are published so anyone can re-run or challenge them.
