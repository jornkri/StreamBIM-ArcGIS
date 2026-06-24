"""IFC-binding: les IfcSpace (rom) og IfcSlab (fotavtrykk) fra en IFC-fil.

Eneste modul som importerer ifcopenshell. Geometri hentes som verdenskoordinat-mesh
og projiseres til 2D via geometry.mesh_to_polygon; georeferering og skjema håndteres
av de reine lagene.
"""

from __future__ import annotations

import os

from . import assemble, georef, schema
from .geometry import mesh_to_polygon

FIXTURE_ENV = "IFC_FIXTURE"


def _settings():
    """ifcopenshell.geom-innstillinger: verdenskoordinater (bruker placement).

    ifcopenshell 0.8 dropper attributtet USE_WORLD_COORDS; innstillinger settes nå
    via streng-nøkler. 'use-world-coords' gir geometri i verdens-/modellkoordinater.
    """
    import ifcopenshell.geom

    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    return settings


def _polygon(element, settings):
    """Hent 2D-fotavtrykk (XY-skygge) for ett IFC-element, eller None ved feil."""
    import ifcopenshell.geom

    try:
        shape = ifcopenshell.geom.create_shape(settings, element)
    except RuntimeError:
        return None
    verts = shape.geometry.verts
    faces = shape.geometry.faces
    return mesh_to_polygon(verts, faces)


def _name(element):
    return getattr(element, "Name", None)


def _spatial(element):
    """Finn (storey, building) for et element via ifcopenshell-romstruktur."""
    import ifcopenshell.util.element as ue

    storey = ue.get_container(element)
    building = None
    if storey is not None:
        parent = ue.get_aggregate(storey)
        building = _name(parent) if parent is not None else None
    return storey, building


def space_attrs(element, source_ifc, spatial_fn=_spatial):
    """Bygg attributt-dict for et IfcSpace. spatial_fn injiseres for testbarhet."""
    storey, building = spatial_fn(element)
    return {
        "guid": getattr(element, "GlobalId", None),
        "ifc_class": element.is_a(),
        "name": _name(element),
        "long_name": getattr(element, "LongName", None),
        "room_number": getattr(element, "Name", None),
        "storey": _name(storey) if storey is not None else None,
        "storey_id": getattr(storey, "GlobalId", None) if storey is not None else None,
        "building": building,
        "elevation_z": None,
        "source_ifc": source_ifc,
    }


def footprint_attrs(source_ifc):
    """Attributt-dict for det aggregerte bygnings-fotavtrykket (union av IfcSlab)."""
    return {
        "guid": f"footprint::{source_ifc}",
        "ifc_class": "Footprint",
        "name": "Bygningsfotavtrykk",
        "long_name": None,
        "room_number": None,
        "storey": None,
        "storey_id": None,
        "building": None,
        "elevation_z": None,
        "source_ifc": source_ifc,
    }


def extract_features(ifc_path, manual_mc=None, epsg=None):
    """Les IFC-fil og returner en GeoDataFrame med rom + fotavtrykk.

    epsg: overstyr CRS. Hvis None, bruk EPSG fra georeferering (mc.epsg), ellers 25833.
    """
    import ifcopenshell
    from shapely.ops import unary_union

    ifc_file = ifcopenshell.open(ifc_path)
    mc = georef.resolve(ifc_file, manual=manual_mc)
    settings = _settings()
    source_ifc = os.path.basename(ifc_path)

    spaces = ifc_file.by_type("IfcSpace")
    records = assemble.build_records(
        spaces,
        polygon_fn=lambda e: _polygon(e, settings),
        attrs_fn=lambda e: space_attrs(e, source_ifc),
        mc=mc,
    )

    # Fotavtrykk: union av alle IfcSlab-skygger til ett polygon.
    slab_polys = []
    for slab in ifc_file.by_type("IfcSlab"):
        poly = _polygon(slab, settings)
        if poly is not None and not poly.is_empty:
            slab_polys.append(poly)
    if slab_polys:
        footprint = unary_union(slab_polys)
        if not footprint.is_empty:
            footprint = georef.apply(mc, footprint)
            feature = schema.make_feature(footprint, footprint_attrs(source_ifc))
            if feature is not None:
                records.append(feature)

    resolved_epsg = epsg if epsg is not None else (mc.epsg if mc.epsg is not None else 25833)
    return assemble.to_geodataframe(records, epsg=resolved_epsg)
