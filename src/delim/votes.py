"""2024 election results -> votes per building block (phase 2 onwards).

Steps
1. Official PC-level results (ECI via data.gov.in): EVM ("General") and postal
   votes per candidate. Used for postal votes, for validation and as fallback.
2. Assembly-segment results (EVM votes per candidate per AC), if available.
3. Competitors per state: parties of the same alliance are pooled only where
   they did not stand against each other (greedy grouping by statewide votes;
   Kerala's UDF/LDF split is set explicitly).
4. Each AC's votes are spread over its building blocks in proportion to 2011
   population (votes assumed uniform within an AC).
"""
import re

import geopandas as gpd
import numpy as np
import pandas as pd

from .config import PROCESSED, RAW, REF

STATE_ALIAS = {"ANDAMAN & NICOBAR ISLANDS": "AN", "DADRA & NAGAR HAVELI AND DAMAN & DIU": "DH",
               "NCT OF DELHI": "DL", "JAMMU AND KASHMIR": "JK"}
PC_ALIAS = {  # results-file spelling -> geometry spelling (normalised keys)
    "AN|ANDAMANANDNICOBARISLANDS": "AN|ANDAMANANDNICOBAR", "AP|ANANTHAPUR": "AP|ANANTAPUR",
    "AP|KURNOOLU": "AP|KURNOOL", "AP|NARSARAOPET": "AP|NARASARAOPET", "AP|THIRUPATHI": "AP|TIRUPATI",
    "AS|GUWAHATI": "AS|GAUHATI", "BR|PATLIPUTRA": "BR|PATALIPUTRA", "DH|DADARANDNAGARHAVELI": "DH|DADRAANDNAGARHAVELI",
    "MH|HATKANANGALE": "MH|HATKANANGLE", "PY|PUDUCHERRY": "PY|PONDICHERRY", "UK|HARIDWAR": "UK|HARDWAR",
    "UP|BAHARAICH": "UP|BAHRAICH",
}


def norm(s) -> str:
    s = str(s).upper().replace("&", "AND")
    s = re.sub(r"\(S[CT]\)", "", s)
    s = re.sub(r"\bEX\b.*$", "", s.replace("(EX", " EX ").replace("EX-", " EX "))
    return re.sub(r"[^A-Z]", "", s)


def pc_lookup() -> pd.DataFrame:
    pc = gpd.read_file(RAW / "indiageodata" / "india-pc-2024.geojson", ignore_geometry=True)
    pc = pc[pc.is_constituency.astype(bool)].copy()
    st = pd.read_csv(REF / "states.csv")
    pc["code"] = pc.state_ut_code.map(dict(zip(st.pc_source_code, st.code)))
    pc["pc_no"] = pc.ls_seat_code.astype(int)
    pc["key"] = pc.code + "|" + pc.ls_seat_name.map(norm)
    return pc[["code", "pc_no", "ls_seat_name", "key"]]


def load_pc_results() -> pd.DataFrame:
    df = pd.read_csv(RAW / "eci_2024_pc" / "33-Constituency-Wise-Detailed-Result.csv", encoding="utf-8-sig")
    df.columns = [c.replace("\n", " ").strip() for c in df.columns]
    df = df[df["PC Name"].notna() & df["Party Name"].notna()].copy()
    st = pd.read_csv(REF / "states.csv")
    names = dict(zip(st.name.str.upper(), st.code))
    df["code"] = df["State Name"].str.upper().map(lambda s: STATE_ALIAS.get(s, names.get(s)))
    key = df.code + "|" + df["PC Name"].map(norm)
    df["key"] = key.map(lambda k: PC_ALIAS.get(k, k))
    lk = pc_lookup()
    df = df.merge(lk[["key", "pc_no"]], on="key", how="left")
    if df.pc_no.isna().any():
        raise ValueError(f"unmatched PCs: {sorted(df[df.pc_no.isna()].key.unique())}")
    for c in ["General", "Postal", "Total"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    df = df.rename(columns={"Party Name": "party", "Candidate Name": "candidate", "General": "evm",
                            "Postal": "postal", "Total": "total"})
    df["pc_no"] = df.pc_no.astype(int)
    # independents and other un-allied parties stay separate per candidate
    df.loc[df.party == "IND", "party"] = "IND:" + df.candidate.astype(str)
    return df[["code", "pc_no", "candidate", "party", "evm", "postal", "total"]]


def competitor_groups(pc: pd.DataFrame) -> pd.DataFrame:
    """Return DataFrame(code, party, comp, bloc).

    Within a state, parties of the same alliance are pooled greedily (largest
    statewide vote first) unless they contested the same PC as each other.
    """
    al = pd.read_csv(REF / "alliances_2024.csv").set_index("party").alliance.to_dict()
    ov = pd.read_csv(REF / "alliance_state_overrides_2024.csv")
    ovd = {(r.state_code, r.party): r.group for r in ov.itertuples()}
    rows = []
    for code, g in pc[pc.party != "NOTA"].groupby("code"):
        votes = g.groupby("party").total.sum().sort_values(ascending=False)
        seats_of = g.groupby("party").pc_no.apply(set).to_dict()
        groups = {}  # (alliance, idx) -> list of parties
        for party in votes.index:
            a = al.get(party, "OTHER")
            if a == "OTHER":
                rows.append((code, party, party, "OTHERS"))
                continue
            if (code, party) in ovd:
                gname = ovd[(code, party)]
                rows.append((code, party, gname, "NDA" if a == "NDA" else "INDIA"))
                continue
            placed = False
            for (aa, i), members in groups.items():
                if aa != a:
                    continue
                if all(not (seats_of[party] & seats_of[m]) for m in members):
                    members.append(party)
                    placed = True
                    break
            if not placed:
                groups[(a, len([1 for (aa, _) in groups if aa == a]))] = [party]
        for (a, i), members in groups.items():
            if a == "NDA":
                name = "NDA" if i == 0 else f"NDA-sep:{members[0]}"
                bloc = "NDA"
            elif a == "INDIA":
                n_groups = len([1 for (aa, _) in groups if aa == "INDIA"])
                name = "INDIA" if n_groups == 1 else "INDIA:" + "+".join(members[:3])
                bloc = "INDIA"
            else:
                name, bloc = "ADMK+", "OTHERS"
            for m in members:
                rows.append((code, m, name, bloc))
    return pd.DataFrame(rows, columns=["code", "party", "comp", "bloc"])


def pc_validation(pc: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Actual 2024 winner per PC (by candidate total incl. postal) and its competitor."""
    w = pc[pc.party != "NOTA"].sort_values("total").groupby(["code", "pc_no"]).tail(1)
    w = w.merge(groups, on=["code", "party"], how="left")
    return w[["code", "pc_no", "candidate", "party", "comp", "bloc", "total"]]
