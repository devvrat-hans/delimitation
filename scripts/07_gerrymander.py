"""PHASE 3: best-case and worst-case gerrymanders for the NDA.

For each scenario (543 / 824), round (1-3), state and direction (+1 maximise
NDA seats, -1 minimise), start from that round's neutral map and run
short-burst ReCom optimisation. Same hard rules as every other plan
(contiguity, +/-10% population) plus shape-plausibility bounds taken from the
same round's neutral ensemble (max boundary km, max district splits).
"""
import hashlib
import os
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROUND_SEEDS, SCENARIOS, seats  # noqa: E402
from delim.gerry import optimise  # noqa: E402
from delim.plans import canonical  # noqa: E402
from delim.scoring import plan_array, vote_context  # noqa: E402

P1 = OUTPUTS / "phase1_blind"
OUT = OUTPUTS / "phase3_gerrymander"
ELECTION = "2024"
BURSTS_PER_SEAT = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
BURST_LEN = 10


def seed_for(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def run_task(task):
    scenario, rnd, code, k, direction = task
    t0 = time.time()
    ctx = vote_context(code, k, ELECTION)
    plan = pd.read_csv(P1 / "plans" / f"neutral_{scenario}_r{rnd}.csv")
    a0 = plan_array(ctx, plan[plan.code == code])
    if k == 1:
        s = ctx.seats(a0)
        return dict(task=task, plan=a0, nodes=ctx.nodes, seats=s, start=s, secs=0.0, trace=[])
    bounds = pd.read_csv(P1 / "ensemble_metrics.csv")
    b = bounds[(bounds.scenario == scenario) & (bounds["round"] == rnd) & (bounds.code == code)].iloc[0]
    init = ctx.partition(ctx.assign_dict(a0))
    rng = random.Random(seed_for(ROUND_SEEDS[rnd], scenario, code, "gerry", direction))
    n_bursts = BURSTS_PER_SEAT * k
    best, a, s_best, trace = optimise(ctx, init, direction, n_bursts, BURST_LEN, rng,
                                      max_cut_km=float(b.cut_km_max), max_splits=int(b.splits_max))
    start = ctx.seats(a0)
    sd = ctx.seats(a)
    return dict(task=task, plan=canonical(a).astype(np.int16), nodes=ctx.nodes, seats=sd, start=start,
                secs=time.time() - t0, trace=[float(trace[i]) for i in np.linspace(0, len(trace) - 1, 21).astype(int)],
                cut_km=ctx.cut_km(a), splits=ctx.admin_splits(a), max_abs_dev=float(np.abs(ctx.pop_dev(a)).max()),
                bound_cut=float(b.cut_km_max), bound_splits=int(b.splits_max))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "plans").mkdir(exist_ok=True)
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
    tasks = []
    for sc in SCENARIOS:
        for rnd in ROUND_SEEDS:
            for code, k in seats(sc).items():
                if only and code not in only:
                    continue
                for direction in (+1, -1):
                    tasks.append((sc, rnd, code, int(k), direction))
    tasks.sort(key=lambda t: -t[3])
    results = []
    t0 = time.time()
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for i, r in enumerate(pool.imap_unordered(run_task, tasks)):
            results.append(r)
            sc, rnd, code, k, d = r["task"]
            print(f"[{i + 1}/{len(tasks)}] {sc} r{rnd} {code:2s} k={k:3d} dir={d:+d} {r['secs']:6.0f}s "
                  f"NDA {r['start'].get('NDA', 0)} -> {r['seats'].get('NDA', 0)} "
                  f"(elapsed {time.time() - t0:.0f}s)", flush=True)
    rows, plan_rows, diag = [], {}, []
    for r in results:
        sc, rnd, code, k, d = r["task"]
        tag = "best" if d > 0 else "worst"
        for c in [x for x in r["seats"] if x not in ("winners", "nda_credit", "nda_seat_party")]:
            rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp=c, seats=r["seats"][c]))
        rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp="BJP (credited)",
                         seats=r["seats"].get("nda_credit", {}).get("BJP", 0)))
        plan_rows.setdefault((tag, sc, rnd), []).extend(
            (uid, code, int(x), w) for uid, x in zip(r["nodes"], r["plan"])
            for w in [None])
        diag.append(dict(plan=tag, scenario=sc, round=rnd, code=code, seats=k, secs=round(r["secs"], 1),
                         nda_start=r["start"].get("NDA", 0), nda_end=r["seats"].get("NDA", 0),
                         cut_km=r.get("cut_km"), bound_cut=r.get("bound_cut"), splits=r.get("splits"),
                         bound_splits=r.get("bound_splits"), max_abs_dev=r.get("max_abs_dev"),
                         trace=json.dumps(r["trace"])))
        # winners per district for maps
        for dd, w in enumerate(r["seats"]["winners"]):
            pass
    pd.DataFrame(rows).to_csv(OUT / f"seats_gerrymander_{ELECTION}.csv", index=False)
    pd.DataFrame(diag).to_csv(OUT / f"diagnostics_{ELECTION}.csv", index=False)
    for (tag, sc, rnd), pr in plan_rows.items():
        pd.DataFrame([(u, c, x) for u, c, x, _ in pr], columns=["uid", "code", "district"]).to_csv(
            OUT / "plans" / f"{tag}_{sc}_r{rnd}.csv", index=False)
    print("done in", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
