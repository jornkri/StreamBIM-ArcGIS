from shapely.geometry import Polygon

from bim2gis.schema import FIELDS, make_feature


def _square():
    return Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])


def test_fields_order_and_contents():
    assert FIELDS == [
        "guid",
        "ifc_class",
        "name",
        "long_name",
        "room_number",
        "storey",
        "storey_id",
        "building",
        "elevation_z",
        "source_ifc",
    ]


def test_make_feature_full_attrs():
    geom = _square()
    attrs = {
        "guid": "1a2b3c",
        "ifc_class": "IfcSpace",
        "name": "Kontor",
        "long_name": "Kontor 2. etg",
        "room_number": "201",
        "storey": "2. etasje",
        "storey_id": "stry-1",
        "building": "Bygg A",
        "elevation_z": 12.5,
        "source_ifc": "modell.ifc",
    }
    feat = make_feature(geom, attrs)
    assert feat["guid"] == "1a2b3c"
    assert feat["geometry"] is geom
    # alle skjemafelt til stede
    for f in FIELDS:
        assert f in feat


def test_make_feature_fills_missing_with_none():
    geom = _square()
    feat = make_feature(geom, {"guid": "abc"})
    assert feat["guid"] == "abc"
    assert feat["name"] is None
    assert feat["elevation_z"] is None
    assert feat["geometry"] is geom


def test_make_feature_drops_extra_keys():
    geom = _square()
    feat = make_feature(geom, {"guid": "abc", "ukjent_felt": "xyz"})
    assert "ukjent_felt" not in feat
    assert set(feat.keys()) == set(FIELDS) | {"geometry"}


def test_make_feature_no_guid_returns_none():
    geom = _square()
    assert make_feature(geom, {}) is None
    assert make_feature(geom, {"guid": None}) is None
    assert make_feature(geom, {"guid": ""}) is None
    assert make_feature(geom, {"name": "uten guid"}) is None
