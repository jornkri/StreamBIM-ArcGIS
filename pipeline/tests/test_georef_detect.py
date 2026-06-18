import pytest

from bim2gis.georef import MapConversion, parse_epsg, from_ifc, resolve


# --- lettvekts-fakes som etterligner ifcopenshell sitt grensesnitt ---

class FakeCRS:
    def __init__(self, name):
        self.Name = name


class FakeMapConversion:
    def __init__(self, eastings, northings, orthogonal_height=None,
                 x_abscissa=None, x_ordinate=None, scale=None, target_name=None):
        self.Eastings = eastings
        self.Northings = northings
        self.OrthogonalHeight = orthogonal_height
        self.XAxisAbscissa = x_abscissa
        self.XAxisOrdinate = x_ordinate
        self.Scale = scale
        self.TargetCRS = FakeCRS(target_name) if target_name is not None else None


class FakeIfc:
    def __init__(self, map_conversions):
        self._mc = map_conversions

    def by_type(self, t):
        return self._mc if t == "IfcMapConversion" else []


def test_parse_epsg_simple():
    assert parse_epsg("EPSG:25833") == 25833


def test_parse_epsg_urn():
    assert parse_epsg("urn:ogc:def:crs:EPSG::25832") == 25832


def test_parse_epsg_none_and_nomatch():
    assert parse_epsg(None) is None
    assert parse_epsg("ETRS89 / UTM zone 33N") is None


def test_from_ifc_reads_attributes():
    mc_entity = FakeMapConversion(
        eastings=100.0, northings=200.0, orthogonal_height=50.0,
        x_abscissa=1.0, x_ordinate=0.0, scale=1.0, target_name="EPSG:25833",
    )
    result = from_ifc(FakeIfc([mc_entity]))
    assert isinstance(result, MapConversion)
    assert result.eastings == 100.0
    assert result.northings == 200.0
    assert result.orthogonal_height == 50.0
    assert result.epsg == 25833


def test_from_ifc_uses_defaults_for_missing_optionals():
    mc_entity = FakeMapConversion(eastings=1.0, northings=2.0)  # alt annet None
    result = from_ifc(FakeIfc([mc_entity]))
    assert result.orthogonal_height == 0.0
    assert result.x_axis_abscissa == 1.0
    assert result.x_axis_ordinate == 0.0
    assert result.scale == 1.0
    assert result.epsg is None


def test_from_ifc_returns_none_when_absent():
    assert from_ifc(FakeIfc([])) is None


def test_resolve_prefers_ifc():
    mc_entity = FakeMapConversion(eastings=5.0, northings=6.0, target_name="EPSG:25833")
    manual = MapConversion(eastings=999.0, northings=999.0)
    result = resolve(FakeIfc([mc_entity]), manual)
    assert result.eastings == 5.0  # IFC vinner over manual


def test_resolve_falls_back_to_manual():
    manual = MapConversion(eastings=10.0, northings=20.0)
    result = resolve(FakeIfc([]), manual)
    assert result is manual


def test_resolve_raises_without_any_source():
    with pytest.raises(ValueError, match="georeferering"):
        resolve(FakeIfc([]), None)
