"""Attributtskjema: kontrakten med ArcGIS-feature layer-et (runtime-grensesnittet).

FIELDS er rekkefølgen og settet av kolonner som publiseres. `guid` (IFC GlobalId)
er påkrevd og unik — features uten guid kan ikke kobles til StreamBIM og droppes.
"""

from __future__ import annotations

FIELDS = [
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


def make_feature(geometry, attrs: dict) -> dict | None:
    """Lag én normalisert feature-record, eller None hvis guid mangler.

    Plukker kun FIELDS-kolonnene fra attrs (mangler => None) og legger på geometri.
    """
    if not attrs.get("guid"):
        return None
    feature = {field: attrs.get(field) for field in FIELDS}
    feature["geometry"] = geometry
    return feature
