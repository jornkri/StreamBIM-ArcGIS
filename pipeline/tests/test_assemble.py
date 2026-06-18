import json

import pytest
from shapely.geometry import Polygon

from bim2gis import assemble
from bim2gis.georef import MapConversion


def _square(dx=0.0):
    return Polygon([(dx, 0), (dx + 1, 0), (dx + 1, 1), (dx, 1)])


# Identitets-georeferering (origo 0,0, ingen rotasjon) for forutsigbare koordinater.
IDENTITY_MC = MapConversion(eastings=0.0, northings=0.0)


def test_build_records_happy_path():
    elements = ["a", "b"]
    polygons = {"a": _square(0), "b": _square(10)}
    attrs = {
        "a": {"guid": "g-a", "name": "A"},
        "b": {"guid": "g-b", "name": "B"},
    }
    records = assemble.build_records(
        elements,
        polygon_fn=lambda e: polygons[e],
        attrs_fn=lambda e: attrs[e],
        mc=IDENTITY_MC,
    )
    assert len(records) == 2
    assert {r["guid"] for r in records} == {"g-a", "g-b"}
    assert all("geometry" in r for r in records)


def test_build_records_skips_empty_geometry():
    elements = ["a", "b"]
    polygons = {"a": _square(0), "b": Polygon()}  # b er tom
    records = assemble.build_records(
        elements,
        polygon_fn=lambda e: polygons[e],
        attrs_fn=lambda e: {"guid": f"g-{e}"},
        mc=IDENTITY_MC,
    )
    assert len(records) == 1
    assert records[0]["guid"] == "g-a"


def test_build_records_skips_none_geometry():
    records = assemble.build_records(
        ["a"],
        polygon_fn=lambda e: None,
        attrs_fn=lambda e: {"guid": "g-a"},
        mc=IDENTITY_MC,
    )
    assert records == []


def test_build_records_skips_missing_guid():
    records = assemble.build_records(
        ["a"],
        polygon_fn=lambda e: _square(0),
        attrs_fn=lambda e: {"name": "uten guid"},
        mc=IDENTITY_MC,
    )
    assert records == []


def test_to_geodataframe_sets_crs():
    records = assemble.build_records(
        ["a"],
        polygon_fn=lambda e: _square(0),
        attrs_fn=lambda e: {"guid": "g-a"},
        mc=IDENTITY_MC,
    )
    gdf = assemble.to_geodataframe(records, epsg=25833)
    assert gdf.crs.to_epsg() == 25833
    assert len(gdf) == 1
    assert "guid" in gdf.columns


def test_to_geodataframe_empty_raises():
    with pytest.raises(ValueError, match="Ingen features"):
        assemble.to_geodataframe([], epsg=25833)


def test_dump_geojson_writes_file(tmp_path):
    records = assemble.build_records(
        ["a"],
        polygon_fn=lambda e: _square(0),
        attrs_fn=lambda e: {"guid": "g-a", "name": "A"},
        mc=IDENTITY_MC,
    )
    gdf = assemble.to_geodataframe(records, epsg=25833)
    out = tmp_path / "ut.geojson"
    assemble.dump_geojson(gdf, str(out))
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 1


def test_write_guids_one_per_line(tmp_path):
    records = assemble.build_records(
        ["a", "b"],
        polygon_fn=lambda e: _square(0),
        attrs_fn=lambda e: {"guid": f"g-{e}"},
        mc=IDENTITY_MC,
    )
    gdf = assemble.to_geodataframe(records, epsg=25833)
    out = tmp_path / "guids.txt"
    n = assemble.write_guids(gdf, str(out))
    assert n == 2
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines == ["g-a", "g-b"]
