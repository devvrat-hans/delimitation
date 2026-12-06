"""PHASE 2: build votes per building block from election results.

Usage: python scripts/05_build_votes.py [MODE] [YEAR]
  MODE ac (default): assembly-segment EVM votes (ECI Report 34, parsed by
          05a_parse_ac_results.py) + PC-level postal votes (2024 only)
  MODE pc          : robustness variant - each PC's votes spread by population
                     over the PC (no within-PC variation)

Rules
* Votes of an AC are spread over its building blocks in proportion to 2011
  population (uniform within an AC).
* ACs with no polygon of their own (Ahmedabad, Surat, Indore city ACs) use the
  rule fixed in phase 1: the missing-AC block of the same PC if any, else the
  most populous AC polygon of that PC.
* ECI's virtual "special polling" segments (J&K migrant voters, Manipur
  displaced voters), UT seats without assemblies and postal ballots that cannot
  be placed are spread over the whole PC by population. Postal ballots are
  otherwise spread like each party's EVM votes across the PC's ACs.
* PC numbers come from the official results; 17 ACs whose boundary file carries
  a different PC number are corrected (data/processed/ac_pc_corrections_2024.csv).
* Surat 2024 (BJP unopposed, no poll): votes imputed from neighbouring Navsari's
  shares at Gujarat's average votes per person.
* Competitors under 3% statewide that won no seat in the state are pooled as
  "Minor", which does not compete for seats.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, PROCESSED  # noqa: E402
from delim.votes import competitor_groups, load_pc_results, pc_validation  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "ac"
YEAR = sys.argv[2] if len(sys.argv) > 2 else "2024"
TAG = YEAR + ("pc" if MODE == "pc" else "")
OUT2 = OUTPUTS / "phase2_scored"


def corrected_units():
    units = gpd.read_file(PROCESSED / "units.gpkg", ignore_geometry=True)
    corr = pd.read_csv(PROCESSED / "ac_pc_corrections_2024.csv")
    fix = {(r.code, r.ac_no): r.pc_no_results for r in corr.itertuples()}
    units["pc_no"] = [fix.get((c, a), p) for c, a, p in zip(units.code, units.ac_no, units.pc_no)]
    return units


def spread(df_votes, units, keycol):
    """Per-unit votes by 2011 population share within each key."""
    u = units[["uid", keycol, "pop2011"]].rename(columns={keycol: "key"})
    u["share"] = u.pop2011 / u.groupby("key").pop2011.transform("sum")
    m = u[["uid", "key", "share"]].merge(df_votes, on="key")
    m["votes"] = m.votes * m.share
    lost = set(df_votes.key) - set(u.key)
    return m.drop(columns=["share"]), lost


def surat_rows(pc, units):
    gj = pc[pc.code == "GJ"]
    nav = gj[gj.pc_no == 25]
    pop_other = units[(units.code == "GJ") & (units.pc_no != 24)].pop2011.sum()
    pop_surat = units[(units.code == "GJ") & (units.pc_no == 24)].pop2011.sum()
    f = gj.total.sum() / pop_other * pop_surat / nav.total.sum()
    s = nav.copy()
    s["votes"] = s.total * f
    s["pc_no"] = 24
    return s


def main():
    OUT2.mkdir(parents=True, exist_ok=True)
    units = corrected_units()
    ac_layer = gpd.read_file(PROCESSED / "ac_layer.gpkg", ignore_geometry=True)
    units["ackey"] = units.code + "-" + units.ac_no.astype(str)
    units["pckey"] = units.code + "-PC" + units.pc_no.astype(str)

    if YEAR == "2024":
        pc = load_pc_results()
    else:
        seg = pd.read_csv(PROCESSED / f"ac_segment_votes_{YEAR}.csv")
        pc = seg.groupby(["code", "pc_no", "candidate", "party"]).evm.sum().reset_index()
        pc["postal"] = 0.0
        pc["total"] = pc.evm
    groups = competitor_groups(pc)
    pc_validation(pc, groups).to_csv(OUT2 / f"actual_winners_{YEAR}.csv", index=False)

    pieces = []  # (DataFrame[key, code, party, votes], unit key column)
    if MODE == "ac":
        seg = pd.read_csv(PROCESSED / f"ac_segment_votes_{YEAR}.csv")
        have = set(zip(ac_layer.code, ac_layer.ac_no))
        blocks = ac_layer[ac_layer.kind == "missing_block"].set_index(["code", "pc_no"]).ac_no.to_dict()
        biggest = ac_layer[ac_layer.ac_no > 0].sort_values("pop2011").groupby(["code", "pc_no"]).ac_no.last().to_dict()
        pseudo = set(ac_layer[ac_layer.kind == "pseudo_ac_ut"].code)
        real = seg[(seg.special == 0) & (~seg.code.isin(pseudo))].copy()
        other = seg[(seg.special == 1) | (seg.code.isin(pseudo))].copy()

        def target(code, ac_no, pc_no):
            if (code, ac_no) in have:
                return ac_no
            return blocks.get((code, pc_no), biggest.get((code, pc_no), np.nan))
        real["poly_ac"] = [target(c, a, p) for c, a, p in zip(real.code, real.ac_no, real.pc_no)]
        real[real.poly_ac != real.ac_no][["code", "pc_no", "ac_no", "poly_ac"]].drop_duplicates().to_csv(
            OUT2 / f"ac_remapped_to_covering_polygon_{YEAR}.csv", index=False)
        real["key"] = real.code + "-" + real.poly_ac.astype(int).astype(str)
        pieces.append((real[["key", "code", "party", "evm"]].rename(columns={"evm": "votes"}), "ackey"))
        other["key"] = other.code + "-PC" + other.pc_no.astype(str)
        pieces.append((other[["key", "code", "party", "evm"]].rename(columns={"evm": "votes"}), "pckey"))
        if YEAR == "2024":
            post = pc[pc.postal > 0][["code", "pc_no", "party", "postal"]]
            evm_ac = real.groupby(["code", "pc_no", "key", "party"]).evm.sum().reset_index()
            evm_ac["w"] = evm_ac.evm / evm_ac.groupby(["code", "pc_no", "party"]).evm.transform("sum")
            p = evm_ac.merge(post, on=["code", "pc_no", "party"])
            p["votes"] = p.postal * p.w
            pieces.append((p[["key", "code", "party", "votes"]], "ackey"))
            placed = evm_ac[["code", "pc_no", "party"]].drop_duplicates()
            rest = post.merge(placed, how="left", on=["code", "pc_no", "party"], indicator=True)
            rest = rest[rest._merge == "left_only"]
            rest = rest.assign(key=rest.code + "-PC" + rest.pc_no.astype(str), votes=rest.postal)
            pieces.append((rest[["key", "code", "party", "votes"]], "pckey"))
    else:
        src = pc.assign(key=pc.code + "-PC" + pc.pc_no.astype(str), votes=pc.total)
        pieces.append((src[["key", "code", "party", "votes"]], "pckey"))
    if YEAR == "2024":
        s = surat_rows(pc, units)
        pieces.append((s.assign(key="GJ-PC24")[["key", "code", "party", "votes"]], "pckey"))

    # competitors and the "Minor" pool
    allv = pd.concat([p for p, _ in pieces])
    allv = allv[allv.party != "NOTA"]
    cmap = groups.set_index(["code", "party"]).comp.to_dict()
    bmap = groups.drop_duplicates(["code", "comp"]).set_index(["code", "comp"]).bloc.to_dict()
    allv["comp"] = [cmap.get((c, p), p) for c, p in zip(allv.code, allv.party)]
    winners = pc_validation(pc, groups)
    won = set(zip(winners.code, winners.comp.fillna(winners.party)))
    sh = allv.groupby(["code", "comp"]).votes.sum()
    sh = sh / sh.groupby(level=0).transform("sum")
    keep = {k for k, v in sh.items() if v >= 0.03 or k in won or k[1] == "NDA"}

    rows, lost_all = [], set()
    for df, keycol in pieces:
        df = df[df.party != "NOTA"].copy()
        df["comp"] = [cmap.get((c, p), p) for c, p in zip(df.code, df.party)]
        df.loc[[(c, k) not in keep for c, k in zip(df.code, df.comp)], "comp"] = "Minor"
        m, lost = spread(df, units, keycol)
        lost_all |= lost
        rows.append(m)
    m = pd.concat(rows, ignore_index=True)
    comp = m[m.comp != "Minor"].groupby(["uid", "code", "comp"]).votes.sum().reset_index()
    comp["bloc"] = [bmap.get((c, k), "OTHERS") for c, k in zip(comp.code, comp.comp)]
    ndap = m[m.comp == "NDA"].groupby(["uid", "code", "party"]).votes.sum().reset_index()
    out = pd.concat([comp.assign(kind="comp", name=comp.comp)[["uid", "code", "kind", "name", "bloc", "votes"]],
                     ndap.assign(kind="nda_party", name=ndap.party, bloc="NDA")[["uid", "code", "kind", "name", "bloc", "votes"]]],
                    ignore_index=True)
    out.to_parquet(PROCESSED / f"unit_votes_{TAG}.parquet", index=False)
    groups.to_csv(OUT2 / f"competitor_groups_{TAG}.csv", index=False)
    summary = dict(mode=MODE, year=YEAR, votes_in=round(allv.votes.sum()), votes_spread=round(m.votes.sum()),
                   votes_competing=round(out[out.kind == "comp"].votes.sum()),
                   keys_without_units=sorted(lost_all), units_with_votes=out.uid.nunique())
    pd.Series(summary).to_csv(OUT2 / f"unit_votes_summary_{TAG}.csv")
    print(summary)


if __name__ == "__main__":
    main()
