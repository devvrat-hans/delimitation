"""Redistricting machinery built on GerryChain's ReCom proposal.

All plans in this project obey the same hard rules:
  * every constituency is contiguous (guaranteed by ReCom);
  * every constituency is within +/-POP_TOL of the state's ideal population.

Plans differ only in *which* valid plan is selected:
  neutral    -> minimise a vote-blind score (compactness, admin-district
                splits, population deviation)
  ensemble   -> unbiased random walk over valid plans (no objective)
  gerrymander-> maximise / minimise a seat objective (phase 3 only)
"""
import json
import random
from functools import partial
from pathlib import Path

import networkx as nx
import numpy as np
from gerrychain import Graph, MarkovChain, Partition
from gerrychain.accept import always_accept
from gerrychain.constraints import within_percent_of_ideal_population
from gerrychain.proposals import recom
from gerrychain.proposals.tree_proposals import epsilon_tree_bipartition
from gerrychain.tree import bipartition_tree, recursive_tree_part
from gerrychain.updaters import Tally, cut_edges

from .config import POP_TOL, PROCESSED

REGION_SURCHARGE = {"dist": 0.5}  # soft preference to keep 2011 districts whole


def load_nx(code: str) -> nx.Graph:
    with open(PROCESSED / "graphs" / f"{code}.json") as f:
        data = json.load(f)
    nxg = nx.node_link_graph(data, edges="edges")
    for n in nxg.nodes:
        nxg.nodes[n]["uid"] = n
    return nxg


def load_graph(code: str) -> Graph:
    return Graph.from_networkx(load_nx(code))


class StateContext:
    """Arrays + helpers for fast scoring of one state's plans."""

    def __init__(self, code: str, k: int, tol: float = POP_TOL):
        self.code, self.k = code, k
        self.tol = tol  # population tolerance (+/-); only widened if +/-10% is infeasible
        self.nxg = load_nx(code)
        self.graph = Graph.from_networkx(self.nxg)
        self.nodes = sorted(self.nxg.nodes)  # original unit ids (uid)
        self.pos = {n: i for i, n in enumerate(self.nodes)}
        self._internal = None  # partition-internal node id -> array position
        self.pop = np.array([self.nxg.nodes[n]["pop"] for n in self.nodes])
        self.ideal = self.pop.sum() / k
        dist = [self.nxg.nodes[n]["dist"] for n in self.nodes]
        _, self.dist_idx = np.unique(dist, return_inverse=True)
        self.n_dist = self.dist_idx.max() + 1
        e = list(self.nxg.edges)
        self.eu = np.array([self.pos[a] for a, b in e])
        self.ev = np.array([self.pos[b] for a, b in e])
        self.elen = np.array([self.nxg.edges[a, b].get("shared_km", 0.0) for a, b in e])
        # typical side length of one constituency (km), used to put splits
        # and boundary length on a common scale
        area = sum(self.nxg.nodes[n]["area"] for n in self.nodes)
        self.L0 = max(np.sqrt(area / k), 1.0)

    # -- plan <-> array ----------------------------------------------------
    def arr(self, partition) -> np.ndarray:
        """Assignment as an array aligned with self.nodes (sorted uids)."""
        if self._internal is None:
            fg = partition.graph
            self._internal = {i: self.pos[fg.node_data(i)["uid"]] for i in fg.nodes}
        m = self._internal
        a = np.empty(len(self.nodes), dtype=np.int32)
        for n, d in partition.assignment.items():
            a[m[n]] = d
        return a

    def assign_dict(self, a: np.ndarray) -> dict:
        """Array (aligned with self.nodes) -> {uid: district} for Partition()."""
        return {n: int(d) for n, d in zip(self.nodes, a)}

    # -- vote-blind metrics --------------------------------------------------
    def cut_km(self, a) -> float:
        return float(self.elen[a[self.eu] != a[self.ev]].sum())

    def admin_splits(self, a) -> int:
        pairs = np.unique(self.dist_idx.astype(np.int64) * 10_000 + a)
        return int(len(pairs) - self.n_dist)

    def pop_dev(self, a) -> np.ndarray:
        return np.bincount(a, weights=self.pop, minlength=self.k) / self.ideal - 1.0

    def neutral_score(self, a) -> float:
        """Lower is better. Every term is computed without any vote data."""
        dev = np.abs(self.pop_dev(a))
        return self.cut_km(a) / self.L0 + 1.0 * self.admin_splits(a) + 100.0 * dev.mean()

    # -- GerryChain plumbing -------------------------------------------------
    def initial_partition(self, rng: random.Random, eps: float = None) -> Partition:
        eps = self.tol * 0.9 if eps is None else eps
        if self.k == 1:
            assign = {n: 0 for n in self.nodes}
        else:
            assign = recursive_tree_part(self.graph, range(self.k), self.ideal, "pop", eps,
                                         node_repeats=5, rng=rng)
        return self.partition(assign)

    def robust_initial_partition(self, seed_fn, tols=(POP_TOL, 0.15, 0.20, 0.30, 0.50), attempts=6):
        """Random valid starting plan. Retries with fresh seeds; widens the
        population band only if +/-10% proves infeasible (e.g. island UTs whose
        indivisible islands cannot be balanced). Returns (partition, tol)."""
        last = None
        for tol in tols:
            self.tol = tol
            for i in range(attempts):
                try:
                    return self.initial_partition(random.Random(seed_fn(tol, i))), tol
                except Exception as e:  # noqa: BLE001 - GerryChain raises RuntimeError/BalanceError
                    last = e
        raise RuntimeError(f"{self.code}: no valid plan even at +/-{tols[-1]:.0%}: {last}")

    def partition(self, assign) -> Partition:
        return Partition(self.graph, assign, updaters={"population": Tally("pop", alias="population"),
                                                        "cut_edges": cut_edges})

    reselect = False  # robustness runs only: on a hard pair, try another pair instead of failing

    def proposal(self, rng: random.Random):
        kw = {}
        if self.reselect:
            kw["bipartition_tree_fn"] = partial(bipartition_tree, max_attempts=2000, allow_pair_reselection=True)
        return partial(recom, pop_col="pop", pop_target=self.ideal, epsilon=self.tol * 0.95,
                       node_repeats=2, region_surcharge=REGION_SURCHARGE, rng=rng, **kw)

    def constraints(self, init, extra=()):
        return [within_percent_of_ideal_population(init, self.tol), *extra]

    def rebalance(self, a0: np.ndarray, tol_new: float, rng: random.Random, max_steps: int = None):
        """Bring a plan inside a tighter population band (robustness check only).

        Vote-blind. Repeatedly picks a district outside +/-tol_new and redraws
        it together with one of its neighbours by a ReCom tree split within
        +/-0.95*tol_new (so both come out in band). If no neighbour pair can be
        split, one neighbour is first redrawn with one of its own neighbours.
        Districts already in band and away from the problem are kept as they
        were. Sets self.tol = tol_new and returns the plan array.
        """
        old = self.tol
        p = self.partition(self.assign_dict(a0))
        ideal = self.ideal
        bt = partial(bipartition_tree, max_attempts=2000, allow_pair_reselection=True,
                     region_surcharge=REGION_SURCHARGE)

        def nbrs(part, d):
            a = part.assignment
            return sorted({a[v] for u, v in part["cut_edges"] if a[u] == d}
                          | {a[u] for u, v in part["cut_edges"] if a[v] == d})

        def split(part, d, e):
            try:
                flips = epsilon_tree_bipartition(part.graph.subgraph(part.parts[d] | part.parts[e]), (d, e),
                                                 pop_target=ideal, pop_col="pop", epsilon=tol_new * 0.95,
                                                 bipartition_tree_fn=bt, rng=rng)
            except Exception:  # noqa: BLE001 - no balanced cut for this pair
                return None
            return part.flip(flips)

        self.tol = tol_new  # later proposals and constraints use the new band
        for _ in range(max_steps or 50 * self.k):
            bad = sorted(d for d, v in p["population"].items() if abs(v / ideal - 1) > tol_new)
            if not bad:
                return self.arr(p)
            d = rng.choice(bad)
            ns = nbrs(p, d)
            rng.shuffle(ns)
            q = next((r for r in (split(p, d, e) for e in ns) if r is not None), None)
            if q is None:  # reshape a neighbour first, then try again
                e = rng.choice(ns)
                f = [x for x in nbrs(p, e) if x != d]
                q = split(p, e, rng.choice(f)) if f else None
            p = q if q is not None else p
        self.tol = old
        raise RuntimeError(f"{self.code}: could not reach +/-{tol_new:.0%}")


def short_bursts(ctx: StateContext, init: Partition, score, n_bursts: int, burst_len: int,
                 rng: random.Random, constraints_extra=(), log_every: int = 0):
    """Cannon et al. (2022) short-burst optimisation: MAXIMISE score(array).

    Each burst is a short unbiased ReCom walk from the best plan so far; the
    best plan seen in the burst (ties -> latest) becomes the next start.
    """
    best_p, best_a = init, ctx.arr(init)
    best_s = score(best_a)
    trace = [best_s]
    m = ctx._internal  # built by the ctx.arr(init) call above
    for b in range(n_bursts):
        chain = MarkovChain(ctx.proposal(rng), ctx.constraints(init, constraints_extra), always_accept,
                            best_p, total_steps=burst_len + 1)
        cur, prev = best_a.copy(), None
        for p in chain:
            if prev is None:  # the chain yields its start state first
                prev = p
                continue
            if p is not prev:  # accepted move: apply only the changed nodes
                for n, d in p.flips.items():
                    cur[m[n]] = d
                prev = p
            s = score(cur)
            if s >= best_s:
                best_p, best_a, best_s = p, cur.copy(), s
        trace.append(best_s)
        if log_every and (b + 1) % log_every == 0:
            print(f"  [{ctx.code}] burst {b + 1}/{n_bursts} best={best_s:.4f}", flush=True)
    return best_p, best_a, best_s, trace


def random_walk(ctx: StateContext, init: Partition, steps: int, thin: int, rng: random.Random,
                constraints_extra=()):
    """Unbiased ReCom chain; returns sampled assignment arrays (n_samples x n_units)."""
    chain = MarkovChain(ctx.proposal(rng), ctx.constraints(init, constraints_extra), always_accept,
                        init, total_steps=steps + 1)
    out = []
    for i, p in enumerate(chain):
        if i > 0 and i % thin == 0:
            out.append(ctx.arr(p))
    return np.array(out, dtype=np.int16)


def canonical(a: np.ndarray) -> np.ndarray:
    """Relabel districts in order of first appearance (plan identity is label-free)."""
    _, first = np.unique(a, return_index=True)
    order = np.argsort(np.argsort(first))
    lut = np.empty(a.max() + 1, dtype=a.dtype)
    lut[np.unique(a)] = order
    return lut[a]
