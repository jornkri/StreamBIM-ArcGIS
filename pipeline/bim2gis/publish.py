"""Publisering til ArcGIS Online.

Konverterer en GeoDataFrame til en hosted feature layer via ArcGIS REST API.
Auth via lagret profil (sikkerhetskritisk: aldri credentials i repo).
"""

from __future__ import annotations


def _import_gis():
    """Lazy import av GIS for å unngå license-initialisering under tests."""
    from arcgis.gis import GIS
    return GIS


class _GeoAccessorProxy:
    """Proxy for GeoAccessor som lazy-loader og tillater monkeypatch i tests."""

    _real_ga = None

    @classmethod
    def _get_real(cls):
        """Hent den virkelige GeoAccessor-klassen (lazy)."""
        if cls._real_ga is None:
            from arcgis.features import GeoAccessor as RealGA
            cls._real_ga = RealGA
        return cls._real_ga

    @staticmethod
    def from_geodataframe(gdf):
        """Delegate til ekte GeoAccessor.from_geodataframe."""
        ga = _GeoAccessorProxy._get_real()
        return ga.from_geodataframe(gdf)


# GeoAccessor er tilgjengelig for monkeypatch, men oppfører seg som lazy-loaded i runtime.
GeoAccessor = _GeoAccessorProxy


def connect(profile: str | None = None):
    """Koble til ArcGIS Online via lagret profil (aldri credentials i repo)."""
    GIS = _import_gis()
    return GIS(profile=profile)


def publish_layer(gdf, title: str, gis, tags=None) -> dict:
    """Publiser en GeoDataFrame som hosted feature layer i ArcGIS Online.

    Args:
        gdf: GeoDataFrame med geometri og attributter (crs=EPSG:25833).
        title: navn på feature layer i ArcGIS Online.
        gis: GIS-objekt (fra connect()) med autentisering.
        tags: valgfritt lista av tags for orkestrering.

    Returns:
        dict med 'item_id' og 'url' til den publiserte feature layer-en.
    """
    sdf = GeoAccessor.from_geodataframe(gdf)
    item = sdf.spatial.to_featurelayer(title, gis=gis, tags=tags or [])
    return {"item_id": item.id, "url": item.url}
