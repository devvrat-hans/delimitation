"""Case studies suggested by the video (phase 2+, uses vote data).

1. Outlier test of real delimitations: where do the ACTUAL current maps fall in
   our neutral ensembles (543-seat scenario), for the same 2024 votes?
   Highlighted: Assam (2023 delimitation) and J&K (2022), plus every state.
2. Assam AC population spread under Census 2011 (the video's "1 lakh to 3 lakh"
   claim), from our population layer.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, PROCESSED, ROUND_SEEDS, seats  # noqa: E402
from delim.scoring import unit_votes, vote_context  # noqa: E402

P1 = OUTPUTS / "phase1_blind"
OUT = OUTPUTS / "case_studies"
ELECTION = "2024"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    uv = unit_votes(ELECTION)
    comp_bloc = uv[uv.kind == "comp"].drop_duplicates("name").set_index("name").bloc.to_dict()
    u = gpd.read_file(PROCESSED / "units.gpkg", ignore_geometry=True)
    rows = []
    for code, k in seats("s543").items():
        k = int(k)
        if k == 1:
            continue
        ctx = vote_context(code, k, ELECTION)
        lab = u[u.code == code].set_index("uid").loc[ctx.nodes, "pc_no"]
        a_cur = pd.factorize(lab)[0].astype(np.int32)
        blocs = np.array([comp_bloc.get(c, "OTHERS") for c in ctx.comp])
        cur = ctx.seats(a_cur)
        cur_nda = int((blocs[[ctx.comp.index(w) for w in cur["winners"]]] == "NDA").sum())
        ens_nda = []
        for rnd in ROUND_SEEDS:
            E = np.load(P1 / f"ensemble_s543_r{rnd}.npz")[code].astype(np.int32)
            for e in E:
                s = ctx.seats(e)
                ens_nda.append(int((blocs[[ctx.comp.index(w) for w in s["winners"]]] == "NDA").sum()))
        ens_nda = np.array(ens_nda)
        dev = np.abs(ctx.pop_dev(a_cur))
        rows.append(dict(code=code, seats=k, actual_map_nda=cur_nda, ensemble_median=float(np.median(ens_nda)),
                         ensemble_p05=float(np.percentile(ens_nda, 5)), ensemble_p95=float(np.percentile(ens_nda, 95)),
                         ensemble_min=int(ens_nda.min()), ensemble_max=int(ens_nda.max()),
                         share_of_ensemble_below=float((ens_nda < cur_nda).mean()),
                         share_of_ensemble_equal=float((ens_nda == cur_nda).mean()),
                         share_of_ensemble_above=float((ens_nda > cur_nda).mean()),
                         actual_map_max_pop_dev_2011=float(dev.max())))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"outlier_test_actual_maps_{ELECTION}.csv", index=False)
    print(df.to_string())

    # Assam AC population spread (2011)
    ac = gpd.read_file(PROCESSED / "ac_layer.gpkg", ignore_geometry=True)
    a = ac[ac.code == "AS"].sort_values("pop2011")
    summ = dict(n=len(a), min=float(a.pop2011.min()), min_ac=a.iloc[0].ac_name, max=float(a.pop2011.max()),
                max_ac=a.iloc[-1].ac_name, median=float(a.pop2011.median()),
                ratio_max_min=float(a.pop2011.max() / a.pop2011.min()),
                share_within_10pct=float((np.abs(a.pop2011 / a.pop2011.mean() - 1) <= 0.10).mean()))
    pd.Series(summ).to_csv(OUT / "assam_ac_population_2011.csv")
    a[["ac_no", "ac_name", "pc_no", "pop2011"]].round(0).to_csv(OUT / "assam_ac_population_2011_detail.csv", index=False)
    print(summ)


if __name__ == "__main__":
    main()
