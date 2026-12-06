"""Small geometry helpers."""
import geopandas as gpd
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.ops import unary_union


def polygonal(geom):
    """Return only the polygonal part of a geometry (drops lines/points)."""
    if geom is None or geom.is_empty:
        return MultiPolygon()
    if isinstance(geom, (Polygon, MultiPolygon)):
        return geom
    if isinstance(geom, GeometryCollection) or hasattr(geom, "geoms"):
        polys = [polygonal(g) for g in geom.geoms]
        polys = [p for p in polys if not p.is_empty]
        return unary_union(polys) if polys else MultiPolygon()
    return MultiPolygon()


def clean(gs: gpd.GeoSeries) -> gpd.GeoSeries:
    return gs.make_valid().apply(polygonal).set_crs(gs.crs, allow_override=True)
