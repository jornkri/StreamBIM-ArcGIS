import bim2gis.publish as publish


def test_publish_returns_item_id_and_url(monkeypatch):
    published = {}

    class FakeItem:
        id = "abc123"
        url = "https://org.maps.arcgis.com/item/abc123"

    class FakeSpatial:
        def to_featurelayer(self, title, gis=None, tags=None):
            published["title"] = title
            published["tags"] = tags
            return FakeItem()

    class FakeSDF:
        spatial = FakeSpatial()

    # Mock GeoAccessor.from_geodataframe -> FakeSDF
    monkeypatch.setattr(publish.GeoAccessor, "from_geodataframe",
                        staticmethod(lambda gdf: FakeSDF()))

    result = publish.publish_layer(gdf="DUMMY", title="BIM Bygg A",
                                   gis="FAKE_GIS", tags=["bim", "streambim"])
    assert result == {"item_id": "abc123",
                      "url": "https://org.maps.arcgis.com/item/abc123"}
    assert published["title"] == "BIM Bygg A"
    assert published["tags"] == ["bim", "streambim"]
