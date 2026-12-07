"""Static maps of plans (matplotlib + geopandas)."""
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import CRS_M, PROCESSED  # noqa: E402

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


def state_outlines() -> gpd.GeoDataFrame:
    global _STATES
    if _STATES is None:
        s = units()[["code", "geometry"]].copy()
        s["geometry"] = s.buffer(300)
        s = s.dissolve(by="code").reset_index()
        s["geometry"] = s.buffer(-300)
        _STATES = s
    return _STATES


def plot_plan(d: gpd.GeoDataFrame, colors, title: str, out: Path, subtitle: str = "",
              legend: list = None, codes: list = None, figsize=(11, 12)):
    fig, ax = plt.subplots(figsize=figsize)
    dd = d if codes is None else d[d.code.isin(codes)]
    cc = np.asarray(colors) if codes is None else np.asarray(colors)[d.code.isin(codes).to_numpy()]
    dd.plot(ax=ax, color=cc, edgecolor="#555555", linewidth=0.25)
    so = state_outlines() if codes is None else state_outlines()[lambda s: s.code.isin(codes)]
    so.boundary.plot(ax=ax, color="#111111", linewidth=0.7)
    ax.set_axis_off()
    ax.set_title(title, fontsize=14, loc="left", fontweight="bold")
    if subtitle:
        ax.text(0.0, 1.0, subtitle, transform=ax.transAxes, fontsize=9, va="bottom", color="#333333")
    if legend:
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(facecolor=c, edgecolor="#555", label=l) for l, c in legend],
                  loc="lower left", fontsize=9, frameon=False)
    fig.text(0.01, 0.01, "Boundaries: simulated. Building blocks: assembly constituencies split by 2011 population. "
             "github.com/devvrat-hans/delimitation", fontsize=7, color="#666666")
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
