"""Georeferering: transformer IFC-lokale koordinater til projisert CRS (UTM).

Følger IfcMapConversion:
    E = eastings  + scale * (x * x_axis_abscissa - y * x_axis_ordinate)
    N = northings + scale * (x * x_axis_ordinate + y * x_axis_abscissa)
    H = z + orthogonal_height
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from shapely.geometry import Polygon, MultiPolygon
from shapely.geometry.base import BaseGeometry


@dataclass(frozen=True)
class MapConversion:
    """Parametre for å plassere modellens lokale system i projisert CRS."""

    eastings: float
    northings: float
    orthogonal_height: float = 0.0
    x_axis_abscissa: float = 1.0  # cos(θ)
    x_axis_ordinate: float = 0.0  # sin(θ)
    scale: float = 1.0
    epsg: int | None = None


def map_xy(mc: MapConversion, x: float, y: float) -> tuple[float, float]:
    """Map lokal (x, y) til projisert (easting, northing)."""
    e = mc.eastings + mc.scale * (x * mc.x_axis_abscissa - y * mc.x_axis_ordinate)
    n = mc.northings + mc.scale * (x * mc.x_axis_ordinate + y * mc.x_axis_abscissa)
    return e, n


def map_z(mc: MapConversion, z: float) -> float:
    """Map lokal z til ortometrisk høyde."""
    return z + mc.orthogonal_height


def apply(mc: MapConversion, geom: BaseGeometry) -> BaseGeometry:
    """Transformer en (Multi)Polygon koordinat for koordinat via map_xy."""
    if isinstance(geom, MultiPolygon):
        return MultiPolygon([apply(mc, g) for g in geom.geoms])
    if isinstance(geom, Polygon):
        shell = [map_xy(mc, x, y) for x, y in geom.exterior.coords]
        holes = [
            [map_xy(mc, x, y) for x, y in ring.coords]
            for ring in geom.interiors
        ]
        return Polygon(shell, holes)
    raise TypeError(f"apply støtter kun Polygon/MultiPolygon, fikk {type(geom).__name__}")


def parse_epsg(crs_name: str | None) -> int | None:
    """Hent numerisk EPSG-kode fra et CRS-navn (f.eks. 'EPSG:25833')."""
    if not crs_name:
        return None
    match = re.search(r"EPSG:+(\d+)", crs_name)
    return int(match.group(1)) if match else None


def from_ifc(ifc_file) -> MapConversion | None:
    """Les første IfcMapConversion fra en åpnet ifcopenshell-fil.

    Returnerer None hvis modellen mangler IfcMapConversion.
    """
    conversions = ifc_file.by_type("IfcMapConversion")
    if not conversions:
        return None
    mc = conversions[0]
    target = getattr(mc, "TargetCRS", None)
    epsg = parse_epsg(getattr(target, "Name", None)) if target is not None else None
    return MapConversion(
        eastings=mc.Eastings,
        northings=mc.Northings,
        orthogonal_height=mc.OrthogonalHeight if mc.OrthogonalHeight is not None else 0.0,
        x_axis_abscissa=mc.XAxisAbscissa if mc.XAxisAbscissa is not None else 1.0,
        x_axis_ordinate=mc.XAxisOrdinate if mc.XAxisOrdinate is not None else 0.0,
        scale=mc.Scale if mc.Scale is not None else 1.0,
        epsg=epsg,
    )


def resolve(ifc_file, manual: MapConversion | None = None) -> MapConversion:
    """Velg georeferering: IFC-deteksjon først, så manuelle parametre.

    Gjetter aldri — feiler tydelig hvis ingen kilde finnes.
    """
    detected = from_ifc(ifc_file)
    if detected is not None:
        return detected
    if manual is not None:
        return manual
    raise ValueError(
        "Fant ingen georeferering: verken IfcMapConversion i modellen eller "
        "manuelle parametre (--e0/--n0 ...) ble oppgitt."
    )
