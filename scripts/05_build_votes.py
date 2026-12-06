"""PHASE 2: build votes per building block from 2024 results.

Usage: python scripts/05_build_votes.py [ac|pc]
  ac : assembly-segment EVM votes (data/processed/ac_segment_votes_2024.csv,
       columns code, pc_no, ac_no, party, candidate, evm) + PC-level postal votes
  pc : fallback - each PC's votes spread over its building blocks by population

Postal ballots (reported per PC) are spread over the PC's ACs in proportion to
each candidate's EVM votes there. Surat (BJP elected unopposed; no poll) gets
imputed votes: the vote shares of neighbouring Navsari PC at Gujarat's average
votes-per-person. Output: data/processed/unit_votes_2024.parquet (+ summary).
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import PROCESSED, OUTPUTS  # noqa: E402
from delim.votes import competitor_groups, load_pc_results, pc_validation  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "ac"
OUT2 = OUTPUTS / "phase2_scored"


def impute_surat(pc: pd.DataFrame, units: pd.DataFrame) -> pd.DataFrame:
    gj = pc[pc.code == "GJ"]
    surat_no = 24
    if (gj.pc_no == surat_no).any():
        return pc
    nav = gj[gj.pc_no == 25]  # Navsari
    gj_votes = gj.total.sum()
    gj_pop = units[(units.code == "GJ") & (units.pc_no != surat_no)].pop2011.sum()
    surat_pop = units[(units.code == "GJ") & (units.pc_no == surat_no)].pop2011.sum()
    target = gj_votes / gj_pop * surat_pop
    s = nav.copy()
    f = target / nav.total.sum()
    for c in ["evm", "postal", "total"]:
        s[c] = s[c] * f
    s["pc_no"] = surat_no
    s["candidate"] = "IMPUTED(" + s.candidate.astype(str) + ")"
    return pd.concat([pc, s], ignore_index=True)


def main():
    OUT2.mkdir(parents=True, exist_ok=True)
    units = gpd.read_file(PROCESSED / "units.gpkg", ignore_geometry=True)
    ac_layer = gpd.read_file(PROCESSED / "ac_layer.gpkg", ignore_geometry=True)
    pc = load_pc_results()
    groups = competitor_groups(pc)
    pc_validation(pc, groups).to_csv(OUT2 / "actual_2024_winners.csv", index=False)
    pc = impute_surat(pc, units)
    groups = competitor_groups(pc)  # recompute with Surat rows (same groups)

    if MODE == "ac":
        acv = pd.read_csv(PROCESSED / "ac_segment_votes_2024.csv")
        # map AC numbers with no polygon of their own to the covering polygon (rule fixed in phase 1)
        have = set(zip(ac_layer.code, ac_layer.ac_no))
        blocks = ac_layer[ac_layer.kind == "missing_block"].set_index(["code", "pc_no"]).ac_no.to_dict()
        biggest = ac_layer[ac_layer.ac_no > 0].sort_values("pop2011").groupby(["code", "pc_no"]).ac_no.last().to_dict()
        def target(r):
            if (r.code, r.ac_no) in have:
                return r.ac_no
            return blocks.get((r.code, r.pc_no), biggest.get((r.code, r.pc_no), np.nan))
        acv["poly_ac"] = acv.apply(target, axis=1)
        remap = acv[acv.poly_ac != acv.ac_no][["code", "pc_no", "ac_no", "poly_ac"]].drop_duplicates()
        remap.to_csv(OUT2 / "ac_remapped_to_covering_polygon.csv", index=False)
        # postal: spread each candidate's PC postal votes over ACs by its EVM votes
        acv = acv.merge(pc[["code", "pc_no", "candidate", "postal"]], on=["code", "pc_no", "candidate"], how="left")
        acv["postal"] = acv.postal.fillna(0)
        cand_evm = acv.groupby(["code", "pc_no", "candidate"]).evm.transform("sum")
        acv["votes"] = acv.evm + np.where(cand_evm > 0, acv.postal * acv.evm / cand_evm.replace(0, np.nan), 0)
        acv["key"] = acv.code + "-" + acv.poly_ac.astype(int).astype(str)
        units["key"] = units.code + "-" + units.ac_no.astype(str)
        # Surat has no poll: use imputed PC-level rows spread by population
        surat = pc[(pc.code == "GJ") & (pc.pc_no == 24)].copy()
        base = acv[["key", "code", "party", "votes"]]
    else:
        surat = None
        base = None

    if MODE == "pc" or surat is not None:
        # PC-level spreading (all PCs in pc mode; only imputed Surat in ac mode)
        src = pc if MODE == "pc" else surat
        src = src.assign(key=src.code + "-PC" + src.pc_no.astype(str), votes=src.total)[["key", "code", "party", "votes"]]
        units["pckey"] = units.code + "-PC" + units.pc_no.astype(str)
        if MODE == "pc":
            units["key"] = units.pckey
            base = src
        else:
            sur_units = units.pc_no.eq(24) & units.code.eq("GJ")
            units.loc[sur_units, "key"] = units.loc[sur_units, "pckey"]
            base = pd.concat([base[~base.key.isin(units.loc[sur_units].code + "-" + units.loc[sur_units].ac_no.astype(str))],
                              src], ignore_index=True)

    base = base[base.party != "NOTA"].merge(groups, on=["code", "party"], how="left")
    base["comp"] = base.comp.fillna(base.party)
    base["bloc"] = base.bloc.fillna("OTHERS")
    # Competitors that cannot plausibly win a seat (statewide share < 3% and no
    # 2024 seat won in the state) are merged into one "Minor" competitor. This
    # changes no outcome but keeps the optimiser fast (UP alone had 428).
    winners = pc_validation(pc, groups)
    won = set(zip(winners.code, winners.comp.fillna(winners.party)))
    sh = base.groupby(["code", "comp"]).votes.sum()
    sh = sh / sh.groupby(level=0).transform("sum")
    keep = {(c, k) for (c, k), v in sh.items() if v >= 0.03 or (c, k) in won or k == "NDA"}
    minor = ~pd.Series([(c, k) in keep for c, k in zip(base.code, base.comp)], index=base.index)
    base.loc[minor, "comp"] = "Minor"
    base.loc[minor, "bloc"] = "OTHERS"
    comp = base.groupby(["key", "code", "comp", "bloc"]).votes.sum().reset_index()
    ndap = base[base.bloc.eq("NDA") & base.comp.eq("NDA")].groupby(["key", "code", "party"]).votes.sum().reset_index()

    # spread each key's votes over its building blocks by 2011 population
    units["share"] = units.pop2011 / units.groupby("key").pop2011.transform("sum")
    u = units[["uid", "code", "key", "share"]]
    c = u.merge(comp.drop(columns="code"), on="key")
    c["votes"] = c.votes * c.share
    n = u.merge(ndap.drop(columns="code"), on="key")
    n["votes"] = n.votes * n.share
    out = pd.concat([
        c.assign(kind="comp", name=c.comp)[["uid", "code", "kind", "name", "bloc", "votes"]],
        n.assign(kind="nda_party", name=n.party, bloc="NDA")[["uid", "code", "kind", "name", "bloc", "votes"]],
    ], ignore_index=True)
    missing_keys = sorted(set(comp.key) - set(units.key))
    if missing_keys:
        print("WARNING: vote keys with no building blocks:", missing_keys[:20], len(missing_keys))
    out.to_parquet(PROCESSED / "unit_votes_2024.parquet", index=False)
    tot_in = base.votes.sum()
    tot_out = out[out.kind == "comp"].votes.sum()
    summary = dict(mode=MODE, votes_in=round(tot_in), votes_assigned=round(tot_out),
                   share_assigned=tot_out / tot_in, units_with_votes=out.uid.nunique())
    pd.Series(summary).to_csv(OUT2 / "unit_votes_summary.csv")
    groups.to_csv(OUT2 / "competitor_groups_2024.csv", index=False)
    print(summary)


if __name__ == "__main__":
    main()
