"""Load per-building-block votes and count seats for any plan."""
import numpy as np
import pandas as pd

from .config import PROCESSED
from .gerry import VoteContext

_CACHE = {}


def unit_votes(election: str = "2024") -> pd.DataFrame:
    """Long table: uid, code, kind ('comp' | 'nda_party'), name, votes."""
    if election not in _CACHE:
        _CACHE[election] = pd.read_parquet(PROCESSED / f"unit_votes_{election}.parquet")
    return _CACHE[election]


def vote_context(code: str, k: int, election: str = "2024", tol: float = None) -> VoteContext:
    uv = unit_votes(election)
    s = uv[uv.code == code]
    comp = s[s.kind == "comp"].pivot_table(index="uid", columns="name", values="votes", aggfunc="sum", fill_value=0)
    nda = s[s.kind == "nda_party"].pivot_table(index="uid", columns="name", values="votes", aggfunc="sum", fill_value=0)
    # align with the graph's node order (sorted uids)
    from .plans import load_nx
    nodes = sorted(load_nx(code).nodes)
    comp = comp.reindex(nodes, fill_value=0)
    if "NDA" not in comp.columns:  # e.g. a state where no NDA party stood
        comp["NDA"] = 0.0
    # order competitors: NDA first, then by statewide votes
    order = sorted(comp.columns, key=lambda c: (c != "NDA", -comp[c].sum()))
    comp = comp[order]
    if len(nda.columns):
        nda = nda.reindex(nodes, fill_value=0)
        nda = nda[sorted(nda.columns, key=lambda c: -nda[c].sum())]
        N, parties = nda.to_numpy(), list(nda.columns)
    else:
        N, parties = None, []
    return VoteContext(code, k, comp.to_numpy(), list(comp.columns), "NDA", N, parties, tol=tol)


def plan_array(ctx, plan: pd.DataFrame) -> np.ndarray:
    """plan: DataFrame(uid, district) for one state -> array aligned with ctx.nodes."""
    s = plan.set_index("uid").loc[ctx.nodes, "district"]
    return pd.factorize(s)[0].astype(np.int32)
