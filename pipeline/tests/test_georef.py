import math

import pytest
from shapely.geometry import Polygon, MultiPolygon

from bim2gis.georef import MapConversion, map_xy, map_z, apply


def test_pure_translation():
    mc = MapConversion(eastings=1000.0, northings=2000.0)
    assert map_xy(mc, 5.0, 3.0) == pytest.approx((1005.0, 2003.0))


def test_translation_with_height():
    mc = MapConversion(eastings=0.0, northings=0.0, orthogonal_height=100.0)
    assert map_z(mc, 12.5) == pytest.approx(112.5)


def test_90_degree_rotation():
    # X-axis rotated 90 deg: (cos90, sin90) = (0, 1)
    mc = MapConversion(
        eastings=0.0, northings=0.0,
        x_axis_abscissa=math.cos(math.radians(90)),
        x_axis_ordinate=math.sin(math.radians(90)),
    )
    # local (1,0) should map to (0,1)
    assert map_xy(mc, 1.0, 0.0) == pytest.approx((0.0, 1.0), abs=1e-9)


def test_scale_applied():
    mc = MapConversion(eastings=0.0, northings=0.0, scale=2.0)
    assert map_xy(mc, 3.0, 4.0) == pytest.approx((6.0, 8.0))


def test_apply_transforms_polygon():
    mc = MapConversion(eastings=10.0, northings=20.0)
    square = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    out = apply(mc, square)
    assert isinstance(out, Polygon)
    coords = list(out.exterior.coords)
    assert coords[0] == pytest.approx((10.0, 20.0))
    assert (11.0, 21.0) in [pytest.approx(c) for c in coords]


def test_apply_transforms_multipolygon():
    mc = MapConversion(eastings=10.0, northings=20.0)
    mp = MultiPolygon([
        Polygon([(0, 0), (1, 0), (1, 1)]),
        Polygon([(2, 2), (3, 2), (3, 3)]),
    ])
    out = apply(mc, mp)
    assert isinstance(out, MultiPolygon)
    assert len(out.geoms) == 2
