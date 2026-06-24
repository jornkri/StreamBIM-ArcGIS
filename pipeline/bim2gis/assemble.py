"""Orkestrering: bygg records fra kilde-elementer og skriv ut resultatet.

Rein logikk — tar callbacks for geometri- og attributt-uttrekk, så den kan testes
uten ifcopenshell. IFC-bindingen (ifc_source.py) leverer disse callbackene.
"""

from __future__ import annotations

import geopandas as gpd

from . import georef, schema


def build_records(elements, polygon_fn, attrs_fn, mc):
    """Bygg en liste med feature-records fra kilde-elementer.

    polygon_fn(element) -> shapely-geometri (lokale koordinater) eller None.
    attrs_fn(element)   -> attributt-dict.
    mc                  -> georef.MapConversion for plassering i projisert CRS.
    """
    records = []
    for element in elements:
        geom = polygon_fn(element)
        if geom is None or geom.is_empty:
            continue
        geom = georef.apply(mc, geom)
        feature = schema.make_feature(geom, attrs_fn(element))
        if feature is None:
            continue
        records.append(feature)
    return records


def to_geodataframe(records, epsg: int) -> gpd.GeoDataFrame:
    """Samle records i en GeoDataFrame med eksplisitt CRS."""
    if not records:
        raise ValueError("Ingen features å publisere — sjekk geometri/guid-uttrekk.")
    return gpd.GeoDataFrame(records, geometry="geometry", crs=f"EPSG:{epsg}")


def dump_geojson(gdf: gpd.GeoDataFrame, path: str) -> str:
    """Skriv GeoDataFrame til GeoJSON (for inspeksjon/QA)."""
    gdf.to_file(path, driver="GeoJSON")
    return path


def write_guids(gdf: gpd.GeoDataFrame, path: str) -> int:
    """Skriv alle guid-er til en tekstfil, én per linje. Returner antallet."""
    guids = [str(g) for g in gdf["guid"].tolist()]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(guids))
    return len(guids)
