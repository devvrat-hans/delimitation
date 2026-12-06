"""Parse assembly-segment results (ECI Statistical Report 34) and check them.

Usage: python scripts/05a_parse_ac_results.py [2024|2019]

Writes data/processed/ac_segment_votes_<year>.csv with
  code, pc_no, ac_no, candidate, party, evm, special
where `special` marks ECI's virtual segments for special polling stations
(e.g. J&K migrant voters, displaced voters in Manipur), which have votes but
no territory; their votes are later spread over the real ACs of the same PC.

Checks (2024): segment EVM votes summed per PC and party must equal the EVM
("General") votes in ECI Report 33; AC->PC numbering must match the AC layer.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, PROCESSED, RAW, REF  # noqa: E402
from delim.votes import STATE_ALIAS, load_pc_results  # noqa: E402

YEAR = sys.argv[1] if len(sys.argv) > 1 else "2024"


def state_code(name, names):
    s = str(name).strip().upper()
    s = s.split("-", 1)[-1].strip() if s[:3].strip("SU0123456789") == "" and "-" in s else s
    return STATE_ALIAS.get(s, names.get(s))


def main():
    st = pd.read_csv(REF / "states.csv")
    names = dict(zip(st.name.str.upper(), st.code))
    names.update({"ANDAMAN & NICOBAR ISLANDS": "AN", "JAMMU & KASHMIR": "JK", "NCT OF DELHI": "DL", "DELHI": "DL",
                  "DADRA & NAGAR HAVELI AND DAMAN & DIU": "DH", "ODISHA": "OD", "ORISSA": "OD"})
    if YEAR == "2024":
        df = pd.read_csv(RAW / "eci_2024_ac" / "assembly-segment-candidate-results.csv")
        df = df.rename(columns={"candidate_votes_evm": "evm", "is_special_polling_segment": "special"})
    else:
        df = pd.read_csv(RAW / "eci_2019_ac" / "assembly-segment-candidate-results.csv", encoding="utf-8-sig")
        df = df.rename(columns={"State-UT Code & Name": "state", "PC NO": "pc_no", "AC NO": "ac_no",
                                "CANDIDATE NAME": "candidate", "PARTY": "party", "VOTES SECURED EVM": "evm"})
        df["special"] = 0
        # 2019 is used only for the West Bengal replication (J&K and the
        # DNH/Daman & Diu UTs were organised differently in 2019)
        df = df[df.state.astype(str).str.upper().str.contains("WEST BENGAL")]
    df = df[pd.to_numeric(df.pc_no, errors="coerce").notna() & pd.to_numeric(df.ac_no, errors="coerce").notna()].copy()
    df["code"] = df.state.map(lambda s: state_code(s, names))
    bad = df[df.code.isna()].state.unique()
    if len(bad):
        raise ValueError(f"unmapped states: {bad}")
    df["pc_no"] = df.pc_no.astype(int)
    df["ac_no"] = df.ac_no.astype(int)
    df["evm"] = pd.to_numeric(df.evm, errors="coerce").fillna(0)
    df["party"] = df.party.astype(str).str.strip()
    df.loc[df.party.isin(["IND", "Independent"]), "party"] = "IND:" + df.candidate.astype(str).str.strip()
    df["candidate"] = df.candidate.astype(str).str.strip()
    out = df[["code", "pc_no", "ac_no", "candidate", "party", "evm", "special"]]
    out.to_csv(PROCESSED / f"ac_segment_votes_{YEAR}.csv", index=False)

    rep = {"rows": len(out), "states": out.code.nunique(), "pcs": out.groupby("code").pc_no.nunique().sum(),
           "segments": out.groupby(["code", "ac_no"]).ngroups, "special_segments": out[out.special == 1].groupby(["code", "ac_no"]).ngroups,
           "evm_total": int(out.evm.sum())}
    # AC -> PC numbering vs the AC layer
    ac = gpd.read_file(PROCESSED / "ac_layer.gpkg", ignore_geometry=True)
    lay = ac[ac.ac_no > 0].set_index(["code", "ac_no"]).pc_no.to_dict()
    seg = out[out.special == 0].drop_duplicates(["code", "ac_no"])
    pseudo = set(ac[ac.kind == "pseudo_ac_ut"].code)
    seg_chk = seg[~seg.code.isin(pseudo)]
    mism = [(r.code, r.ac_no, r.pc_no, lay.get((r.code, r.ac_no))) for r in seg_chk.itertuples()
            if (r.code, r.ac_no) in lay and lay[(r.code, r.ac_no)] != r.pc_no]
    missing = sorted({(r.code, r.ac_no) for r in seg_chk.itertuples() if (r.code, r.ac_no) not in lay})
    rep.update(ac_pc_mismatches=len(mism), segments_without_polygon=len(missing))
    if YEAR == "2024":
        pc = load_pc_results()
        a = out.groupby(["code", "pc_no", "party"]).evm.sum()
        b = pc[pc.party != "NOTA"].groupby(["code", "pc_no", "party"]).evm.sum()
        j = pd.concat([a.rename("seg"), b.rename("pc")], axis=1).fillna(0)
        j["diff"] = j.seg - j.pc
        big = j[j["diff"].abs() > 0]
        rep.update(party_pc_pairs=len(j), pairs_with_any_difference=len(big),
                   abs_vote_difference=int(big["diff"].abs().sum()))
        OUTPUTS.joinpath("phase2_scored").mkdir(parents=True, exist_ok=True)
        big.reset_index().to_csv(OUTPUTS / "phase2_scored" / "check_segment_vs_pc_2024.csv", index=False)
    pd.Series(rep).to_csv(OUTPUTS / "phase2_scored" / f"check_ac_parse_{YEAR}.csv")
    pd.DataFrame(mism, columns=["code", "ac_no", "pc_no_results", "pc_no_layer"]).to_csv(
        OUTPUTS / "phase2_scored" / f"check_ac_pc_mismatch_{YEAR}.csv", index=False)
    pd.DataFrame(missing, columns=["code", "ac_no"]).to_csv(
        OUTPUTS / "phase2_scored" / f"check_segments_without_polygon_{YEAR}.csv", index=False)
    print(rep)


if __name__ == "__main__":
    main()
