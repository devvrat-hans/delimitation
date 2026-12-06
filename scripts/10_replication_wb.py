"""Replication of the West Bengal simulation reported by PTI (29 Nov 2026),
attributed to Yogendra Yadav with Prateik Mahajan (Yale) and a Harvard team:
63 seats (+50%), 2019 Lok Sabha votes; reported BJP/TMC seats:
  even-handed 28/33, BJP-favouring (<=10% population difference) 36/27,
  TMC-favouring 17/46.

We use our own blind West Bengal maps (824-seat scenario => 63 seats), the
same +/-10% rule, 2019 assembly-segment votes, and our optimiser (best/worst
case for the BJP/NDA). Also repeated with 2024 votes for comparison.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROOT, ROUND_SEEDS  # noqa: E402
from delim.scoring import plan_array, vote_context  # noqa: E402

P1 = OUTPUTS / "phase1_blind"
RES = ROOT / "results"
REPORTED = {"even-handed": (28, 33), "BJP-favouring": (36, 27), "TMC-favouring": (17, 46)}


def tally(ctx, a):
    s = ctx.seats(a)
    names = {c: s[c] for c in ctx.comp}
    tmc = sum(v for c, v in names.items() if "AITC" in c)
    return dict(BJP=names.get("NDA", 0), TMC=tmc, other=ctx.k - names.get("NDA", 0) - tmc)


def run(election, gdir):
    ctx = vote_context("WB", 63, election)
    rows = []
    for rnd in ROUND_SEEDS:
        plan = pd.read_csv(P1 / "plans" / f"neutral_s824_r{rnd}.csv")
        rows.append(dict(election=election, plan="neutral map", round=rnd, **tally(ctx, plan_array(ctx, plan[plan.code == "WB"]))))
        E = np.load(P1 / f"ensemble_s824_r{rnd}.npz")["WB"].astype(np.int32)
        t = pd.DataFrame([tally(ctx, e) for e in E])
        rows.append(dict(election=election, plan="neutral ensemble median", round=rnd, BJP=t.BJP.median(),
                         TMC=t.TMC.median(), other=t.other.median(),
                         BJP_range=f"{t.BJP.min()}-{t.BJP.max()}", TMC_range=f"{t.TMC.min()}-{t.TMC.max()}"))
        for tag in ["best", "worst"]:
            f = gdir / "plans" / f"{tag}_s824_r{rnd}.csv"
            if f.exists():
                p = pd.read_csv(f)
                rows.append(dict(election=election, plan=f"{tag} case for BJP", round=rnd,
                                 **tally(ctx, plan_array(ctx, p[p.code == "WB"]))))
    return rows


def main():
    rows = run("2019", OUTPUTS / "phase3_gerrymander_2019") + run("2024", OUTPUTS / "phase3_gerrymander")
    df = pd.DataFrame(rows)
    RES.mkdir(exist_ok=True)
    df.to_csv(RES / "replication_west_bengal.csv", index=False)
    print(df.to_string())


if __name__ == "__main__":
    main()
