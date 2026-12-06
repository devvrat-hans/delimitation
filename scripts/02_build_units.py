"""Cut every assembly constituency into population-balanced building blocks.

Why: under the 824-seat bill a large state such as Uttar Pradesh gets 120 seats
but has only 403 current ACs (~3.4 per seat) - far too coarse to draw
constituencies within +/-10% of equal population. Each AC is therefore split by
recursive population bisection (alternating along its longer axis, cut where
cumulative 2011 population reaches the target share) into k pieces, where k is
chosen so a new 824-seat constituency is built from ~16 pieces.

Pieces nest inside ACs, so every current Lok Sabha seat (a union of ACs) is
still exactly representable. Output: data/processed/units.gpkg and a graph per
state (data/processed/graphs/<code>.json) with rook adjacency.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
import rasterio
import shapely
from exactextract import exact_extract
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import CRS_LL, CRS_M, PROCESSED, RAW, UNITS_PER_SEAT_824, states  # noqa: E402
from delim.geo import clean, polygonal  # noqa: E402

RASTER = RAW / "worldpop" / "ind_ppp_2011_1km_Aggregated.tif"
BIG = 1e8


def pixel_points():
    """All populated raster pixel centres, projected to metres."""
    with rasterio.open(RASTER) as r:
        a = r.read(1).astype(float)
        a[(a == r.nodata) | (a < 0)] = 0
        rows, cols = np.nonzero(a > 0)
        xs, ys = rasterio.transform.xy(r.transform, rows, cols)
    tr = Transformer.from_crs(CRS_LL, CRS_M, always_xy=True)
    X, Y = tr.transform(np.asarray(xs), np.asarray(ys))
    return np.asarray(X), np.asarray(Y), a[rows, cols]


def bisect(poly, x, y, w, k):
    """Recursive population bisection of `poly` into k pieces."""
    if k <= 1 or poly.is_empty:
        return [poly]
    k1 = k // 2
    frac = k1 / k
    minx, miny, maxx, maxy = poly.bounds
    axis = 0 if (maxx - minx) >= (maxy - miny) else 1
    coord = x if axis == 0 else y
    lo, hi = (minx, maxx) if axis == 0 else (miny, maxy)
    if w.sum() > 0 and len(w) >= 2:
        order = np.argsort(coord)
        cw = np.cumsum(w[order]) / w.sum()
        j = int(np.searchsorted(cw, frac))
        j = min(max(j, 0), len(order) - 1)
        c = coord[order][j]
        # keep the cut strictly inside the polygon extent
        c = min(max(c, lo + 1e-6 * (hi - lo) + 1), hi - 1)
    else:  # no population information: split by extent
        c = lo + frac * (hi - lo)
    if axis == 0:
        a_box, b_box = box(minx - 1, miny - 1, c, maxy + 1), box(c, miny - 1, maxx + 1, maxy + 1)
        m = x < c
    else:
        a_box, b_box = box(minx - 1, miny - 1, maxx + 1, c), box(minx - 1, c, maxx + 1, maxy + 1)
        m = y < c
    pa, pb = polygonal(poly.intersection(a_box)), polygonal(poly.intersection(b_box))
    if pa.is_empty or pb.is_empty:
        return [poly]
    return bisect(pa, x[m], y[m], w[m], k1) + bisect(pb, x[~m], y[~m], w[~m], k - k1)


def build_graph(u: gpd.GeoDataFrame) -> nx.Graph:
    """Rook-style adjacency tolerant to small sliver gaps between sources."""
    G = nx.Graph()
    for i, r in u.iterrows():
        G.add_node(int(r.uid), pop=float(r.pop2011), area=float(r.area_km2), dist=str(r.dist_id),
                   ac=f"{r.code}-{r.ac_no}", pc=int(r.pc_no), x=float(r.cx), y=float(r.cy))
    geoms = u.geometry.values
    buf = shapely.buffer(geoms, 40)
    tree = shapely.STRtree(buf)
    left, right = tree.query(buf, predicate="intersects")
    keep = left < right
    left, right = left[keep], right[keep]
    inter = shapely.intersection(buf[left], buf[right])
    shared_km = shapely.area(inter) / 80.0 / 1000.0  # overlap strip width ~80 m
    uids = u.uid.values
    for a, b, s in zip(left, right, shared_km):
        if s > 0.15:  # ignore point-touches (< ~150 m of contact)
            G.add_edge(int(uids[a]), int(uids[b]), shared_km=float(s))
    # connect islands / disconnected pieces to the nearest node of the main body
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    n_links = 0
    while len(comps) > 1:
        main = np.array(sorted(comps[0]))
        pts = np.array([[G.nodes[n]["x"], G.nodes[n]["y"]] for n in main])
        kd = cKDTree(pts)
        best = None
        for comp in comps[1:]:
            cn = np.array(sorted(comp))
            cp = np.array([[G.nodes[n]["x"], G.nodes[n]["y"]] for n in cn])
            d, j = kd.query(cp)
            i = int(np.argmin(d))
            if best is None or d[i] < best[0]:
                best = (d[i], int(cn[i]), int(main[j[i]]))
        G.add_edge(best[1], best[2], shared_km=0.5, artificial=True)
        n_links += 1
        comps = sorted(nx.connected_components(G), key=len, reverse=True)
    G.graph["artificial_links"] = n_links
    return G


def main():
    st = states().set_index("code")
    ac = gpd.read_file(PROCESSED / "ac_layer.gpkg")
    X, Y, W = pixel_points()
    pts_tree = shapely.STRtree(shapely.points(X, Y))

    rows = []
    for code, grp in ac.groupby("code"):
        ideal824 = st.at[code, "census2011_pop"] / st.at[code, "seats_bill2026"]
        target = ideal824 / UNITS_PER_SEAT_824
        for _, r in grp.iterrows():
            k = max(1, int(round(r.pop2011 / target)))
            geom = r.geometry
            idx = pts_tree.query(geom, predicate="contains")
            pieces = bisect(geom, X[idx], Y[idx], W[idx], k)
            for j, p in enumerate(pieces):
                rows.append({"code": code, "ac_no": int(r.ac_no), "pc_no": int(r.pc_no), "piece": j,
                             "ac_kind": r.kind, "geometry": p})
    u = gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS_M)
    u["geometry"] = clean(u.geometry)
    u = u[~u.geometry.is_empty].reset_index(drop=True)

    # exact population of each piece, rescaled so pieces sum to their AC total
    raw = exact_extract(str(RASTER), u.to_crs(CRS_LL), "sum", output="pandas")["sum"].fillna(0).to_numpy()
    u["pop_raw"] = raw
    key = u.code + "-" + u.ac_no.astype(str)
    ac_tot = (ac.code + "-" + ac.ac_no.astype(str)).to_frame("key").assign(pop=ac.pop2011.values).set_index("key")["pop"]
    piece_sum = u.groupby(key).pop_raw.transform("sum")
    n_pieces = u.groupby(key).pop_raw.transform("size")
    share = np.where(piece_sum > 0, u.pop_raw / piece_sum.replace(0, np.nan), 1.0 / n_pieces)
    u["pop2011"] = np.nan_to_num(share) * key.map(ac_tot).to_numpy()
    u["area_km2"] = u.area / 1e6
    rp = u.geometry.representative_point()
    u["cx"], u["cy"] = rp.x, rp.y

    # administrative district (Census 2011) of each piece, by representative point
    d = gpd.read_file(RAW / "census2011_districts" / "2011_Dist.shp").set_crs(CRS_LL, allow_override=True).to_crs(CRS_M)
    d["dist_id"] = d.censuscode.astype(str)
    pts = gpd.GeoDataFrame(geometry=rp, crs=CRS_M)
    j = gpd.sjoin(pts, d[["dist_id", "geometry"]], how="left", predicate="within")
    j = j[~j.index.duplicated()]
    miss = j.dist_id.isna()
    if miss.any():  # points falling in sliver gaps: nearest district
        near = gpd.sjoin_nearest(pts[miss], d[["dist_id", "geometry"]], how="left")
        near = near[~near.index.duplicated()]
        j.loc[miss, "dist_id"] = near.dist_id
    u["dist_id"] = j.dist_id.values

    u = u.sort_values(["code", "pc_no", "ac_no", "piece"]).reset_index(drop=True)
    u["uid"] = np.arange(len(u))
    u.to_file(PROCESSED / "units.gpkg", driver="GPKG")

    gdir = PROCESSED / "graphs"
    gdir.mkdir(exist_ok=True)
    report = []
    for code, grp in u.groupby("code"):
        G = build_graph(grp)
        with open(gdir / f"{code}.json", "w") as f:
            json.dump(nx.node_link_data(G, edges="edges"), f)
        report.append({"code": code, "units": G.number_of_nodes(), "edges": G.number_of_edges(),
                       "artificial_links": G.graph["artificial_links"],
                       "units_per_seat_543": round(G.number_of_nodes() / st.at[code, "seats_2024"], 1),
                       "units_per_seat_824": round(G.number_of_nodes() / st.at[code, "seats_bill2026"], 1),
                       "max_unit_share_of_ideal_824": round(grp.pop2011.max() / (st.at[code, "census2011_pop"] / st.at[code, "seats_bill2026"]), 3)})
    rep = pd.DataFrame(report)
    rep.to_csv(PROCESSED / "units_summary.csv", index=False)
    print(rep.to_string())
    print("total units", len(u), "pop", round(u.pop2011.sum()))


if __name__ == "__main__":
    main()
