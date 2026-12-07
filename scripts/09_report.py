"""Results tables, charts and maps for the README (phase 3 outputs required).

Writes results/ (CSV + markdown tables) and results/figures/ (PNG).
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
from delim.maps import BLOC_COLORS, dissolve_plan, plot_winners, units  # noqa: E402
from delim.scoring import current_plan_units, plan_array, unit_votes, vote_context  # noqa: E402

RES = ROOT / "results"
FIG = RES / "figures"
P1, P2, P3 = OUTPUTS / "phase1_blind", OUTPUTS / "phase2_scored", OUTPUTS / "phase3_gerrymander"
TEXT, TEXT2 = "#191919", "#666666"
MAJ = {"s543": 272, "s824": 413}
TOTAL = {"s543": 543, "s824": 824}


def bloc_map():
    uv = unit_votes("2024")
    return uv[uv.kind == "comp"].drop_duplicates("name").set_index("name").bloc.to_dict()


def national_table():
    cb = bloc_map()
    rows = []
    cur = pd.read_csv(P2 / "seats_current_2024_map_2024.csv")
    cur["bloc"] = cur.comp.map(cb).fillna("OTHERS")
    c = cur.groupby("bloc").seats.sum()
    w = pd.read_csv(P2 / "winners_current_2024_map_2024.csv")
    rows.append(dict(scenario="s543", plan="actual 2024 map", round="-", NDA=c.get("NDA", 0),
                     BJP=int((w.nda_party == "BJP").sum()), INDIA=c.get("INDIA", 0), OTHERS=c.get("OTHERS", 0)))
    neu = pd.read_csv(P2 / "seats_neutral_2024.csv")
    g = pd.read_csv(P3 / "seats_gerrymander_2024.csv")
    g["bloc"] = np.where(g.comp == "BJP (credited)", "BJP", g.comp.map(cb).fillna("OTHERS"))
    for sc in ["s824", "s543"]:
        for rnd in ROUND_SEEDS:
            n = neu[(neu.scenario == sc) & (neu["round"] == rnd)].groupby("bloc").seats.sum()
            rows.append(dict(scenario=sc, plan="neutral map", round=rnd, NDA=n.get("NDA", 0), BJP=n.get("BJP", 0),
                             INDIA=n.get("INDIA", 0), OTHERS=n.get("OTHERS", 0)))
            e = pd.read_csv(P2 / f"ensemble_national_{sc}_r{rnd}_2024.csv")
            rows.append(dict(scenario=sc, plan="neutral ensemble (median of 1,000)", round=rnd,
                             NDA=float(e.NDA.median()), BJP=float(e.BJP.median()), INDIA=float(e.INDIA.median()),
                             OTHERS=float(e.OTHERS.median()), NDA_p05=float(e.NDA.quantile(.05)),
                             NDA_p95=float(e.NDA.quantile(.95)), NDA_min=int(e.NDA.min()), NDA_max=int(e.NDA.max())))
            for tag in ["best", "worst"]:
                x = g[(g.scenario == sc) & (g["round"] == rnd) & (g.plan == tag)].groupby("bloc").seats.sum()
                rows.append(dict(scenario=sc, plan=f"{tag}-case gerrymander for NDA", round=rnd, NDA=x.get("NDA", 0),
                                 BJP=x.get("BJP", 0), INDIA=x.get("INDIA", 0), OTHERS=x.get("OTHERS", 0)))
    return pd.DataFrame(rows)


def headline_chart(t, sc, out):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ens = pd.concat([pd.read_csv(P2 / f"ensemble_national_{sc}_r{r}_2024.csv") for r in ROUND_SEEDS])
    lo, hi = ens.NDA.min(), ens.NDA.max()
    vals, counts = np.unique(ens.NDA, return_counts=True)
    ax.bar(vals, counts / counts.max() * 0.8, bottom=1.6, width=0.8, color="#bdbdbd", edgecolor="none",
           label="Neutral ensemble (3 × 1,000 maps)")
    rows = [("worst-case gerrymander for NDA", 0.6, BLOC_COLORS["INDIA"]),
            ("neutral map", 1.1, "#555555"),
            ("best-case gerrymander for NDA", 0.1, BLOC_COLORS["NDA"])]
    allv = [lo, hi]
    for plan, y, col in rows:
        v = t[(t.scenario == sc) & (t.plan == plan)].NDA.astype(float).to_numpy()
        allv += list(v)
        ax.scatter(v, [y] * len(v), s=70, color=col, edgecolor="white", linewidth=2, zorder=3)
        ax.text(v.mean(), y + 0.2, f"{plan}: " + " / ".join(str(int(x)) for x in v), ha="center",
                fontsize=9, color=TEXT)
    a = t[(t.scenario == sc) & (t.plan == "actual 2024 map")]
    if len(a):
        v = float(a.NDA.iloc[0])
        allv.append(v)
        ax.axvline(v, color="#555555", lw=1, ls=":", zorder=1)
        ax.text(v, 2.55, f"actual 2024 map: {int(v)}", ha="center", fontsize=9, color=TEXT2)
    ax.axvline(MAJ[sc], color="#191919", lw=1.2, zorder=1)
    ax.text(MAJ[sc], -0.35, f"majority {MAJ[sc]}", ha="center", fontsize=9, color=TEXT)
    ax.text(lo, 2.5, f"neutral maps: {lo}–{hi}", fontsize=9, color=TEXT2)
    ax.set_xlim(min(allv) - 15, max(allv) + 15)
    ax.set_ylim(-0.6, 2.9)
    ax.set_yticks([])
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.set_xlabel(f"NDA seats out of {TOTAL[sc]} (same 2024 votes)", color=TEXT)
    ax.set_title(f"{TOTAL[sc]} seats: how far boundaries alone move the NDA's tally (3 independent rounds)",
                 loc="left", fontsize=12, color=TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)


def state_ranges(sc, out_csv, out_png):
    cb = bloc_map()
    g = pd.read_csv(P3 / "seats_gerrymander_2024.csv")
    g = g[(g.scenario == sc) & (g.comp == "NDA")]
    neu = pd.read_csv(P2 / "seats_neutral_2024.csv")
    neu = neu[(neu.scenario == sc) & (neu.bloc == "NDA")].groupby(["round", "code"]).seats.sum().reset_index()
    ens = pd.read_csv(P2 / "ensemble_by_state_2024.csv")
    ens = ens[(ens.scenario == sc) & (ens.bloc == "NDA")]
    rows = []
    for code, k in seats(sc).items():
        b = g[(g.code == code) & (g.plan == "best")].seats
        w = g[(g.code == code) & (g.plan == "worst")].seats
        rows.append(dict(code=code, seats=k, worst_min=w.min(), worst_rounds="/".join(map(str, w)),
                         neutral_rounds="/".join(map(str, neu[neu.code == code].seats)),
                         ensemble_median=float(ens[ens.code == code].p50.mean()),
                         best_max=b.max(), best_rounds="/".join(map(str, b)),
                         swing=int(b.max() - w.min())))
    df = pd.DataFrame(rows).sort_values("seats", ascending=False)
    df.to_csv(out_csv, index=False)
    d = df[df.seats >= 6].iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(d) + 1.2))
    y = np.arange(len(d))
    ax.hlines(y, d.worst_min / d.seats * 100, d.best_max / d.seats * 100, color="#cfcfcf", lw=6)
    ax.scatter(d.worst_min / d.seats * 100, y, color=BLOC_COLORS["INDIA"], s=40, zorder=3, label="worst case for NDA")
    ax.scatter(d.ensemble_median / d.seats * 100, y, color="#555555", s=30, marker="|", zorder=3, label="neutral median")
    ax.scatter(d.best_max / d.seats * 100, y, color=BLOC_COLORS["NDA"], s=40, zorder=3, label="best case for NDA")
    ax.set_yticks(y, [f"{c} ({k})" for c, k in zip(d.code, d.seats)], fontsize=8)
    ax.axvline(50, color="#999999", lw=0.8, ls=":")
    ax.set_xlabel("NDA share of the state's seats (%)", color=TEXT)
    ax.set_title(f"Range of NDA seat share by state, {TOTAL[sc]}-seat scenario", loc="left", fontsize=11, color=TEXT)
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_png, dpi=170)
    plt.close(fig)
    return df


def winners_map(sc, plan_csv, title, out, codes=None):
    cb = bloc_map()
    plan = pd.read_csv(plan_csv)
    rows = []
    for code, k in seats(sc).items():
        if codes and code not in codes:
            continue
        if not (plan.code == code).any():
            print("  (missing plan for", code, ")")
            continue
        ctx = vote_context(code, int(k))
        a = plan_array(ctx, plan[plan.code == code])
        s = ctx.seats(a)
        lab = plan[plan.code == code].set_index("uid").loc[ctx.nodes, "district"]
        orig = pd.factorize(lab)[1]
        for d, w in enumerate(s["winners"]):
            rows.append((code, int(orig[d]), cb.get(w, "OTHERS")))
    wb = pd.DataFrame(rows, columns=["code", "district", "bloc"])
    p = plan.merge(wb, on=["code", "district"])
    d = dissolve_plan(p[["uid", "code", "district", "bloc"]])
    counts = wb.bloc.value_counts().to_dict()
    plot_winners(d, "bloc", title, out, codes=codes, counts=counts,
                 subtitle="Same 2024 votes; only the boundaries differ.",
                 figsize=(11, 12) if not codes else (10, 8))


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    t = national_table()
    t.to_csv(RES / "national_results.csv", index=False)
    print(t.to_string())
    for sc in ["s824", "s543"]:
        headline_chart(t, sc, FIG / f"headline_{sc}.png")
        state_ranges(sc, RES / f"state_ranges_{sc}.csv", FIG / f"state_ranges_{sc}.png")
    for sc in ["s824", "s543"]:
        winners_map(sc, P1 / "plans" / f"neutral_{sc}_r1.csv", f"Neutral map, {TOTAL[sc]} seats (round 1)", FIG / f"map_neutral_{sc}_r1.png")
        winners_map(sc, P3 / "plans" / f"best_{sc}_r1.csv", f"Best case for NDA, {TOTAL[sc]} seats (round 1)", FIG / f"map_best_{sc}_r1.png")
        winners_map(sc, P3 / "plans" / f"worst_{sc}_r1.csv", f"Worst case for NDA, {TOTAL[sc]} seats (round 1)", FIG / f"map_worst_{sc}_r1.png")
    u = current_plan_units()
    cp = pd.DataFrame({"uid": u.uid, "code": u.code, "district": u.pc_no})
    cp.to_csv(RES / "_current_plan.csv", index=False)
    winners_map("s543", RES / "_current_plan.csv", "Actual 2024 result on the current map (543 seats)", FIG / "map_actual_2024.png")
    for tag, src in [("neutral map", P1 / "plans" / "neutral_s824_r1.csv"), ("best case for NDA", P3 / "plans" / "best_s824_r1.csv"),
                     ("worst case for NDA", P3 / "plans" / "worst_s824_r1.csv")]:
        short = tag.split()[0]
        winners_map("s824", src, f"Uttar Pradesh, 120 seats: {tag} (round 1)", FIG / f"map_UP_{short}_s824_r1.png", codes=["UP"])
        winners_map("s824", src, f"West Bengal, 63 seats: {tag} (round 1)", FIG / f"map_WB_{short}_s824_r1.png", codes=["WB"])
    (RES / "_current_plan.csv").unlink()


if __name__ == "__main__":
    main()
