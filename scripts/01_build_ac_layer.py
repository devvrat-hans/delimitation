"""Build one clean layer of current (2024-election) assembly constituencies.

Inputs (geometry + population only; NO election results):
  * garudadev/indian_mlas AC boundaries (DataMeet lineage, J&K 2022 ACs)
  * ECI results-portal AC boundaries for Assam (post-2023 delimitation)
  * Sikkim 2024-reference ACs, Assam 2023 PCs, India 2024-reference PCs
    (india-geodata release electoral-boundaries-2026-11)
  * WorldPop 2011 1 km population grid, rescaled to Census 2011 state totals

UTs without a legislature (A&N, Chandigarh, DNH&DD, Lakshadweep, Ladakh) use
their Lok Sabha seat polygon as a single pseudo-AC.

Gaps between the AC layer and the 2024 PC polygons are filled: populated gaps
larger than ~half an AC become a "missing-AC block" of that PC (the source
lacks e.g. 20 Ahmedabad/Surat ACs); smaller slivers are merged into the
neighbouring AC.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from exactextract import exact_extract

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import CRS_LL, CRS_M, PROCESSED, RAW, states  # noqa: E402
from delim.geo import clean, polygonal  # noqa: E402

RASTER = RAW / "worldpop" / "ind_ppp_2011_1km_Aggregated.tif"

GARUDA_STATE = {
    "JAMMU & KASHMIR": "JK", "HIMACHAL PRADESH": "HP", "PUNJAB": "PB",
    "UTTARKHAND": "UK", "HARYANA": "HR", "DELHI": "DL", "RAJASTHAN": "RJ",
    "UTTAR PRADESH": "UP", "BIHAR": "BR", "SIKKIM": "SK",
    "ARUNACHAL PRADESH": "AR", "NAGALAND": "NL", "MANIPUR": "MN",
    "MIZORAM": "MZ", "TRIPURA": "TR", "MEGHALAYA": "ML", "ASSAM": "AS",
    "WEST BENGAL": "WB", "JHARKHAND": "JH", "ORISSA": "OD",
    "CHHATTISGARH": "CT", "MADHYA PRADESH": "MP", "GUJARAT": "GJ",
    "MAHARASHTRA": "MH", "ANDHRA PRADESH": "AP", "KARNATAKA": "KA",
    "GOA": "GA", "KERALA": "KL", "TAMIL NADU": "TN", "PUDUCHERRY": "PY",
    "TELANGANA": "TG",
}
PSEUDO_AC_UTS = ["AN", "CH", "DH", "LD", "LA"]


def raster_pop(gdf: gpd.GeoDataFrame) -> np.ndarray:
    ll = gdf.to_crs(CRS_LL)
    res = exact_extract(str(RASTER), ll, "sum", output="pandas")
    return np.nan_to_num(res["sum"].to_numpy(dtype=float))


def main():
    st = states()
    code_of_pc_src = dict(zip(st.pc_source_code, st.code))

    # --- PCs (2024 reference) -------------------------------------------
    pc = gpd.read_file(RAW / "indiageodata" / "india-pc-2024.geojson")
    pc = pc[pc.is_constituency.astype(bool)].copy()
    pc["code"] = pc.state_ut_code.map(code_of_pc_src)
    pc["pc_no"] = pc.ls_seat_code.astype(int)
    pc = pc[["code", "pc_no", "ls_seat_name", "geometry"]].to_crs(CRS_M)
    pc["geometry"] = clean(pc.geometry)
    assert pc.groupby("code").size().sum() == 543, len(pc)

    # --- base ACs ----------------------------------------------------------
    g = gpd.read_file(RAW / "garudadev_ac" / "india_asm.geojson")
    g["code"] = g.st_name.map(GARUDA_STATE)
    assert g.code.notna().all()
    g["ac_no"] = g.ac_no.astype(int)
    g["pc_no"] = g.pc_no.astype(int)
    g = g[(g.ac_no > 0) & (~g.code.isin(["AS", "SK"]))]
    g = g.to_crs(CRS_M)
    g["geometry"] = clean(g.geometry)
    g = g[~g.geometry.is_empty]
    base = g.dissolve(by=["code", "ac_no"], aggfunc={"ac_name": "first", "pc_no": "first"}).reset_index()
    base["source"] = "garudadev_indian_mlas"

    # Assam (post-2023 delimitation, ECI results portal geometry)
    a = gpd.read_file(RAW / "assam_ac_2023" / "assam.geojson").to_crs(CRS_M)
    a["geometry"] = clean(a.geometry)
    a = a.rename(columns={"AC_NO": "ac_no", "AC_NAME": "ac_name"})
    a["ac_no"] = a.ac_no.astype(int)
    a = a.dissolve(by="ac_no", aggfunc={"ac_name": "first"}).reset_index()
    apc = gpd.read_file(RAW / "indiageodata" / "assam-pc-2023.geojson").to_crs(CRS_M)
    apc["geometry"] = clean(apc.geometry)
    inter = gpd.overlay(a[["ac_no", "geometry"]], apc[["ls_seat_code", "geometry"]], how="intersection", keep_geom_type=True)
    inter["ar"] = inter.area
    best = inter.sort_values("ar").groupby("ac_no").tail(1).set_index("ac_no").ls_seat_code.astype(int)
    a["pc_no"] = a.ac_no.map(best)
    a["code"] = "AS"
    a["source"] = "eci_results_portal_2026_assam"

    # Sikkim 2024 reference (31 territorial ACs; the Sangha seat has no territory)
    s = gpd.read_file(RAW / "indiageodata" / "sikkim-ac-2024.geojson").to_crs(CRS_M)
    s = s[s.is_constituency.astype(bool)].copy()
    s["geometry"] = clean(s.geometry)
    s = s.rename(columns={"ac_num": "ac_no"})
    s["ac_no"] = s.ac_no.astype(int)
    s["pc_no"] = 1
    s["code"] = "SK"
    s["source"] = "india_geodata_sikkim_2024"

    # UTs without assemblies -> one pseudo-AC per Lok Sabha seat
    u = pc[pc.code.isin(PSEUDO_AC_UTS)].copy()
    u["ac_no"] = u.pc_no
    u["ac_name"] = u.ls_seat_name
    u["source"] = "india_geodata_pc_2024"

    cols = ["code", "ac_no", "ac_name", "pc_no", "source", "geometry"]
    ac = pd.concat([base[cols], a[cols], s[cols], u[cols]], ignore_index=True)
    ac = gpd.GeoDataFrame(ac, geometry="geometry", crs=CRS_M)
    ac["kind"] = np.where(ac.code.isin(PSEUDO_AC_UTS), "pseudo_ac_ut", "ac")

    # --- fill gaps against 2024 PC polygons ---------------------------------
    fill_rows, merge_parts = [], []
    for code, pcs in pc.groupby("code"):
        if code in PSEUDO_AC_UTS:
            continue
        acs_union = ac[ac.code == code].union_all()
        for _, p in pcs.iterrows():
            resid = p.geometry.difference(acs_union)
            if resid.is_empty:
                continue
            parts = gpd.GeoDataFrame(geometry=[resid], crs=CRS_M).explode(index_parts=False)
            parts = parts[parts.area > 1e6]  # >= 1 km2
            parts["geometry"] = clean(parts.geometry)
            if parts.empty:
                continue
            parts["pop"] = raster_pop(parts)
            parts = parts[parts["pop"] >= 2000]
            if parts.empty:
                continue
            ac_mean = ac[ac.code == code].shape[0]
            if parts["pop"].sum() > 150_000:
                # a populated hole: the source is missing whole ACs here
                geom = polygonal(parts.union_all())
                fill_rows.append({"code": code, "ac_no": -int(p.pc_no), "ac_name": f"missing-AC block of PC {p.pc_no}",
                                  "pc_no": int(p.pc_no), "source": "fill_from_pc_2024", "kind": "missing_block",
                                  "geometry": geom})
            else:
                for geom in parts.geometry:
                    merge_parts.append((code, int(p.pc_no), geom))
    if fill_rows:
        ac = pd.concat([ac, gpd.GeoDataFrame(fill_rows, crs=CRS_M)], ignore_index=True)

    # merge small populated slivers into the neighbouring AC with most contact
    ac = ac.reset_index(drop=True)
    extra = {i: [] for i in ac.index}
    sidx = ac.sindex
    for code, pcno, geom in merge_parts:
        cand = ac.iloc[sidx.query(geom.buffer(300), predicate="intersects")]
        cand = cand[cand.code == code]
        if cand.empty:
            continue
        contact = cand.geometry.intersection(geom.buffer(300)).area
        same_pc = (cand.pc_no == pcno).astype(float) * 1e12  # prefer same PC
        extra[(contact + same_pc).idxmax()].append(geom)
    for i, parts in extra.items():
        if parts:
            ac.at[i, "geometry"] = polygonal(gpd.GeoSeries([ac.at[i, "geometry"], *parts], crs=CRS_M).union_all())

    # --- population ---------------------------------------------------------
    ac["geometry"] = clean(ac.geometry)
    ac = ac[~ac.geometry.is_empty].reset_index(drop=True)
    ac["pop_raw"] = raster_pop(ac)
    scale = st.set_index("code").census2011_pop / ac.groupby("code").pop_raw.sum()
    ac["pop2011"] = ac.pop_raw * ac.code.map(scale)
    ac["area_km2"] = ac.area / 1e6

    PROCESSED.mkdir(parents=True, exist_ok=True)
    ac.to_file(PROCESSED / "ac_layer.gpkg", driver="GPKG")
    summ = ac.drop(columns="geometry").sort_values(["code", "pc_no", "ac_no"])
    summ.round({"pop_raw": 0, "pop2011": 0, "area_km2": 2}).to_csv(PROCESSED / "ac_layer_summary.csv", index=False)
    sc = pd.DataFrame({"raster_sum": ac.groupby("code").pop_raw.sum(), "census2011": st.set_index("code").census2011_pop, "scale": scale})
    sc.round(4).to_csv(PROCESSED / "state_population_scaling.csv")
    print(ac.groupby(["code", "kind"]).size().unstack(fill_value=0).to_string())
    print(sc.round(3).to_string())
    print("ACs:", len(ac), "missing blocks:", len(fill_rows), "slivers merged:", len(merge_parts))


if __name__ == "__main__":
    main()
