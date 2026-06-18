import os

import pytest

from bim2gis import ifc_source


class _FakeSpace:
    def __init__(self, guid, name, long_name):
        self.GlobalId = guid
        self.Name = name
        self.LongName = long_name

    def is_a(self):
        return "IfcSpace"


class _FakeStorey:
    GlobalId = "storey-guid"
    Name = "2. etasje"


def test_space_attrs_full():
    space = _FakeSpace("g-1", "201", "Kontor 201")
    storey = _FakeStorey()
    attrs = ifc_source.space_attrs(
        space, "modell.ifc", spatial_fn=lambda e: (storey, "Bygg A")
    )
    assert attrs["guid"] == "g-1"
    assert attrs["ifc_class"] == "IfcSpace"
    assert attrs["name"] == "201"
    assert attrs["long_name"] == "Kontor 201"
    assert attrs["room_number"] == "201"
    assert attrs["storey"] == "2. etasje"
    assert attrs["storey_id"] == "storey-guid"
    assert attrs["building"] == "Bygg A"
    assert attrs["source_ifc"] == "modell.ifc"


def test_space_attrs_no_spatial_container():
    space = _FakeSpace("g-2", "uten etasje", None)
    attrs = ifc_source.space_attrs(
        space, "m.ifc", spatial_fn=lambda e: (None, None)
    )
    assert attrs["guid"] == "g-2"
    assert attrs["storey"] is None
    assert attrs["storey_id"] is None
    assert attrs["building"] is None


def test_footprint_attrs_shape():
    attrs = ifc_source.footprint_attrs("modell.ifc")
    assert attrs["guid"] == "footprint::modell.ifc"
    assert attrs["ifc_class"] == "Footprint"
    assert attrs["source_ifc"] == "modell.ifc"
    # alle skjemafelt finnes
    from bim2gis.schema import FIELDS
    for f in FIELDS:
        assert f in attrs


@pytest.mark.skipif(
    not os.environ.get(ifc_source.FIXTURE_ENV),
    reason=f"Sett {ifc_source.FIXTURE_ENV}=<sti til .ifc> for integrasjonstest",
)
def test_extract_features_integration():
    path = os.environ[ifc_source.FIXTURE_ENV]
    gdf = ifc_source.extract_features(path)
    assert len(gdf) > 0
    assert "guid" in gdf.columns
    assert gdf.crs is not None
    # ingen tomme geometrier
    assert gdf.geometry.is_empty.sum() == 0
