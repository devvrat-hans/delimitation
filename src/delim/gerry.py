"""Seat counting and partisan optimisation (used only from phase 2 onwards).

A state's building blocks carry vote counts for a small set of "competitors":
the NDA (all NDA parties pooled, as they did not contest against each other),
INDIA-bloc parties pooled where they had a seat-sharing pact in that state, and
every other party separately. A constituency is won by the competitor with the
most votes. An NDA-won seat is credited to the NDA party with the most votes
inside it (this is how BJP seats are counted).
"""
import random

import networkx as nx
import numpy as np
from gerrychain import Graph, MarkovChain, Partition
from gerrychain.accept import always_accept
from gerrychain.proposals.tree_proposals import MetagraphError
from gerrychain.updaters import Tally, cut_edges

from .plans import StateContext


class VoteContext(StateContext):
    """StateContext whose graph nodes also carry competitor vote columns."""

    def __init__(self, code, k, V: np.ndarray, comp_names, nda_name="NDA",
                 N: np.ndarray = None, nda_parties=None, tol: float = None):
        super().__init__(code, k) if tol is None else super().__init__(code, k, tol)
        # V rows are aligned with self.nodes (sorted uids)
        self.V = np.asarray(V, dtype=float)
        self.comp = list(comp_names)
        self.C = len(self.comp)
        self.nda = self.comp.index(nda_name) if nda_name in self.comp else None
        self.N = None if N is None else np.asarray(N, dtype=float)
        self.nda_parties = list(nda_parties or [])
        for i, n in enumerate(self.nodes):
            for j in range(self.C):
                self.nxg.nodes[n][f"c{j}"] = float(self.V[i, j])
        self.graph = Graph.from_networkx(self.nxg)
        self._internal = None

    def partition(self, assign) -> Partition:
        up = {"population": Tally("pop", alias="population"), "cut_edges": cut_edges}
        for j in range(self.C):
            up[f"c{j}"] = Tally(f"c{j}", alias=f"c{j}")
        return Partition(self.graph, assign, updaters=up)

    # -- seat counting from arrays -------------------------------------------
    def totals(self, a) -> np.ndarray:
        T = np.zeros((self.k, self.C))
        for j in range(self.C):
            T[:, j] = np.bincount(a, weights=self.V[:, j], minlength=self.k)
        return T

    def seats(self, a) -> dict:
        T = self.totals(a)
        win = T.argmax(axis=1)
        out = {"winners": [self.comp[w] for w in win]}
        for j, c in enumerate(self.comp):
            out[c] = int((win == j).sum())
        if self.nda is not None and self.N is not None and len(self.nda_parties):
            NT = np.zeros((self.k, self.N.shape[1]))
            for j in range(self.N.shape[1]):
                NT[:, j] = np.bincount(a, weights=self.N[:, j], minlength=self.k)
            top = NT.argmax(axis=1)
            credit = {p: 0 for p in self.nda_parties}
            for d in np.where(win == self.nda)[0]:
                credit[self.nda_parties[top[d]]] += 1
            out["nda_credit"] = credit
            out["nda_seat_party"] = [self.nda_parties[top[d]] if win[d] == self.nda else None for d in range(self.k)]
        return out

    # -- fast objective from GerryChain tallies --------------------------------
    def tally_matrix(self, p) -> np.ndarray:
        cols = [p[f"c{j}"] for j in range(self.C)]
        return np.array([[c[d] for c in cols] for d in range(self.k)])

    def objective(self, p, direction: int, scale: float = 0.02) -> float:
        """direction=+1: maximise NDA seats; -1: minimise. Lexicographic:
        hard seat count first, then a smooth tie-breaker that rewards moving
        close races towards the desired side."""
        T = self.tally_matrix(p)
        nda = T[:, self.nda]
        other = np.delete(T, self.nda, axis=1).max(axis=1) if self.C > 1 else np.zeros(self.k)
        tot = T.sum(axis=1)
        margin = (nda - other) / np.maximum(tot, 1.0)
        if direction > 0:
            hard = (margin > 0).sum()
            soft = 1.0 / (1.0 + np.exp(-np.clip(margin / scale, -50, 50)))
        else:
            hard = (margin <= 0).sum()
            soft = 1.0 / (1.0 + np.exp(-np.clip(-margin / scale, -50, 50)))
        return float(hard + soft.sum() / (self.k + 1))


def optimise(ctx: VoteContext, init: Partition, direction: int, n_bursts: int, burst_len: int,
             rng: random.Random, max_cut_km: float, max_splits: int, log_every: int = 0):
    """Short-burst ReCom optimisation of the seat objective (Cannon et al. 2022),
    with an adaptive burst length: while no strictly better plan is found the
    bursts get longer (10 -> 100 steps, +10 per k stagnant bursts), which lets
    the walk escape local optima; the length resets after every improvement.
    The total step budget is fixed at n_bursts * burst_len.

    Same population/contiguity rules as every other plan, PLUS shape-plausibility
    bounds: the plan may be no less compact (boundary km) and split no more 2011
    districts than the least compact plan in that state's neutral ensemble."""
    best = init
    best_s = ctx.objective(init, direction)
    trace = [best_s]
    budget = n_bursts * burst_len
    used, stagnant, L, failures = 0, 0, burst_len, 0
    while used < budget:
        chain = MarkovChain(ctx.proposal(rng), ctx.constraints(init), always_accept, best,
                            total_steps=L + 1)
        first = True
        improved = False
        try:
            for p in chain:
                if first:
                    first = False
                    continue
                s = ctx.objective(p, direction)
                if s >= best_s:
                    a = ctx.arr(p)
                    if ctx.cut_km(a) <= max_cut_km and ctx.admin_splits(a) <= max_splits:
                        improved = improved or s > best_s + 1e-12
                        best, best_s = p, s
        except (RuntimeError, MetagraphError):
            # GerryChain could not split some district pair; end this burst and
            # restart from the best plan (the next burst draws different pairs)
            failures += 1
            if failures > 200:
                break
        used += L
        stagnant = 0 if improved else stagnant + 1
        L = min(10 * burst_len, burst_len * (1 + stagnant // max(ctx.k, 1)))
        trace.append(best_s)
        if log_every and len(trace) % log_every == 0:
            print(f"  [{ctx.code} dir={direction}] steps {used}/{budget} L={L} best={best_s:.4f}", flush=True)
    return best, ctx.arr(best), best_s, trace
