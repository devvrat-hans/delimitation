"""Static maps of plans (matplotlib + geopandas)."""
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import CRS_M, PROCESSED, RAW  # noqa: E402

NEUTRAL_PALETTE = ["#8dd3c7", "#ffffb3", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5"]

_UNITS = None


def units() -> gpd.GeoDataFrame:
    global _UNITS
    if _UNITS is None:
        u = gpd.read_file(PROCESSED / "units.gpkg")
        u["geometry"] = u.geometry.simplify(250)
        _UNITS = u
    return _UNITS


def dissolve_plan(plan: pd.DataFrame) -> gpd.GeoDataFrame:
    """plan: DataFrame(uid, code, district[, extra columns]) -> district polygons."""
    u = units()[["uid", "geometry"]].merge(plan, on="uid")
    u["key"] = u.code + "-" + u.district.astype(str)
    extra = [c for c in plan.columns if c not in ("uid", "code", "district")]
    agg = {c: "first" for c in ["code", "district", *extra]}
    d = u.dissolve(by="key", aggfunc=agg).reset_index()
    # close hairline gaps between building blocks from different sources (display only)
    d["geometry"] = d.buffer(300).buffer(-300)
    return d


def color_districts(d: gpd.GeoDataFrame) -> np.ndarray:
    """Greedy colouring so neighbouring districts get different colours."""
    sidx = d.sindex
    left, right = sidx.query(d.geometry.buffer(500), predicate="intersects")
    G = nx.Graph()
    G.add_nodes_from(range(len(d)))
    G.add_edges_from((a, b) for a, b in zip(left, right) if a < b)
    col = nx.greedy_color(G, strategy="largest_first")
    return np.array([NEUTRAL_PALETTE[col[i] % len(NEUTRAL_PALETTE)] for i in range(len(d))])


_STATES = None
_NOCON = None
NO_DATA = "#f0f0f0"  # light fill, hatched, for parts of India with no data to simulate
NO_DATA_LABEL = "Parts of J&K and Ladakh with no 2011 census data or electoral rolls (not simulated)"


def state_outlines() -> gpd.GeoDataFrame:
    global _STATES
    if _STATES is None:
        s = units()[["code", "geometry"]].copy()
        s["geometry"] = s.buffer(300)
        s = s.dissolve(by="code").reset_index()
        s["geometry"] = s.buffer(-300)
        _STATES = s
    return _STATES


def no_data_areas() -> gpd.GeoDataFrame:
    """Parts of India's official outline not covered by any building block (display only).

    The outline is the Census of India 2011 district map (via DataMeet), which
    shows the whole of Jammu & Kashmir and Ladakh. Two areas of it have no 2011
    census data or electoral rolls and so no building blocks: one in the north
    and west (marked "Data Not Available" in the census map) and one in the
    east of Ladakh. They are drawn so that national maps show the full outline
    of India. Cached in data/processed/india_no_data_areas.gpkg.
    """
    global _NOCON
    if _NOCON is not None:
        return _NOCON
    cache = PROCESSED / "india_no_data_areas.gpkg"
    if cache.exists():
        _NOCON = gpd.read_file(cache)
        return _NOCON
    d = gpd.read_file(RAW / "census2011_districts" / "2011_Dist.shp").to_crs(CRS_M)
    jk = d[d.ST_NM == "Jammu & Kashmir"].geometry.buffer(0).union_all()  # 2011 J&K = today's J&K + Ladakh
    u = units()
    cover = u[u.code.isin(["JK", "LA"])].geometry.union_all().buffer(2000)
    parts = gpd.GeoSeries([jk.difference(cover)], crs=CRS_M).explode(index_parts=False)
    parts = parts[parts.area > 1e9]  # drop slivers from boundary misalignment
    # tuck 2.5 km under neighbouring constituencies (drawn on top), keep the official outer edge
    geom = parts.buffer(2500).intersection(jk)
    _NOCON = gpd.GeoDataFrame({"area_km2": (parts.area / 1e6).round().to_numpy()}, geometry=geom.to_numpy(), crs=CRS_M)
    _NOCON.to_file(cache, driver="GPKG")
    return _NOCON


def outline_lines(codes=None) -> gpd.GeoSeries:
    """State boundaries to draw. On national maps, J&K and Ladakh are closed
    along India's official outline instead of along the edge of their
    constituencies."""
    so = state_outlines() if codes is None else state_outlines()[lambda s: s.code.isin(codes)]
    if codes is not None and not {"JK", "LA"} & set(codes):
        return so.boundary
    nc = no_data_areas().geometry.union_all()
    near = nc.buffer(3000)
    lines = [g.boundary.difference(near) if c in ("JK", "LA") else g.boundary for c, g in zip(so.code, so.geometry)]
    jkla = so[so.code.isin(["JK", "LA"])].geometry.union_all()
    lines.append(jkla.union(nc).boundary.difference(jkla.buffer(-500)))
    return gpd.GeoSeries(lines, crs=so.crs)


def plot_plan(d: gpd.GeoDataFrame, colors, title: str, out: Path, subtitle: str = "",
              legend: list = None, codes: list = None, figsize=(11, 12)):
    fig, ax = plt.subplots(figsize=figsize)
    dd = d if codes is None else d[d.code.isin(codes)]
    cc = np.asarray(colors) if codes is None else np.asarray(colors)[d.code.isin(codes).to_numpy()]
    full_outline = codes is None or bool({"JK", "LA"} & set(codes))
    if full_outline:
        with plt.rc_context({"hatch.linewidth": 0.4, "hatch.color": "#b0b0b0"}):
            no_data_areas().plot(ax=ax, facecolor=NO_DATA, edgecolor="#b0b0b0", hatch="////",
                                         linewidth=0)
    dd.plot(ax=ax, color=cc, edgecolor="#555555", linewidth=0.25)
    outline_lines(codes).plot(ax=ax, color="#111111", linewidth=0.7)
    ax.set_axis_off()
    ax.set_title(title, fontsize=14, loc="left", fontweight="bold")
    if subtitle:
        ax.text(0.0, 1.0, subtitle, transform=ax.transAxes, fontsize=9, va="bottom", color="#333333")
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=c, edgecolor="#555", label=l) for l, c in (legend or [])]
    if full_outline:
        handles.append(Patch(facecolor=NO_DATA, edgecolor="#b0b0b0", hatch="////", label=NO_DATA_LABEL))
    if handles:
        ax.legend(handles=handles, loc="lower left", fontsize=9, frameon=False)
    foot = ("Boundaries: simulated. Building blocks: assembly constituencies split by 2011 population. "
            + ("Outer boundary of India: Census of India 2011 district map (via DataMeet). " if full_outline else "")
            + "github.com/devvrat-hans/delimitation")
    fig.text(0.01, 0.01, foot, fontsize=7, color="#666666")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, bbox_inches="tight")
    plt.close(fig)


BLOC_COLORS = {"NDA": "#f47230", "INDIA": "#257de0", "OTHERS": "#9c9c9c"}  # validated (dataviz validator); grey = neutral "Others"


def plot_winners(d: gpd.GeoDataFrame, bloc_col: str, title: str, out: Path, subtitle: str = "",
                 codes: list = None, counts: dict = None, figsize=(11, 12)):
    """d must have a column with the winning bloc (NDA / INDIA / OTHERS)."""
    colors = d[bloc_col].map(BLOC_COLORS).fillna("#dddddd").to_numpy()
    legend = []
    for b, c in BLOC_COLORS.items():
        n = counts.get(b, 0) if counts else int((d[bloc_col] == b).sum())
        legend.append((f"{b} ({n})", c))
    plot_plan(d, colors, title, out, subtitle=subtitle, legend=legend, codes=codes, figsize=figsize)
