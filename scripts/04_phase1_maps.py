"""PHASE 1 (BLIND): maps + summary of the neutral plans, and the hash manifest.

Also measures the *current* 2024 Lok Sabha map with the same vote-blind
metrics, for comparison (population deviation under Census 2011, boundary
length, district splits).

`python scripts/04_phase1_maps.py --maps-only` redraws only the map images
(used on 7 Dec 2026 to redraw them on India's full official outline; the
plans, metrics and MANIFEST.sha256 are left untouched).
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, PROCESSED, ROUND_SEEDS, SCENARIOS, seats  # noqa: E402
from delim.maps import color_districts, dissolve_plan, plot_plan, units  # noqa: E402
from delim.plans import StateContext  # noqa: E402

OUT = OUTPUTS / "phase1_blind"


def current_plan() -> pd.DataFrame:
    u = units()
    return pd.DataFrame({"uid": u.uid, "code": u.code, "district": u.pc_no})


def draw_maps(cp: pd.DataFrame):
    mdir = OUT / "maps"
    for sc in SCENARIOS:
        for rnd in ROUND_SEEDS:
            plan = pd.read_csv(OUT / "plans" / f"neutral_{sc}_r{rnd}.csv")
            d = dissolve_plan(plan)
            cols = color_districts(d)
            n = int(seats(sc).__len__() and sum(seats(sc).values()))
            plot_plan(d, cols, f"Neutral map — {n} seats, round {rnd}",
                      mdir / f"neutral_{sc}_r{rnd}.png",
                      subtitle="Drawn from 2011 population and geography only (no vote data). ±10% population band, contiguous.")
            if rnd == 1:
                plot_plan(d, cols, f"Neutral map — Uttar Pradesh, {seats(sc)['UP']} seats (round 1)",
                          mdir / f"neutral_{sc}_r1_UP.png", codes=["UP"], figsize=(11, 9))
    d = dissolve_plan(cp)
    plot_plan(d, color_districts(d), "Current Lok Sabha map (2008 delimitation; Assam 2023, J&K 2022)",
              mdir / "current_2024_map.png", subtitle="543 seats, as rebuilt from this project's building blocks.")


def main():
    if "--maps-only" in sys.argv:
        draw_maps(current_plan())
        return
    m = pd.read_csv(OUT / "neutral_plan_metrics.csv")
    rows = []
    for (sc, rnd), g in m.groupby(["scenario", "round"]):
        rows.append(dict(scenario=sc, round=rnd, seats=g.seats.sum(), boundary_km=g.cut_km.sum().round(0),
                         district_splits=g.admin_splits.sum(),
                         worst_state_max_dev=g.max_abs_dev.max().round(3),
                         seat_weighted_mean_abs_dev=(g.mean_abs_dev * g.seats).sum() / g.seats.sum()))
    # the current (2008-delimitation) map, measured the same way
    cp = current_plan()
    cur = []
    for code, k in seats("s543").items():
        ctx = StateContext(code, int(k))
        sub = cp[cp.code == code].set_index("uid").loc[ctx.nodes]
        lab = pd.factorize(sub.district)[0].astype(np.int32)
        dev = ctx.pop_dev(lab)
        cur.append(dict(code=code, seats=k, cut_km=ctx.cut_km(lab), admin_splits=ctx.admin_splits(lab),
                        max_abs_dev=np.abs(dev).max(), mean_abs_dev=np.abs(dev).mean()))
    cur = pd.DataFrame(cur)
    cur.to_csv(OUT / "current_2024_map_blind_metrics.csv", index=False)
    rows.append(dict(scenario="current_2024_map", round=0, seats=cur.seats.sum(), boundary_km=cur.cut_km.sum().round(0),
                     district_splits=cur.admin_splits.sum(), worst_state_max_dev=cur.max_abs_dev.max().round(3),
                     seat_weighted_mean_abs_dev=(cur.mean_abs_dev * cur.seats).sum() / cur.seats.sum()))
    summ = pd.DataFrame(rows)
    summ["seat_weighted_mean_abs_dev"] = summ.seat_weighted_mean_abs_dev.round(4)
    summ.to_csv(OUT / "summary.csv", index=False)
    print(summ.to_string())

    draw_maps(cp)

    # manifest of phase-1 outputs
    lines = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "MANIFEST.sha256" and "_tasks" not in p.parts:
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT.parent.parent)}")
    (OUT / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    print("manifest entries:", len(lines))


if __name__ == "__main__":
    main()
