import pytest
from shapely.geometry import Polygon, MultiPolygon

from bim2gis.geometry import mesh_to_polygon


def _unit_square_mesh():
    # Et 1x1 kvadrat i XY (z=0), to trekanter.
    verts = [
        0.0, 0.0, 0.0,   # 0
        1.0, 0.0, 0.0,   # 1
        1.0, 1.0, 0.0,   # 2
        0.0, 1.0, 0.0,   # 3
    ]
    faces = [0, 1, 2, 0, 2, 3]
    return verts, faces


def test_unit_square_area():
    verts, faces = _unit_square_mesh()
    poly = mesh_to_polygon(verts, faces)
    assert not poly.is_empty
    assert poly.area == pytest.approx(1.0)


def test_extruded_box_projects_to_base():
    # En boks 2x3 ekstrudert i z; skyggen skal være 2x3 = 6 uansett høyde.
    verts = [
        0.0, 0.0, 0.0,
        2.0, 0.0, 0.0,
        2.0, 3.0, 0.0,
        0.0, 3.0, 0.0,
        0.0, 0.0, 5.0,
        2.0, 0.0, 5.0,
        2.0, 3.0, 5.0,
        0.0, 3.0, 5.0,
    ]
    # bunn + topp + noen sideflater (vertikale sider projiserer til null areal)
    faces = [
        0, 1, 2, 0, 2, 3,          # bunn
        4, 5, 6, 4, 6, 7,          # topp
        0, 1, 5, 0, 5, 4,          # en vertikal side
    ]
    poly = mesh_to_polygon(verts, faces)
    assert poly.area == pytest.approx(6.0)


def test_empty_mesh_returns_empty_polygon():
    poly = mesh_to_polygon([], [])
    assert poly.is_empty


def test_degenerate_triangles_dropped():
    # Tre kollineære punkter => null areal => skal droppes, resultat tomt.
    verts = [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 2.0, 0.0, 0.0]
    faces = [0, 1, 2]
    poly = mesh_to_polygon(verts, faces)
    assert poly.is_empty


def test_returns_shapely_polygon_type():
    verts, faces = _unit_square_mesh()
    poly = mesh_to_polygon(verts, faces)
    assert isinstance(poly, (Polygon, MultiPolygon))
