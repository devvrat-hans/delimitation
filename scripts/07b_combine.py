"""Combine finished gerrymander task files into the published CSVs/plans.

Usage: python scripts/07b_combine.py [ELECTION]   (default 2024)
Honours the same SCEN and TOL environment variables as 07_gerrymander.py.
Same output as the end of 07_gerrymander.py, but tolerates missing tasks
(reported in missing_tasks_<ELECTION>.csv) so partial results can be inspected.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROUND_SEEDS, seats  # noqa: E402

ELECTION = sys.argv[1] if len(sys.argv) > 1 else "2024"
TOL = float(os.environ["TOL"]) if os.environ.get("TOL") else None
OUT = OUTPUTS / (("phase3_gerrymander" if ELECTION == "2024" else f"phase3_gerrymander_{ELECTION}")
                 + (f"_tol{round(TOL * 100):02d}" if TOL else ""))
SCEN = os.environ.get("SCEN", "s824,s543").split(",")
TASKS = OUT / "_tasks"


def main():
    (OUT / "plans").mkdir(parents=True, exist_ok=True)
    rows, diag, missing = [], [], []
    plans = {}
    for sc in [x for x in ["s824", "s543"] if x in SCEN]:
        for rnd in ROUND_SEEDS:
            for code, k in seats(sc).items():
                for tag in ["best", "worst"]:
                    f = TASKS / f"{tag}_{sc}_r{rnd}_{code}"
                    if not Path(str(f) + ".json").exists():
                        missing.append((tag, sc, rnd, code))
                        continue
                    meta = json.load(open(str(f) + ".json"))
                    s = meta["seats"]
                    for c in [x for x in s if x not in ("winners", "nda_credit", "nda_seat_party")]:
                        rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp=c, seats=s[c]))
                    rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp="BJP (credited)",
                                     seats=s.get("nda_credit", {}).get("BJP", 0)))
                    diag.append(dict(plan=tag, scenario=sc, round=rnd, code=code, seats=k, tol=meta["tol"],
                                     secs=round(meta["secs"], 1), bursts=meta["bursts"],
                                     nda_start=meta["start"].get("NDA", 0), nda_end=s.get("NDA", 0),
                                     bjp_start=meta["start"].get("nda_credit", {}).get("BJP", 0),
                                     bjp_end=s.get("nda_credit", {}).get("BJP", 0),
                                     cut_km=meta.get("cut_km"), bound_cut=meta.get("bound_cut"),
                                     splits=meta.get("splits"), bound_splits=meta.get("bound_splits"),
                                     max_abs_dev=meta.get("max_abs_dev"),
                                     rebalanced=json.dumps(meta["rebalanced"]) if "rebalanced" in meta else "",
                                     trace=json.dumps(meta["trace"])))
                    z = np.load(str(f) + ".npz")
                    plans.setdefault((tag, sc, rnd), []).extend(
                        (int(u), code, int(x)) for u, x in zip(z["nodes"], z["plan"]))
    pd.DataFrame(rows).to_csv(OUT / f"seats_gerrymander_{ELECTION}.csv", index=False)
    pd.DataFrame(diag).to_csv(OUT / f"diagnostics_{ELECTION}.csv", index=False)
    pd.DataFrame(missing, columns=["plan", "scenario", "round", "code"]).to_csv(OUT / f"missing_tasks_{ELECTION}.csv", index=False)
    for (tag, sc, rnd), pr in plans.items():
        pd.DataFrame(pr, columns=["uid", "code", "district"]).to_csv(OUT / "plans" / f"{tag}_{sc}_r{rnd}.csv", index=False)
    print(f"combined {len(diag)} tasks; missing {len(missing)}")


if __name__ == "__main__":
    main()
