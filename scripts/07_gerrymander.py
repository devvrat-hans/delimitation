"""PHASE 3: best-case and worst-case gerrymanders for the NDA.

For each scenario (824 first, then 543), round (1-3), state and direction
(+1 maximise NDA seats, -1 minimise), start from that round's neutral map and
run short-burst ReCom optimisation. Same hard rules as every other plan
(contiguity, the state's population band - +/-10% except where phase 1 had to
widen it) plus shape-plausibility bounds from the same round's neutral
ensemble (max boundary km, max district splits).

Usage: python scripts/07_gerrymander.py [BURSTS_PER_SEAT] [ELECTION] [STATES]
Each task is checkpointed under outputs/phase3_gerrymander/_tasks/.

Robustness options (environment variables):
  SCEN=s824     only these scenarios (comma-separated)
  ROUNDS=1,2    only these rounds
  TOL=0.05      tighter population band: each neutral start is first brought
                inside +/-TOL by a vote-blind ReCom walk (StateContext.rebalance),
                then optimised under +/-TOL. If that fails, the start is a fresh
                random +/-TOL plan improved by the phase-1 neutral optimiser
                (vote-blind, same score and budget). States whose phase-1 band had
                to be widened keep that band. Output goes to <outdir>_tol05/.
With SCEN or ROUNDS set, combine afterwards with scripts/07b_combine.py.
"""
import fcntl
import hashlib
import json
import os
import random
import sys
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROUND_SEEDS, SCENARIOS, seats  # noqa: E402
from delim.gerry import optimise  # noqa: E402
from delim.plans import canonical, short_bursts  # noqa: E402
from delim.scoring import plan_array, vote_context  # noqa: E402

P1 = OUTPUTS / "phase1_blind"
BURSTS_PER_SEAT = int(sys.argv[1]) if len(sys.argv) > 1 else 100
ELECTION = sys.argv[2] if len(sys.argv) > 2 else "2024"
ONLY = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
SCEN = os.environ.get("SCEN")
ROUNDS = os.environ.get("ROUNDS")
TOL = float(os.environ["TOL"]) if os.environ.get("TOL") else None
OUT = OUTPUTS / (("phase3_gerrymander" if ELECTION == "2024" else f"phase3_gerrymander_{ELECTION}")
                 + (f"_tol{round(TOL * 100):02d}" if TOL else ""))
TASKS = OUT / "_tasks"
BURST_LEN = 10


def seed_for(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def tpath(task):
    sc, rnd, code, k, d = task
    return TASKS / f"{'best' if d > 0 else 'worst'}_{sc}_r{rnd}_{code}"


def run_task(task):
    try:
        return _run_task(task)
    except Exception:
        return dict(task=task, error=traceback.format_exc())


def _run_task(task):
    scenario, rnd, code, k, direction = task
    t0 = time.time()
    nm = pd.read_csv(P1 / "neutral_plan_metrics.csv")
    tol = float(nm[(nm.scenario == scenario) & (nm["round"] == rnd) & (nm.code == code)].tol.iloc[0])
    ctx = vote_context(code, k, ELECTION, tol=tol)
    plan = pd.read_csv(P1 / "plans" / f"neutral_{scenario}_r{rnd}.csv")
    a0 = plan_array(ctx, plan[plan.code == code])
    meta = dict(task=list(task))
    if TOL and tol <= 0.10 + 1e-9 and k > 1:
        # vote-blind: depends only on the plan, populations and a seed
        ctx.reselect = True
        rb = random.Random(seed_for(ROUND_SEEDS[rnd], scenario, code, "rebalance", TOL))
        how = "neutral map rebalanced"
        try:
            a0 = ctx.rebalance(a0, TOL, rb)
        except RuntimeError:
            # fallback (still vote-blind): a fresh random plan drawn within +/-TOL,
            # then the phase-1 neutral optimiser (same score, same budget) under +/-TOL,
            # so the start is a neutral map in the same sense as every other start
            # computed once and shared by both directions (GerryChain is not bit-for-bit
            # reproducible, so recomputing it per task would give two different starts)
            cache = TASKS / f"start_{scenario}_r{rnd}_{code}.npz"
            with open(str(cache) + ".lock", "w") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX)
                if cache.exists():
                    a0 = np.load(cache)["plan"]
                else:
                    p0, _ = ctx.robust_initial_partition(
                        lambda t, i: seed_for(ROUND_SEEDS[rnd], scenario, code, "fresh", t, i), tols=(TOL,))
                    ctx.tol = TOL
                    _, a0, _, _ = short_bursts(ctx, p0, lambda a: -ctx.neutral_score(a), 150 * k + 500, 10,
                                               random.Random(seed_for(ROUND_SEEDS[rnd], scenario, code, "neutral", TOL)))
                    np.savez_compressed(cache, plan=np.asarray(a0))
            how = "fresh random plan + neutral optimiser (rebalancing failed)"
        ctx.tol = TOL
        tol = TOL
        meta["rebalanced"] = dict(start=how, max_abs_dev=float(np.abs(ctx.pop_dev(a0)).max()),
                                  cut_km=ctx.cut_km(a0), splits=ctx.admin_splits(a0))
    start = ctx.seats(a0)
    meta.update(tol=tol, start=start)
    if k == 1 or ctx.C == 1:
        a, trace, extra = a0, [], {}
    else:
        b = pd.read_csv(P1 / "ensemble_metrics.csv")
        b = b[(b.scenario == scenario) & (b["round"] == rnd) & (b.code == code)].iloc[0]
        init = ctx.partition(ctx.assign_dict(a0))
        parts = (ROUND_SEEDS[rnd], scenario, code, "gerry", direction, ELECTION) + ((f"tol{TOL}",) if TOL else ())
        rng = random.Random(seed_for(*parts))
        _, a, _, trace = optimise(ctx, init, direction, BURSTS_PER_SEAT * k, BURST_LEN, rng,
                                  max_cut_km=float(b.cut_km_max), max_splits=int(b.splits_max))
        extra = dict(cut_km=ctx.cut_km(a), bound_cut=float(b.cut_km_max), splits=ctx.admin_splits(a),
                     bound_splits=int(b.splits_max), max_abs_dev=float(np.abs(ctx.pop_dev(a)).max()))
    meta.update(extra, seats=ctx.seats(a), secs=time.time() - t0, bursts=BURSTS_PER_SEAT * k,
                trace=[float(trace[i]) for i in np.linspace(0, len(trace) - 1, 21).astype(int)] if trace else [])
    np.savez_compressed(str(tpath(task)) + ".npz", plan=canonical(np.asarray(a)).astype(np.int16),
                        nodes=np.array(ctx.nodes, dtype=np.int32))
    with open(str(tpath(task)) + ".json", "w") as f:
        json.dump(meta, f)
    return dict(task=task, secs=meta["secs"], start=start.get("NDA", 0), end=meta["seats"].get("NDA", 0))


def main():
    TASKS.mkdir(parents=True, exist_ok=True)
    (OUT / "plans").mkdir(exist_ok=True)
    scen = ["s824", "s543"] if ELECTION.startswith("2024") else ["s824"]
    if SCEN:
        scen = [x for x in scen if x in SCEN.split(",")]
    rounds = [r for r in ROUND_SEEDS if not ROUNDS or str(r) in ROUNDS.split(",")]
    tasks = []
    for sc in scen:
        for rnd in rounds:
            for code, k in seats(sc).items():
                if ONLY and code not in ONLY:
                    continue
                for d in (+1, -1):
                    tasks.append((sc, rnd, code, int(k), d))
    todo = [t for t in tasks if not Path(str(tpath(t)) + ".json").exists()]
    todo.sort(key=lambda t: (t[0] != "s824", t[1], -t[3]))  # bill scenario first, round by round
    print(f"{len(todo)} of {len(tasks)} tasks to run; {BURSTS_PER_SEAT} bursts/seat", flush=True)
    t0 = time.time()
    errors = 0
    if todo:
        with Pool(int(os.environ.get("WORKERS", "1"))) as pool:
            for i, r in enumerate(pool.imap_unordered(run_task, todo)):
                sc, rnd, code, k, d = r["task"]
                if "error" in r:
                    errors += 1
                    print(f"[{i + 1}/{len(todo)}] {sc} r{rnd} {code} dir={d:+d} FAILED\n{r['error']}", flush=True)
                    continue
                print(f"[{i + 1}/{len(todo)}] {sc} r{rnd} {code:2s} k={k:3d} dir={d:+d} {r['secs']:6.0f}s "
                      f"NDA {r['start']} -> {r['end']} (elapsed {time.time() - t0:.0f}s)", flush=True)
    if errors:
        sys.exit(1)
    if SCEN or ROUNDS:
        print("subset run finished; combine with scripts/07b_combine.py", ELECTION, flush=True)
        return

    # combine
    rows, diag = [], []
    for t in tasks:
        sc, rnd, code, k, d = t
        tag = "best" if d > 0 else "worst"
        meta = json.load(open(str(tpath(t)) + ".json"))
        s = meta["seats"]
        for c in [x for x in s if x not in ("winners", "nda_credit", "nda_seat_party")]:
            rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp=c, seats=s[c]))
        rows.append(dict(plan=tag, scenario=sc, round=rnd, code=code, comp="BJP (credited)",
                         seats=s.get("nda_credit", {}).get("BJP", 0)))
        diag.append(dict(plan=tag, scenario=sc, round=rnd, code=code, seats=k, tol=meta["tol"],
                         secs=round(meta["secs"], 1), bursts=meta["bursts"],
                         nda_start=meta["start"].get("NDA", 0), nda_end=s.get("NDA", 0),
                         cut_km=meta.get("cut_km"), bound_cut=meta.get("bound_cut"), splits=meta.get("splits"),
                         bound_splits=meta.get("bound_splits"), max_abs_dev=meta.get("max_abs_dev"),
                         trace=json.dumps(meta["trace"])))
    pd.DataFrame(rows).to_csv(OUT / f"seats_gerrymander_{ELECTION}.csv", index=False)
    pd.DataFrame(diag).to_csv(OUT / f"diagnostics_{ELECTION}.csv", index=False)
    for sc in scen:
        for rnd in ROUND_SEEDS:
            for tag, d in (("best", 1), ("worst", -1)):
                pr = []
                for code, k in seats(sc).items():
                    if ONLY and code not in ONLY:
                        continue
                    z = np.load(str(tpath((sc, rnd, code, int(k), d))) + ".npz")
                    pr += [(int(u), code, int(x)) for u, x in zip(z["nodes"], z["plan"])]
                pd.DataFrame(pr, columns=["uid", "code", "district"]).to_csv(
                    OUT / "plans" / f"{tag}_{sc}_r{rnd}.csv", index=False)
    print("done in", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
