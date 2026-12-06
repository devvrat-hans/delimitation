"""PHASE 1 (BLIND): neutral plans + neutral ensembles, with NO vote data.

For each scenario (543 / 824 seats), each of 3 independent rounds and each
state/UT:
  1. draw a random valid starting plan (recursive spanning-tree partition);
  2. ENSEMBLE: run an unbiased ReCom random walk and keep 1,000 evenly spaced
     plans (the distribution of maps a neutral process could produce);
  3. NEUTRAL MAP: short-burst optimisation of a vote-blind score
     (boundary length + administrative-district splits + population deviation).

Each finished task is saved immediately under outputs/phase1_blind/_tasks/ so
the run can resume after an interruption. Nothing here reads, downloads or
references election results.
"""
import hashlib
import os
import json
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
from delim.plans import StateContext, canonical, random_walk, short_bursts  # noqa: E402

OUT = OUTPUTS / "phase1_blind"
TASKS = OUT / "_tasks"
N_SAMPLES = 1000


def seed_for(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def metrics(ctx, a):
    dev = ctx.pop_dev(a)
    return dict(cut_km=ctx.cut_km(a), admin_splits=ctx.admin_splits(a), max_abs_dev=float(np.abs(dev).max()),
                mean_abs_dev=float(np.abs(dev).mean()), neutral_score=float(ctx.neutral_score(a)))


def task_path(task):
    scenario, rnd, code, k = task
    return TASKS / f"{scenario}_r{rnd}_{code}"


def run_task(task):
    try:
        return _run_task(task)
    except Exception:  # never let one state kill the whole pool
        return dict(task=task, error=traceback.format_exc())


def _run_task(task):
    scenario, rnd, code, k = task
    t0 = time.time()
    ctx = StateContext(code, k)
    n = len(ctx.nodes)
    if k == 1:
        a = np.zeros(n, dtype=np.int16)
        ens = np.zeros((N_SAMPLES, n), dtype=np.int16)
        nm = metrics(ctx, a)
        res = dict(task=task, neutral=a, ensemble=ens, nodes=ctx.nodes, secs=0.0, tol=ctx.tol,
                   neutral_metrics=nm, ens_metrics=[nm])
    else:
        init, tol = ctx.robust_initial_partition(
            lambda t, i: seed_for(ROUND_SEEDS[rnd], scenario, code, "init", t, i))

        # --- ensemble: burn-in then 1,000 samples -----------------------------
        rng_e = random.Random(seed_for(ROUND_SEEDS[rnd], scenario, code, "ensemble"))
        burn = max(2000, 30 * k)
        thin = max(5, (20 * k) // 100)
        from gerrychain import MarkovChain
        from gerrychain.accept import always_accept
        chain = MarkovChain(ctx.proposal(rng_e), ctx.constraints(init), always_accept, init, total_steps=burn)
        last = None
        for last in chain:
            pass
        ens = random_walk(ctx, last, N_SAMPLES * thin, thin, rng_e)
        ens_m = [metrics(ctx, e) for e in ens]

        # --- neutral map: minimise the vote-blind score -----------------------
        rng_n = random.Random(seed_for(ROUND_SEEDS[rnd], scenario, code, "neutral"))
        n_bursts = 400 * k + 1000
        _, best_a, best_s, trace = short_bursts(ctx, init, lambda a: -ctx.neutral_score(a), n_bursts, 10, rng_n)
        res = dict(task=task, neutral=canonical(best_a).astype(np.int16), ensemble=ens, nodes=ctx.nodes,
                   secs=time.time() - t0, tol=tol, neutral_metrics=metrics(ctx, best_a), ens_metrics=ens_m)
    p = task_path(task)
    np.savez_compressed(str(p) + ".npz", neutral=res["neutral"], ensemble=res["ensemble"],
                        nodes=np.array(res["nodes"], dtype=np.int32))
    with open(str(p) + ".json", "w") as f:
        json.dump(dict(task=list(task), secs=res["secs"], tol=res["tol"], neutral_metrics=res["neutral_metrics"],
                       ens_metrics=res["ens_metrics"]), f)
    return dict(task=task, secs=res["secs"], tol=res["tol"], neutral_metrics=res["neutral_metrics"])


def all_tasks():
    tasks = []
    for scenario in SCENARIOS:
        for rnd in ROUND_SEEDS:
            for code, k in seats(scenario).items():
                tasks.append((scenario, rnd, code, int(k)))
    return tasks


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TASKS.mkdir(exist_ok=True)
    (OUT / "plans").mkdir(exist_ok=True)
    tasks = [t for t in all_tasks() if not Path(str(task_path(t)) + ".json").exists()]
    tasks.sort(key=lambda t: -t[3])
    print(f"{len(tasks)} tasks to run", flush=True)
    t0 = time.time()
    errors = []
    if tasks:
        with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
            for i, r in enumerate(pool.imap_unordered(run_task, tasks)):
                s, rnd, code, k = r["task"]
                if "error" in r:
                    errors.append(r)
                    print(f"[{i + 1}/{len(tasks)}] {s} r{rnd} {code} FAILED\n{r['error']}", flush=True)
                    continue
                nm = r["neutral_metrics"]
                print(f"[{i + 1}/{len(tasks)}] {s} r{rnd} {code:2s} k={k:3d} {r['secs']:6.0f}s tol={r['tol']:.2f} "
                      f"cut={nm['cut_km']:.0f} splits={nm['admin_splits']} maxdev={nm['max_abs_dev']:.3f} "
                      f"(elapsed {time.time() - t0:.0f}s)", flush=True)
    if errors:
        print(f"{len(errors)} task(s) failed; not writing combined outputs")
        sys.exit(1)

    # --- combine per-task files into the published outputs ---------------------
    rows_m, rows_e = [], []
    for scenario in SCENARIOS:
        for rnd in ROUND_SEEDS:
            plan_rows, ens_store = [], {}
            for code, k in seats(scenario).items():
                p = task_path((scenario, rnd, code, int(k)))
                z = np.load(str(p) + ".npz")
                meta = json.load(open(str(p) + ".json"))
                for uid, d in zip(z["nodes"], z["neutral"]):
                    plan_rows.append((int(uid), code, int(d)))
                ens_store[code] = z["ensemble"]
                ens_store[f"{code}__uids"] = z["nodes"]
                rows_m.append(dict(scenario=scenario, round=rnd, code=code, seats=int(k), tol=meta["tol"],
                                   secs=round(meta["secs"], 1), **meta["neutral_metrics"]))
                em = pd.DataFrame(meta["ens_metrics"])
                rows_e.append(dict(scenario=scenario, round=rnd, code=code, tol=meta["tol"],
                                   cut_km_median=em.cut_km.median(), cut_km_max=em.cut_km.max(),
                                   splits_median=em.admin_splits.median(), splits_max=em.admin_splits.max(),
                                   maxdev_median=em.max_abs_dev.median()))
            pd.DataFrame(plan_rows, columns=["uid", "code", "district"]).to_csv(
                OUT / "plans" / f"neutral_{scenario}_r{rnd}.csv", index=False)
            np.savez_compressed(OUT / f"ensemble_{scenario}_r{rnd}.npz", **ens_store)
    pd.DataFrame(rows_m).to_csv(OUT / "neutral_plan_metrics.csv", index=False)
    pd.DataFrame(rows_e).to_csv(OUT / "ensemble_metrics.csv", index=False)
    print("done in", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
