"""PHASE 2: count seats for the (already committed) blind plans using 2024 votes.

Scores, without modifying any phase-1 file:
  * the current 2024 map (543 scenario) -> validation against actual results
  * the 3 neutral maps per scenario
  * the 3 x 1,000-plan neutral ensembles per scenario (national totals are
    formed by adding sample i of every state, which is a valid draw because
    states are sampled independently)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROUND_SEEDS, SCENARIOS, seats  # noqa: E402
from delim.scoring import plan_array, unit_votes, vote_context  # noqa: E402

P1 = OUTPUTS / "phase1_blind"
OUT = OUTPUTS / "phase2_scored"
ELECTION = sys.argv[1] if len(sys.argv) > 1 else "2024"


def bloc_of(comp_bloc: dict, name: str) -> str:
    return comp_bloc.get(name, "OTHERS")


def seat_rows(ctx, a, comp_bloc, **meta):
    s = ctx.seats(a)
    rows = []
    for c in ctx.comp:
        rows.append(dict(**meta, code=ctx.code, comp=c, bloc=bloc_of(comp_bloc, c), seats=s[c]))
    bjp = s.get("nda_credit", {}).get("BJP", 0)
    return rows, bjp, s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    uv = unit_votes(ELECTION)
    comp_bloc = uv[uv.kind == "comp"].drop_duplicates("name").set_index("name").bloc.to_dict()
    units = pd.read_csv(P1 / "plans" / "neutral_s543_r1.csv")[["uid", "code"]]

    # ---- current 2024 map --------------------------------------------------
    import geopandas as gpd
    from delim.config import PROCESSED
    u = gpd.read_file(PROCESSED / "units.gpkg", ignore_geometry=True)
    cur_rows, cur_bjp, cur_winners = [], {}, []
    for code, k in seats("s543").items():
        ctx = vote_context(code, int(k), ELECTION)
        plan = u[u.code == code][["uid", "pc_no"]].rename(columns={"pc_no": "district"})
        lab = plan.set_index("uid").loc[ctx.nodes, "district"]
        a = pd.factorize(lab)[0].astype(np.int32)
        pcs = pd.factorize(lab)[1]
        rows, bjp, s = seat_rows(ctx, a, comp_bloc, plan="current_2024_map", scenario="s543", round=0)
        cur_rows += rows
        cur_bjp[code] = bjp
        T = ctx.totals(a)
        for d, pc in enumerate(pcs):
            cur_winners.append(dict(code=code, pc_no=int(pc), winner_comp=s["winners"][d],
                                    nda_party=(s.get("nda_seat_party") or [None] * len(pcs))[d],
                                    margin_pct=float(100 * (np.sort(T[d])[-1] - np.sort(T[d])[-2]) / T[d].sum()) if T.shape[1] > 1 else 100.0))
    pd.DataFrame(cur_rows).to_csv(OUT / f"seats_current_2024_map_{ELECTION}.csv", index=False)
    pd.DataFrame(cur_winners).to_csv(OUT / f"winners_current_2024_map_{ELECTION}.csv", index=False)

    # ---- neutral maps + ensembles -------------------------------------------
    neu_rows, ens_rows, neu_winners = [], [], []
    for sc in SCENARIOS:
        for rnd in ROUND_SEEDS:
            plan = pd.read_csv(P1 / "plans" / f"neutral_{sc}_r{rnd}.csv")
            ens = np.load(P1 / f"ensemble_{sc}_r{rnd}.npz")
            nat = None
            for code, k in seats(sc).items():
                k = int(k)
                ctx = vote_context(code, k, ELECTION)
                a = plan_array(ctx, plan[plan.code == code])
                rows, bjp, s = seat_rows(ctx, a, comp_bloc, plan="neutral", scenario=sc, round=rnd)
                neu_rows += rows + [dict(plan="neutral", scenario=sc, round=rnd, code=code, comp="BJP (credited)",
                                         bloc="BJP", seats=bjp)]
                for d in range(k):
                    neu_winners.append(dict(scenario=sc, round=rnd, code=code, district=d, winner_comp=s["winners"][d],
                                            nda_party=(s.get("nda_seat_party") or [None] * k)[d]))
                # ensemble
                E = ens[code]
                euids = ens[f"{code}__uids"]
                assert list(euids) == list(ctx.nodes)
                blocs = np.array([bloc_of(comp_bloc, c) for c in ctx.comp])
                res = np.zeros((E.shape[0], 4), dtype=np.int32)  # NDA, BJP, INDIA, OTHERS
                for i, e in enumerate(E.astype(np.int32)):
                    if k == 1:
                        e = np.zeros_like(e)
                    s = ctx.seats(e)
                    win_b = blocs[[ctx.comp.index(w) for w in s["winners"]]]
                    res[i] = [(win_b == "NDA").sum(), s.get("nda_credit", {}).get("BJP", 0),
                              (win_b == "INDIA").sum(), (win_b == "OTHERS").sum()]
                nat = res if nat is None else nat + res
                for q, col in enumerate(["NDA", "BJP", "INDIA", "OTHERS"]):
                    ens_rows.append(dict(scenario=sc, round=rnd, code=code, bloc=col, mean=res[:, q].mean(),
                                         p05=np.percentile(res[:, q], 5), p50=np.median(res[:, q]),
                                         p95=np.percentile(res[:, q], 95), min=res[:, q].min(), max=res[:, q].max()))
            pd.DataFrame(nat, columns=["NDA", "BJP", "INDIA", "OTHERS"]).assign(scenario=sc, round=rnd).to_csv(
                OUT / f"ensemble_national_{sc}_r{rnd}_{ELECTION}.csv", index_label="sample")
            print(sc, rnd, "ensemble NDA median", np.median(nat[:, 0]), "range", nat[:, 0].min(), nat[:, 0].max(), flush=True)
    pd.DataFrame(neu_rows).to_csv(OUT / f"seats_neutral_{ELECTION}.csv", index=False)
    pd.DataFrame(neu_winners).to_csv(OUT / f"winners_neutral_{ELECTION}.csv", index=False)
    pd.DataFrame(ens_rows).to_csv(OUT / f"ensemble_by_state_{ELECTION}.csv", index=False)

    # ---- headline -----------------------------------------------------------
    nr = pd.DataFrame(neu_rows)
    head = nr.groupby(["scenario", "round", "bloc"]).seats.sum().unstack(fill_value=0)
    cr = pd.DataFrame(cur_rows).groupby("bloc").seats.sum()
    print("current 2024 map:", cr.to_dict(), "BJP:", sum(cur_bjp.values()))
    print(head.to_string())


if __name__ == "__main__":
    main()
