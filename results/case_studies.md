# Case studies: are the actual maps outliers?

For each state, the **actual** current Lok Sabha map is scored with 2024 votes and compared with **3,000 neutral maps** (3 rounds × 1,000) for the same state, with the same number of seats (543 scenario) and the same votes. The neutral maps are contiguous, within ±10% of equal 2011 population, and drawn without vote data.

How to read it: "% neutral maps with fewer NDA seats" near 100% means the actual map is unusually favourable to the NDA compared with neutral maps; near 0% (with "% more" high) means unusually unfavourable. **A tail position is not proof of intent.** The actual maps were drawn on older census data (2001) under different rules, and maps drawn in 2008 also sit in tails in both directions.

| State   |   Seats |   NDA seats, actual map |   Neutral median | Neutral range   |   % neutral maps: fewer NDA |   % equal |   % more |   Actual map: worst seat pop. deviation, 2011 (%) |
|:--------|--------:|------------------------:|-----------------:|:----------------|----------------------------:|----------:|---------:|--------------------------------------------------:|
| UP      |      80 |                      36 |               37 | 31–44           |                        24.3 |      14.7 |     61   |                                                34 |
| MH      |      48 |                      17 |               20 | 15–25           |                         1   |       4.4 |     94.6 |                                                46 |
| WB      |      42 |                      12 |               10 | 7–14            |                        93.3 |       5.8 |      0.9 |                                                92 |
| BR      |      40 |                      30 |               32 | 29–34           |                         0.2 |       0.7 |     99.1 |                                                20 |
| TN      |      39 |                       0 |                0 | 0–0             |                         0   |     100   |      0   |                                                40 |
| MP      |      29 |                      29 |               29 | 28–29           |                         1.3 |      98.7 |      0   |                                                19 |
| KA      |      28 |                      19 |               20 | 17–23           |                         7.5 |      20.3 |     72.2 |                                                62 |
| GJ      |      26 |                      25 |               25 | 23–26           |                        39.9 |      54.6 |      5.5 |                                               107 |
| AP      |      25 |                      21 |               23 | 22–25           |                         0   |       0   |    100   |                                                16 |
| RJ      |      25 |                      14 |               14 | 12–17           |                        20.1 |      44.6 |     35.3 |                                                19 |
| OD      |      21 |                      20 |               19 | 17–20           |                        87.5 |      12.5 |      0   |                                                17 |
| KL      |      20 |                       1 |                0 | 0–2             |                        51   |      42.6 |      6.3 |                                                14 |
| TG      |      17 |                       8 |                8 | 5–11            |                        14.7 |      38.8 |     46.5 |                                                86 |
| AS      |      14 |                      11 |               10 | 8–12            |                        84.5 |      14.6 |      1   |                                                47 |
| JH      |      14 |                       9 |               10 | 8–12            |                         0.9 |      38   |     61.1 |                                                36 |
| PB      |      13 |                       0 |                0 | 0–2             |                         0   |      73.9 |     26.1 |                                                16 |
| CT      |      11 |                      10 |               11 | 9–11            |                         2.7 |      43.4 |     53.9 |                                                18 |
| HR      |      10 |                       5 |                4 | 2–7             |                        72.7 |      24.3 |      3   |                                                21 |
| DL      |       7 |                       7 |                7 | 5–7             |                        17.5 |      82.5 |      0   |                                                21 |
| UK      |       5 |                       5 |                4 | 4–5             |                        52.8 |      47.2 |      0   |                                                32 |
| JK      |       5 |                       2 |                1 | 0–2             |                        89.8 |      10.2 |      0   |                                                12 |
| HP      |       4 |                       4 |                4 | 3–4             |                         3.6 |      96.4 |      0   |                                                 5 |
| MN      |       2 |                       0 |                0 | 0–1             |                         0   |      75.1 |     24.9 |                                                14 |
| TR      |       2 |                       2 |                2 | 2–2             |                         0   |     100   |      0   |                                                 4 |
| AR      |       2 |                       2 |                2 | 2–2             |                         0   |     100   |      0   |                                                11 |
| DH      |       2 |                       1 |                2 | 2–2             |                         0   |       0   |    100   |                                                45 |
| ML      |       2 |                       0 |                0 | 0–0             |                         0   |     100   |      0   |                                                22 |
| GA      |       2 |                       1 |                1 | 1–2             |                         0   |      99.2 |      0.8 |                                                 4 |

1-seat states/UTs are omitted. Source: `outputs/case_studies/outlier_test_actual_maps_2024.csv`.

## Assam: population of post-2023 assembly constituencies (2011 estimates)

| | |
|---|---|
| ACs | 126 |
| Smallest | 60,974 (HAJO-SUALKUCHI (SC)) |
| Largest | 494,924 (DALGAON) |
| Median | 243,535 |
| Largest ÷ smallest | 8.1 |
| Share within ±10% of the average | 28% |

These are estimates: WorldPop 2011 grid summed over the ECI-portal AC polygons and rescaled to the Census 2011 state total. The 2023 delimitation itself used Census 2001 figures and other statutory criteria. Detail: `outputs/case_studies/assam_ac_population_2011_detail.csv`.
