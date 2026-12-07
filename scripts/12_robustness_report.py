"""Robustness of the 824-seat gerrymander ranges (run after scripts/11_robustness.sh).

Compares, round by round, three versions of the same experiment:
  main     building-block votes from assembly segments (AC), +/-10% band
  pc       votes known only per parliamentary constituency (PC) and spread
           over its building blocks by population, +/-10% band
  tol05    AC votes, +/-5% band; the neutral reference is the round's neutral
           map moved inside +/-5% by a vote-blind ReCom walk
Writes results/robustness_s824.csv, results/robustness_s824.md and
results/figures/robustness_s824.png. Rounds with missing tasks are skipped.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, ROOT, ROUND_SEEDS, seats  # noqa: E402
from delim.maps import BLOC_COLORS  # noqa: E402
from delim.scoring import unit_votes  # noqa: E402

RES, FIG = ROOT / "results", ROOT / "results" / "figures"
P2 = OUTPUTS / "phase2_scored"
SC, MAJ, TWO_THIRDS = "s824", 413, 550
TEXT, TEXT2 = "#191919", "#666666"
VARIANTS = [
    ("main", "AC-segment votes, ±10% band (main run)", "2024", OUTPUTS / "phase3_gerrymander"),
    ("pc", "PC-level votes only, ±10% band", "2024pc", OUTPUTS / "phase3_gerrymander_2024pc"),
    ("tol05", "AC-segment votes, ±5% band", "2024", OUTPUTS / "phase3_gerrymander_tol05"),
]


def bloc_map(election):
    uv = unit_votes(election)
    return uv[uv.kind == "comp"].drop_duplicates("name").set_index("name").bloc.to_dict()


def tally(seat_dicts, cb):
    """Sum a list of per-state seat dicts (task JSON format) into blocs."""
    out = dict(NDA=0, BJP=0, INDIA=0, OTHERS=0)
    for s in seat_dicts:
        for c, n in s.items():
            if c in ("winners", "nda_credit", "nda_seat_party"):
                continue
            b = cb.get(c, "OTHERS")
            out[b if b in out else "OTHERS"] += n
        out["BJP"] += s.get("nda_credit", {}).get("BJP", 0)
    return out


def load_round(tasks_dir, rnd):
    """All task JSONs of one round, or None if any is missing."""
    metas = {}
    for code, k in seats(SC).items():
        for tag in ("best", "worst"):
            f = tasks_dir / f"{tag}_{SC}_r{rnd}_{code}.json"
            if not f.exists():
                return None
            metas[(tag, code)] = json.load(open(f))
    return metas


def main():
    rows, diag = [], []
    for key, label, election, out in VARIANTS:
        cb = bloc_map(election)
        for rnd in ROUND_SEEDS:
            metas = load_round(out / "_tasks", rnd)
            if metas is None:
                print(f"{key} round {rnd}: incomplete, skipped")
                continue
            best = tally([m["seats"] for (t, _), m in metas.items() if t == "best"], cb)
            worst = tally([m["seats"] for (t, _), m in metas.items() if t == "worst"], cb)
            if key == "tol05":  # neutral reference: the rebalanced starting maps
                neu = tally([m["start"] for (t, _), m in metas.items() if t == "best"], cb)
                ens_lo = ens_hi = None
                neutral_label = "neutral map moved into ±5%"
            else:
                n = pd.read_csv(P2 / f"seats_neutral_{election}.csv")
                n = n[(n.scenario == SC) & (n["round"] == rnd)].groupby("bloc").seats.sum()
                neu = dict(NDA=n.get("NDA", 0), BJP=n.get("BJP", 0), INDIA=n.get("INDIA", 0),
                           OTHERS=n.get("OTHERS", 0))
                e = pd.read_csv(P2 / f"ensemble_national_{SC}_r{rnd}_{election}.csv")
                ens_lo, ens_hi = int(e.NDA.min()), int(e.NDA.max())
                neutral_label = "neutral map"
            rows.append(dict(variant=key, label=label, round=rnd, neutral_reference=neutral_label,
                             neutral_NDA=int(neu["NDA"]), neutral_BJP=int(neu["BJP"]),
                             ensemble_NDA_min=ens_lo, ensemble_NDA_max=ens_hi,
                             best_NDA=int(best["NDA"]), best_BJP=int(best["BJP"]),
                             worst_NDA=int(worst["NDA"]), worst_BJP=int(worst["BJP"]),
                             spread_NDA=int(best["NDA"] - worst["NDA"])))
            opt = [m for m in metas.values() if "bound_cut" in m]
            diag.append(dict(variant=key, round=rnd, tasks=len(metas),
                             secs=round(sum(m["secs"] for m in metas.values())),
                             cut_bound_binding=np.mean([m["cut_km"] >= 0.98 * m["bound_cut"] for m in opt]),
                             split_bound_binding=np.mean([m["splits"] >= m["bound_splits"] for m in opt]),
                             max_abs_dev=max(m["max_abs_dev"] for m in opt),
                             bands=",".join(sorted({f"{m['tol']:.2f}" for m in metas.values()}))))
    if not rows:
        print("nothing to report")
        return
    t = pd.DataFrame(rows)
    t.to_csv(RES / "robustness_s824.csv", index=False)
    d = pd.DataFrame(diag)
    d.to_csv(OUTPUTS / "robustness_diagnostics_s824.csv", index=False)

    # markdown summary (NDA seats; BJP in brackets)
    lines = ["| Version | Round | Neutral | Best case for NDA | Worst case for NDA | Best − worst |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['label']} | {r['round']} | {r['neutral_NDA']} ({r['neutral_BJP']}) | "
                     f"{r['best_NDA']} ({r['best_BJP']}) | {r['worst_NDA']} ({r['worst_BJP']}) | {r['spread_NDA']} |")
    (RES / "robustness_s824.md").write_text(
        "NDA seats out of 824, same 2024 votes (BJP seats in brackets). Majority 413; two-thirds 550.\n"
        "For the ±5% version the neutral column is the round's neutral map moved inside ±5% by vote-blind "
        "ReCom splits (`StateContext.rebalance`). One exception: Maharashtra's round-3 neutral map could not be "
        "brought inside ±5%, so its start is a fresh random ±5% map improved by the phase-1 neutral optimiser "
        "(vote-blind; see [methodology](../docs/methodology.md) §5b).\n\n" + "\n".join(lines) + "\n")

    # figure: one row per version, three rounds as dots
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ys = {v[0]: 2 - i for i, v in enumerate(VARIANTS)}
    for key, label, _, _ in VARIANTS:
        s = t[t.variant == key]
        if not len(s):
            continue
        y = ys[key]
        ax.hlines(y, s.worst_NDA.min(), s.best_NDA.max(), color="#e0e0e0", lw=8, zorder=1)
        for col, c, dy in (("worst_NDA", BLOC_COLORS["INDIA"], 0), ("neutral_NDA", "#555555", 0),
                           ("best_NDA", BLOC_COLORS["NDA"], 0)):
            ax.scatter(s[col], [y + dy] * len(s), s=60, color=c, edgecolor="white", linewidth=2, zorder=3)
        ax.text(s.worst_NDA.min() - 6, y, "/".join(map(str, s.worst_NDA)), ha="right", va="center",
                fontsize=8.5, color=TEXT)
        ax.text(s.best_NDA.max() + 6, y, "/".join(map(str, s.best_NDA)), ha="left", va="center",
                fontsize=8.5, color=TEXT)
        ax.text(s.neutral_NDA.mean(), y + 0.28, "/".join(map(str, s.neutral_NDA)), ha="center",
                fontsize=8.5, color=TEXT2)
    for x, lab in ((MAJ, f"majority {MAJ}"), (TWO_THIRDS, f"two-thirds {TWO_THIRDS}")):
        ax.axvline(x, color="#191919" if x == MAJ else "#999999", lw=1, ls="-" if x == MAJ else ":", zorder=0)
        ax.text(x, -0.75, lab, ha="center", fontsize=8.5, color=TEXT)
    ax.set_yticks(list(ys.values()), [v[1] for v in VARIANTS], fontsize=9)
    ax.set_ylim(-0.95, 2.6)
    ax.set_xlim(t.worst_NDA.min() - 45, t.best_NDA.max() + 45)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.scatter([], [], color=BLOC_COLORS["INDIA"], label="worst case for NDA")
    ax.scatter([], [], color="#555555", label="neutral reference")
    ax.scatter([], [], color=BLOC_COLORS["NDA"], label="best case for NDA")
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.12), ncol=3, fontsize=8.5, frameon=False)
    ax.set_xlabel("NDA seats out of 824 (same 2024 votes; values are rounds 1/2/3)", color=TEXT)
    fig.tight_layout()
    fig.savefig(FIG / "robustness_s824.png", dpi=170)
    plt.close(fig)
    print(t.drop(columns=["label"]).to_string(index=False))
    print(d.to_string(index=False))


if __name__ == "__main__":
    main()
