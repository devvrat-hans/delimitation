"""Data files for the project website (site/data/).

  india.json          TopoJSON: state outlines, the parts of J&K and Ladakh with
                      no census data (drawn so maps show India's full outline)
  map_<key>.json      TopoJSON: constituencies of one plan, with per-seat results
  results.json        national and state results, ensembles, case studies,
                      West Bengal replication, robustness (if available)

Only files already produced by the pipeline are read; nothing is recomputed
except per-seat vote shares for display.
Usage: python scripts/13_site_data.py [--results-only]
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import topojson as tp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delim.config import OUTPUTS, REF, ROOT, ROUND_SEEDS, seats  # noqa: E402
from delim.maps import dissolve_plan, no_data_areas, state_outlines  # noqa: E402
from delim.scoring import current_plan_units, unit_votes, vote_context  # noqa: E402

OUT = ROOT / "site" / "data"
P1, P2, P3 = OUTPUTS / "phase1_blind", OUTPUTS / "phase2_scored", OUTPUTS / "phase3_gerrymander"
RES = ROOT / "results"
BLOC_CODE = {"NDA": "N", "INDIA": "I", "OTHERS": "O"}


def topo(gdf, tol=0.004, q=1e5):
    return json.loads(tp.Topology(gdf, prequantize=q, toposimplify=tol, topology=True).to_json())


def pretty(comp):
    """Competitor label for display: 'INDIA:SP+INC+AITC' -> 'INDIA (SP+INC+AITC)'."""
    if comp.startswith("IND:"):
        return comp[4:].title() + " (Independent)"
    if ":" in comp:
        bloc, rest = comp.split(":", 1)
        return f"{bloc.replace('-sep', '')} ({rest})"
    return comp


def bloc_map():
    uv = unit_votes("2024")
    return uv[uv.kind == "comp"].drop_duplicates("name").set_index("name").bloc.to_dict()


def write(name, obj):
    s = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
    (OUT / name).write_text(s)
    print(f"{name}: {len(s) / 1e6:.2f} MB")


def india():
    """State outlines, the no-data areas of J&K and Ladakh, and India's outer
    outline, in one topology. The site draws the no-data areas over the state
    outlines, so (as on the static maps) J&K and Ladakh close along India's
    official outline rather than along the edge of their constituencies."""
    from shapely.geometry import MultiPolygon, Polygon

    def clean(g, code):  # drop holes and specks (keep the small islands of LD and A&N)
        keep = [Polygon(p.exterior) for p in getattr(g, "geoms", [g])
                if p.area > (2e4 if code in ("LD", "AN") else 2e6)]
        return MultiPolygon(keep) if len(keep) > 1 else keep[0]

    st = pd.read_csv(REF / "states.csv")
    so = state_outlines().merge(st[["code", "name", "seats_2024", "seats_bill2026"]], on="code")
    so = so.rename(columns={"seats_2024": "s543", "seats_bill2026": "s824"})[["code", "name", "s543", "s824", "geometry"]]
    so["geometry"] = [clean(g, c) for g, c in zip(so.geometry, so.code)]
    nd = no_data_areas()[["geometry"]].assign(code="NODATA")
    whole = pd.concat([so.geometry, nd.geometry]).buffer(2000).union_all().buffer(-2000)
    outline = gpd.GeoDataFrame({"kind": ["outline"]}, crs=so.crs, geometry=[MultiPolygon(
        [Polygon(g.exterior) for g in getattr(whole, "geoms", [whole]) if g.area > 2e4])])
    layers = [gpd.GeoDataFrame(x).to_crs(4326) for x in (so, nd, outline)]
    t = tp.Topology(layers, object_name=["states", "nodata", "outline"],
                    prequantize=1e5, toposimplify=0.004, topology=True)
    write("india.json", json.loads(t.to_json()))


def plan_map(key, plan, cb):
    """plan: DataFrame(uid, code, district)."""
    d = dissolve_plan(plan[["uid", "code", "district"]])[["code", "district", "geometry"]]
    props = {}
    for code, k in plan.groupby("code").district.nunique().items():
        ctx = vote_context(code, int(k), "2024")
        s = plan[plan.code == code].set_index("uid").loc[ctx.nodes, "district"]
        a, uniq = pd.factorize(s)
        a = a.astype(np.int32)
        T = ctx.totals(a)
        res = ctx.seats(a)
        pop = np.bincount(a, weights=ctx.pop, minlength=ctx.k)
        for i, dist in enumerate(uniq):
            tot = max(T[i].sum(), 1.0)
            order = np.argsort(-T[i])
            w, r = order[0], (order[1] if ctx.C > 1 else order[0])
            nda_share = T[i, ctx.nda] / tot if ctx.nda is not None else 0.0
            props[(code, dist)] = dict(
                w=BLOC_CODE.get(cb.get(ctx.comp[w], "OTHERS"), "O"),
                p=pretty(ctx.comp[w]),
                b=(res.get("nda_seat_party") or [None] * ctx.k)[i] or "",
                n=round(100 * nda_share, 1),
                r=pretty(ctx.comp[r]),
                m=round(100 * (T[i, w] - T[i, r]) / tot, 1),
                pop=int(round(pop[i])),
                dev=round(100 * (pop[i] / ctx.ideal - 1), 1))
    keys = list(zip(d.code, d.district))
    for col in ["w", "p", "b", "n", "r", "m", "pop", "dev"]:
        d[col] = [props[k][col] for k in keys]
    d = d.to_crs(4326)
    write(f"map_{key}.json", topo(d))


def results():
    st = pd.read_csv(REF / "states.csv")
    nat = pd.read_csv(RES / "national_results.csv")
    out = {"states": st[["code", "name", "seats_2024", "seats_bill2026", "census2011_pop"]].to_dict("records"),
           "national": json.loads(nat.to_json(orient="records"))}
    out["ensembles"] = {}
    for sc in ("s824", "s543"):
        e = pd.concat([pd.read_csv(P2 / f"ensemble_national_{sc}_r{r}_2024.csv") for r in ROUND_SEEDS])
        out["ensembles"][sc] = {"NDA": e.NDA.value_counts().sort_index().to_dict(),
                                "BJP": e.BJP.value_counts().sort_index().to_dict(), "n": int(len(e))}
    out["state_ranges"] = {sc: json.loads(pd.read_csv(RES / f"state_ranges_{sc}.csv").to_json(orient="records"))
                           for sc in ("s824", "s543")}
    out["wb"] = json.loads(pd.read_csv(RES / "replication_west_bengal.csv").to_json(orient="records"))
    cs = pd.read_csv(OUTPUTS / "case_studies" / "outlier_test_actual_maps_2024.csv")
    out["case_studies"] = json.loads(cs.to_json(orient="records"))
    rb = RES / "robustness_s824.csv"
    out["robustness"] = json.loads(pd.read_csv(rb).to_json(orient="records")) if rb.exists() else []
    out["votes"] = {"NDA": 44.24, "INDIA": 41.83, "BJP": 36.93, "basis": "valid votes excluding NOTA, ECI Report 33"}
    write("results.json", out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if "--results-only" in sys.argv:
        return results()
    cb = bloc_map()
    india()
    cp = current_plan_units()[["uid", "code", "pc_no"]].rename(columns={"pc_no": "district"})
    plan_map("actual_s543", cp, cb)
    for sc in ("s824", "s543"):
        plan_map(f"neutral_{sc}", pd.read_csv(P1 / "plans" / f"neutral_{sc}_r1.csv"), cb)
        for tag in ("best", "worst"):
            plan_map(f"{tag}_{sc}", pd.read_csv(P3 / "plans" / f"{tag}_{sc}_r1.csv"), cb)
    results()


if __name__ == "__main__":
    main()
