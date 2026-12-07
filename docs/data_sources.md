# Data sources

SHA-256 hashes of every raw input, as downloaded, are in [`data/raw_manifest.sha256`](../data/raw_manifest.sha256). `scripts/00_download_data.sh` re-fetches and verifies them.

## Phase 1 (blind): geometry and population only

| Dataset | Used for | Publisher / licence |
|---|---|---|
| Assembly constituencies, national (`india_asm.geojson`) | Base AC polygons, including J&K's post-2022 ACs | [garudadevdataservices/indian_mlas](https://github.com/garudadevdataservices/indian_mlas) (derived from DataMeet/ECI). No licence declared; DataMeet lineage is CC BY 2.5 India. |
| Assembly constituencies, DataMeet (`India_AC.shp`) | Cross-checks | [DataMeet maps](https://github.com/datameet/maps), CC BY 2.5 India |
| Assam ACs, post-2023 delimitation | Assam AC polygons | Extracted from the ECI 2026 results portal by [saisantoshv3/assemnbly_gis_files](https://github.com/saisantoshv3/assemnbly_gis_files). Government source, no licence declared. |
| 2024-reference Lok Sabha PCs; Assam 2023 PCs; Sikkim 2024 ACs; Ladakh PC | Gap filling, AC→PC lookup for Assam, UT pseudo-ACs, Sikkim ACs | [yashveeeeeeer/india-geodata](https://github.com/yashveeeeeeer/india-geodata) release `electoral-boundaries-2026-11`. DataMeet PC base is CC BY-SA 2.5 India; supplements are Unlicense. |
| Census 2011 district boundaries (`2011_Dist.shp`) | "Respect administrative units" criterion; outer boundary of India on national maps (it shows all of J&K and Ladakh) | [DataMeet maps](https://github.com/datameet/maps), CC BY 2.5 India |
| WorldPop 2011 population, 1 km (`ind_ppp_2011_1km_Aggregated.tif`) | Population of every polygon and building block | [WorldPop](https://www.worldpop.org/) (Univ. of Southampton), CC BY 4.0 |
| Census of India 2011 state/UT totals | Rescaling the grid to official totals | Census of India 2011 (via the Wikipedia table "List of states and union territories of India by population") |
| Seats per state, 2024 and under the 132nd Amendment Bill | Scenario definitions | PRS Legislative Research, Table 1 (see [bill.md](bill.md)) |

## Phase 2+ (after the blind maps were committed): election results

Downloaded only **after** the phase-1 commit `cc050f5` (03:54:46 IST). See [blind_protocol.md](blind_protocol.md). Hashes: [`data/raw_manifest_phase2.sha256`](../data/raw_manifest_phase2.sha256).

| Dataset | Used for | Publisher / licence |
|---|---|---|
| 2024 Lok Sabha, constituency-wise detailed result (ECI Statistical Report 33): EVM + postal votes per candidate, 542 PCs | Postal votes, validation, alliance grouping, PC-level robustness variant | Election Commission of India, via data.gov.in (GODL-India); CSV snapshot from the india-geodata release `electoral-results-eci-2026-11-28` |
| 2024 Lok Sabha, details of assembly segment of PC (ECI Statistical Report 34): EVM votes per candidate per assembly segment | **Main vote data** | Election Commission of India (also republished on data.gov.in, GODL-India). Tidy CSV copy from GitHub `Axelpuff/cs2380-final-project` (`data/lok-sabha-2024/assembly-segment-candidate-results.csv`) |
| 2019 Lok Sabha, Report 34 (West Bengal rows only) | West Bengal replication | Election Commission of India; CSV copy from the same GitHub repository (`data/lok-sabha-2019/...`) |

ECI describes its statistical reports as being for academic and research purposes, with the statutory forms remaining final. We checked the 2024 segment data against Report 33 (exact match for every party in every PC).

## Licensing of this repository's outputs

* **Code:** MIT ([LICENSE](../LICENSE)).
* **Derived data, maps and plans:** CC BY-SA 4.0, as required by the share-alike terms of the DataMeet PC base layer. Please also credit the upstream sources above.
