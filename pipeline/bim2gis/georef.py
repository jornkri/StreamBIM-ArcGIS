"""Georeferering: transformer IFC-lokale koordinater til projisert CRS (UTM).

Følger IfcMapConversion:
    E = eastings  + scale * (x * x_axis_abscissa - y * x_axis_ordinate)
    N = northings + scale * (x * x_axis_ordinate + y * x_axis_abscissa)
    H = z + orthogonal_height
"""

from __future__ import annotations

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
