"""Geometri: projiser et 3D-trekantmesh ned til 2D-fotavtrykk (skygge).

ifcopenshell gir geometri som flate lister: verts = [x0,y0,z0, x1,y1,z1, ...]
og faces = [a0,b0,c0, a1,b1,c1, ...]. Vi tar (x, y) per hjørne, bygger trekanter,
forkaster degenererte, og unionerer til ett rent polygon.
"""

from __future__ import annotations

from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

_MIN_AREA = 1e-9


def mesh_to_polygon(verts, faces) -> Polygon | MultiPolygon:
    """Bygg 2D-fotavtrykket (XY-skygge) av et trekantmesh."""
    triangles = []
    for i in range(0, len(faces) - 2, 3):
        a, b, c = faces[i], faces[i + 1], faces[i + 2]
        tri = Polygon([
            (verts[3 * a], verts[3 * a + 1]),
            (verts[3 * b], verts[3 * b + 1]),
            (verts[3 * c], verts[3 * c + 1]),
        ])
        if tri.is_valid and tri.area > _MIN_AREA:
            triangles.append(tri)

    if not triangles:
        return Polygon()

    return unary_union(triangles).buffer(0)
