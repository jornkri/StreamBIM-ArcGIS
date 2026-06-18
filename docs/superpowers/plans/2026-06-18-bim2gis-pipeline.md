# BIM2GIS-pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bygg en Python-pipeline som tar rå IFC og publiserer bygningsfotavtrykk + rom (IfcSpace) som et georeferert hosted feature layer i ArcGIS Online, der hver feature bærer IFC-GlobalId som `guid`.

**Architecture:** Ren logikk (georef-matematikk, mesh→polygon, skjema, orkestrering) skilles fra IFC-bindingen slik at det meste TDD-es uten en IFC-fil. Geometri trekkes ut med ifcopenshell.geom (world coords), projiseres til 2D-skygge via shapely, transformeres til UTM33 via IfcMapConversion (eller manuelle parametre), samles i en geopandas GeoDataFrame (crs=25833), og publiseres til AGOL via ArcGIS API for Python (`GeoAccessor.from_geodataframe` → `to_featurelayer`).

**Tech Stack:** Python 3.11+, ifcopenshell, shapely 2.x, geopandas, arcgis (ArcGIS API for Python), pytest.

---

## Filstruktur

```
streamBIM/pipeline/
├─ pyproject.toml            # avhengigheter + pytest-config
├─ bim2gis/
│  ├─ __init__.py
│  ├─ georef.py              # MapConversion + map_xy/map_z + apply(polygon) — ren
│  ├─ geometry.py            # mesh_to_polygon (mesh → 2D-skygge) — ren
│  ├─ schema.py              # FIELDS + make_feature (drop uten guid) — ren
│  ├─ assemble.py            # build_records-orkestrering + GeoDataFrame/GeoJSON/guids — ren
│  ├─ ifc_source.py          # IFC-binding: åpne fil, selektorer, create_shape, storey/building
│  ├─ publish.py             # GeoDataFrame → AGOL
│  └─ cli.py                 # argparse-wiring
└─ tests/
   ├─ test_georef.py
   ├─ test_geometry.py
   ├─ test_schema.py
   ├─ test_assemble.py
   ├─ test_publish.py
   ├─ test_cli.py
   ├─ test_ifc_source.py     # integrasjon, skippes uten fixture
   └─ fixtures/              # sample.ifc legges her (utenfor git om stor)
```

Alle kommandoer kjøres fra `pipeline/` om ikke annet er angitt.

---

### Task 1: Scaffold pipeline-pakke og verktøy

**Files:**
- Create: `pipeline/pyproject.toml`
- Create: `pipeline/bim2gis/__init__.py`
- Create: `pipeline/tests/test_smoke.py`

- [ ] **Step 1: Skriv pyproject.toml**

```toml
# pipeline/pyproject.toml
[project]
name = "bim2gis"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "ifcopenshell",
    "shapely>=2.0",
    "geopandas>=0.14",
    "arcgis>=2.3",
]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
bim2gis = "bim2gis.cli:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Opprett pakke-init med versjon**

```python
# pipeline/bim2gis/__init__.py
__version__ = "0.1.0"
```

- [ ] **Step 3: Skriv smoke-test**

```python
# pipeline/tests/test_smoke.py
import bim2gis

def test_package_imports():
    assert bim2gis.__version__ == "0.1.0"
```

- [ ] **Step 4: Installer og kjør**

Run (fra `pipeline/`): `pip install -e ".[dev]"` deretter `pytest tests/test_smoke.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit**

```bash
git add pipeline/pyproject.toml pipeline/bim2gis/__init__.py pipeline/tests/test_smoke.py
git commit -m "Scaffold bim2gis pipeline-pakke"
```

---

### Task 2: georef.py — MapConversion + transform (ren matematikk)

**Files:**
- Create: `pipeline/bim2gis/georef.py`
- Test: `pipeline/tests/test_georef.py`

- [ ] **Step 1: Skriv feilende tester for punkt-transform**

```python
# pipeline/tests/test_georef.py
import math
import pytest
from shapely.geometry import Polygon
from bim2gis.georef import MapConversion, map_xy, map_z, apply

def test_identity_leaves_point_unchanged():
    mc = MapConversion(eastings=0.0, northings=0.0)
    assert map_xy(mc, 3.0, 4.0) == (3.0, 4.0)

def test_translation_offsets_point():
    mc = MapConversion(eastings=600000.0, northings=6700000.0)
    assert map_xy(mc, 10.0, 20.0) == (600010.0, 6700020.0)

def test_90_degree_rotation():
    # 90°: x-aksen peker mot nord -> abscissa=cos90=0, ordinate=sin90=1
    mc = MapConversion(eastings=0.0, northings=0.0, x_axis_abscissa=0.0, x_axis_ordinate=1.0)
    e, n = map_xy(mc, 1.0, 0.0)
    assert math.isclose(e, 0.0, abs_tol=1e-9)
    assert math.isclose(n, 1.0, abs_tol=1e-9)

def test_map_z_adds_orthogonal_height():
    mc = MapConversion(eastings=0.0, northings=0.0, orthogonal_height=100.0)
    assert map_z(mc, 5.0) == 105.0
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_georef.py -v`
Expected: FAIL (ImportError: cannot import name 'MapConversion')

- [ ] **Step 3: Implementer MapConversion + map_xy/map_z**

```python
# pipeline/bim2gis/georef.py
from dataclasses import dataclass
from shapely.geometry import Polygon, MultiPolygon

@dataclass(frozen=True)
class MapConversion:
    """IfcMapConversion-parametre: lokal modell-XY -> projisert CRS (UTM33)."""
    eastings: float
    northings: float
    orthogonal_height: float = 0.0
    x_axis_abscissa: float = 1.0   # cos(theta)
    x_axis_ordinate: float = 0.0   # sin(theta)
    scale: float = 1.0
    epsg: int | None = None

def map_xy(mc: MapConversion, x: float, y: float) -> tuple[float, float]:
    e = mc.eastings + mc.scale * (x * mc.x_axis_abscissa - y * mc.x_axis_ordinate)
    n = mc.northings + mc.scale * (x * mc.x_axis_ordinate + y * mc.x_axis_abscissa)
    return e, n

def map_z(mc: MapConversion, z: float) -> float:
    return z + mc.orthogonal_height
```

- [ ] **Step 4: Kjør punkt-testene**

Run: `pytest tests/test_georef.py -v`
Expected: PASS (4 passed) — `apply` mangler fortsatt import? Nei, importeres på toppen; legg til neste steg før kjøring. Hvis ImportError på `apply`, fortsett til Step 5 først.

- [ ] **Step 5: Skriv feilende test for apply (polygon-transform)**

```python
# legg til i pipeline/tests/test_georef.py
def test_apply_translates_polygon_ring():
    mc = MapConversion(eastings=1000.0, northings=2000.0)
    square = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])
    out = apply(mc, square)
    assert out.exterior.coords[0] == (1000.0, 2000.0)
    assert out.equals(Polygon([(1000, 2000), (1001, 2000), (1001, 2001), (1000, 2001)]))
```

- [ ] **Step 6: Implementer apply for Polygon/MultiPolygon**

```python
# legg til i pipeline/bim2gis/georef.py
def apply(mc: MapConversion, geom):
    """Transformer en shapely Polygon/MultiPolygon fra lokal XY til CRS."""
    if geom is None or geom.is_empty:
        return geom
    if geom.geom_type == "Polygon":
        shell = [map_xy(mc, x, y) for x, y in geom.exterior.coords]
        holes = [[map_xy(mc, x, y) for x, y in r.coords] for r in geom.interiors]
        return Polygon(shell, holes)
    if geom.geom_type == "MultiPolygon":
        return MultiPolygon([apply(mc, p) for p in geom.geoms])
    raise ValueError(f"Ustøttet geometritype: {geom.geom_type}")
```

- [ ] **Step 7: Kjør alle georef-testene**

Run: `pytest tests/test_georef.py -v`
Expected: PASS (5 passed)

- [ ] **Step 8: Commit**

```bash
git add pipeline/bim2gis/georef.py pipeline/tests/test_georef.py
git commit -m "Legg til georef-transform (IfcMapConversion -> UTM33)"
```

---

### Task 3: georef-deteksjon fra IFC + fallback

**Files:**
- Modify: `pipeline/bim2gis/georef.py`
- Test: `pipeline/tests/test_georef.py`

- [ ] **Step 1: Skriv feilende tester med fake IFC-objekter**

```python
# legg til i pipeline/tests/test_georef.py
from types import SimpleNamespace
from bim2gis.georef import from_ifc, resolve, parse_epsg

class FakeFile:
    def __init__(self, mapconvs):
        self._m = mapconvs
    def by_type(self, t):
        return self._m if t == "IfcMapConversion" else []

def test_parse_epsg_from_crs_name():
    assert parse_epsg("EPSG:25833") == 25833
    assert parse_epsg("ETRS89 / UTM zone 33N") is None

def test_from_ifc_reads_map_conversion():
    target = SimpleNamespace(Name="EPSG:25833")
    mc_ent = SimpleNamespace(Eastings=600000.0, Northings=6700000.0,
                             OrthogonalHeight=12.0, XAxisAbscissa=1.0,
                             XAxisOrdinate=0.0, Scale=1.0, TargetCRS=target)
    mc = from_ifc(FakeFile([mc_ent]))
    assert mc.eastings == 600000.0 and mc.northings == 6700000.0
    assert mc.orthogonal_height == 12.0 and mc.epsg == 25833

def test_from_ifc_returns_none_when_absent():
    assert from_ifc(FakeFile([])) is None

def test_resolve_prefers_ifc_then_manual_then_raises():
    target = SimpleNamespace(Name="EPSG:25833")
    mc_ent = SimpleNamespace(Eastings=1.0, Northings=2.0, OrthogonalHeight=0.0,
                             XAxisAbscissa=1.0, XAxisOrdinate=0.0, Scale=1.0, TargetCRS=target)
    assert resolve(FakeFile([mc_ent]), None).eastings == 1.0
    manual = MapConversion(eastings=9.0, northings=9.0)
    assert resolve(FakeFile([]), manual).eastings == 9.0
    with pytest.raises(ValueError, match="georeferering"):
        resolve(FakeFile([]), None)
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_georef.py -k "epsg or from_ifc or resolve" -v`
Expected: FAIL (ImportError: cannot import name 'from_ifc')

- [ ] **Step 3: Implementer from_ifc/parse_epsg/resolve**

```python
# legg til i pipeline/bim2gis/georef.py
import re

def parse_epsg(crs_name: str | None) -> int | None:
    if not crs_name:
        return None
    m = re.search(r"EPSG:(\d+)", crs_name)
    return int(m.group(1)) if m else None

def from_ifc(ifc_file) -> MapConversion | None:
    rows = ifc_file.by_type("IfcMapConversion")
    if not rows:
        return None
    mc = rows[0]
    target = getattr(mc, "TargetCRS", None)
    epsg = parse_epsg(getattr(target, "Name", None)) if target else None
    return MapConversion(
        eastings=float(mc.Eastings),
        northings=float(mc.Northings),
        orthogonal_height=float(mc.OrthogonalHeight or 0.0),
        x_axis_abscissa=float(mc.XAxisAbscissa if mc.XAxisAbscissa is not None else 1.0),
        x_axis_ordinate=float(mc.XAxisOrdinate if mc.XAxisOrdinate is not None else 0.0),
        scale=float(mc.Scale or 1.0),
        epsg=epsg,
    )

def resolve(ifc_file, manual: MapConversion | None) -> MapConversion:
    detected = from_ifc(ifc_file)
    if detected is not None:
        return detected
    if manual is not None:
        return manual
    raise ValueError(
        "Ingen georeferering funnet: verken IfcMapConversion eller manuelle "
        "parametre (--e0/--n0/--rotation). Avklar plassering før kjøring."
    )
```

- [ ] **Step 4: Kjør testene**

Run: `pytest tests/test_georef.py -v`
Expected: PASS (alle georef-tester)

- [ ] **Step 5: Commit**

```bash
git add pipeline/bim2gis/georef.py pipeline/tests/test_georef.py
git commit -m "Legg til georef-deteksjon fra IFC med manuell fallback"
```

---

### Task 4: geometry.py — mesh_to_polygon (2D-skygge)

**Files:**
- Create: `pipeline/bim2gis/geometry.py`
- Test: `pipeline/tests/test_geometry.py`

- [ ] **Step 1: Skriv feilende test med enhetskube-mesh**

```python
# pipeline/tests/test_geometry.py
import math
from bim2gis.geometry import mesh_to_polygon

# Enhetskube: 8 hjørner i [0,1]^3
CUBE_VERTS = [
    0,0,0,  1,0,0,  1,1,0,  0,1,0,   # bunn z=0
    0,0,1,  1,0,1,  1,1,1,  0,1,1,   # topp z=1
]
# 12 trekanter (6 flater)
CUBE_FACES = [
    0,1,2, 0,2,3,      # bunn
    4,5,6, 4,6,7,      # topp
    0,1,5, 0,5,4,      # side y=0
    1,2,6, 1,6,5,      # side x=1
    2,3,7, 2,7,6,      # side y=1
    3,0,4, 3,4,7,      # side x=0
]

def test_cube_projects_to_unit_square():
    poly = mesh_to_polygon(CUBE_VERTS, CUBE_FACES)
    assert math.isclose(poly.area, 1.0, abs_tol=1e-6)
    minx, miny, maxx, maxy = poly.bounds
    assert (minx, miny, maxx, maxy) == (0.0, 0.0, 1.0, 1.0)

def test_empty_mesh_returns_empty():
    poly = mesh_to_polygon([], [])
    assert poly.is_empty
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_geometry.py -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.geometry)

- [ ] **Step 3: Implementer mesh_to_polygon**

```python
# pipeline/bim2gis/geometry.py
from shapely.geometry import Polygon, GeometryCollection
from shapely.ops import unary_union

def mesh_to_polygon(verts, faces):
    """Projiser et triangelmesh til sin 2D-skygge i XY-planet.

    verts: flat liste [x0,y0,z0, x1,y1,z1, ...]
    faces: flat liste med triangel-indekser [a,b,c, a,b,c, ...]
    Returnerer en shapely Polygon/MultiPolygon (kan være tom).
    """
    if not verts or not faces:
        return GeometryCollection().buffer(0)  # tomt geometri-objekt
    pts = [(verts[i * 3], verts[i * 3 + 1]) for i in range(len(verts) // 3)]
    tris = []
    for k in range(0, len(faces), 3):
        ring = [pts[faces[k]], pts[faces[k + 1]], pts[faces[k + 2]]]
        tri = Polygon(ring)
        if tri.is_valid and tri.area > 1e-9:
            tris.append(tri)
    if not tris:
        return GeometryCollection().buffer(0)
    return unary_union(tris).buffer(0)
```

- [ ] **Step 4: Kjør testene**

Run: `pytest tests/test_geometry.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add pipeline/bim2gis/geometry.py pipeline/tests/test_geometry.py
git commit -m "Legg til mesh_to_polygon (2D-skygge fra mesh)"
```

---

### Task 5: schema.py — feltdefinisjon og make_feature

**Files:**
- Create: `pipeline/bim2gis/schema.py`
- Test: `pipeline/tests/test_schema.py`

- [ ] **Step 1: Skriv feilende tester**

```python
# pipeline/tests/test_schema.py
from shapely.geometry import Polygon
from bim2gis.schema import FIELDS, make_feature

SQUARE = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])

def test_make_feature_drops_missing_guid():
    assert make_feature(SQUARE, {"name": "Rom 1"}) is None
    assert make_feature(SQUARE, {"guid": ""}) is None

def test_make_feature_builds_full_record():
    rec = make_feature(SQUARE, {"guid": "1a2b3c", "name": "Rom 1", "ifc_class": "IfcSpace"})
    for f in FIELDS:
        assert f in rec
    assert rec["guid"] == "1a2b3c"
    assert rec["name"] == "Rom 1"
    assert rec["room_number"] is None       # default
    assert rec["geometry"] is SQUARE
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_schema.py -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.schema)

- [ ] **Step 3: Implementer schema**

```python
# pipeline/bim2gis/schema.py
FIELDS = [
    "guid", "ifc_class", "name", "long_name", "room_number",
    "storey", "storey_id", "building", "elevation_z", "source_ifc",
]

def make_feature(geometry, attrs: dict) -> dict | None:
    """Bygg en feature-record fra attributter. Returnerer None uten gyldig guid."""
    guid = attrs.get("guid")
    if not guid:
        return None
    rec = {field: attrs.get(field) for field in FIELDS}
    rec["geometry"] = geometry
    return rec
```

- [ ] **Step 4: Kjør testene**

Run: `pytest tests/test_schema.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add pipeline/bim2gis/schema.py pipeline/tests/test_schema.py
git commit -m "Legg til feature-skjema og make_feature"
```

---

### Task 6: assemble.py — orkestrering, GeoDataFrame, GeoJSON, guids

**Files:**
- Create: `pipeline/bim2gis/assemble.py`
- Test: `pipeline/tests/test_assemble.py`

- [ ] **Step 1: Skriv feilende test for build_records (med fakes)**

```python
# pipeline/tests/test_assemble.py
from shapely.geometry import Polygon
from bim2gis.georef import MapConversion
from bim2gis.assemble import build_records, to_geodataframe, dump_geojson, write_guids

IDENTITY = MapConversion(eastings=0.0, northings=0.0)
SQUARE = Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])

def test_build_records_applies_georef_and_drops_missing_guid():
    elements = ["ok", "bad"]
    recs = build_records(
        elements,
        polygon_fn=lambda e: SQUARE,
        attrs_fn=lambda e: {"guid": "G1", "name": "Rom"} if e == "ok" else {"name": "x"},
        mc=IDENTITY,
    )
    assert len(recs) == 1
    assert recs[0]["guid"] == "G1"
    assert recs[0]["geometry"].area == 1.0

def test_build_records_skips_empty_geometry():
    recs = build_records(
        ["a"],
        polygon_fn=lambda e: Polygon(),     # tom
        attrs_fn=lambda e: {"guid": "G1"},
        mc=IDENTITY,
    )
    assert recs == []
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_assemble.py -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.assemble)

- [ ] **Step 3: Implementer build_records + GeoDataFrame-bygging**

```python
# pipeline/bim2gis/assemble.py
import geopandas as gpd
from . import georef as georef_mod
from .schema import make_feature

def build_records(elements, polygon_fn, attrs_fn, mc):
    """Bygg feature-records ved å hente polygon + attributter per element.

    polygon_fn(element) -> shapely-geometri i lokal XY
    attrs_fn(element)   -> dict med minst 'guid'
    mc                  -> MapConversion for transform til CRS
    """
    records = []
    for element in elements:
        local = polygon_fn(element)
        if local is None or local.is_empty:
            continue
        geom = georef_mod.apply(mc, local)
        rec = make_feature(geom, attrs_fn(element))
        if rec is not None:
            records.append(rec)
    return records

def to_geodataframe(records, epsg: int) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(records, geometry="geometry", crs=f"EPSG:{epsg}")

def dump_geojson(gdf: gpd.GeoDataFrame, path: str) -> None:
    gdf.to_file(path, driver="GeoJSON")

def write_guids(gdf: gpd.GeoDataFrame, path: str, sample: int = 20) -> None:
    guids = gdf["guid"].dropna().head(sample).tolist()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(guids))
```

- [ ] **Step 4: Kjør build_records-testene**

Run: `pytest tests/test_assemble.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Skriv feilende test for GeoDataFrame + GeoJSON + guids**

```python
# legg til i pipeline/tests/test_assemble.py
def test_geodataframe_roundtrip_and_outputs(tmp_path):
    recs = build_records(
        ["a", "b"],
        polygon_fn=lambda e: SQUARE,
        attrs_fn=lambda e: {"guid": f"G_{e}", "name": e},
        mc=IDENTITY,
    )
    gdf = to_geodataframe(recs, epsg=25833)
    assert gdf.crs.to_epsg() == 25833
    assert len(gdf) == 2

    gj = tmp_path / "out.geojson"
    dump_geojson(gdf, str(gj))
    reloaded = gpd.read_file(gj)
    assert len(reloaded) == 2

    gpath = tmp_path / "guids.txt"
    write_guids(gdf, str(gpath))
    assert gpath.read_text(encoding="utf-8").splitlines() == ["G_a", "G_b"]
```

- [ ] **Step 6: Kjør testen**

Run: `pytest tests/test_assemble.py::test_geodataframe_roundtrip_and_outputs -v`
Expected: PASS (implementasjonen fra Step 3 dekker dette)

- [ ] **Step 7: Commit**

```bash
git add pipeline/bim2gis/assemble.py pipeline/tests/test_assemble.py
git commit -m "Legg til orkestrering, GeoDataFrame, GeoJSON-dump og guids"
```

---

### Task 7: ifc_source.py — IFC-binding (rom + fotavtrykk)

**Files:**
- Create: `pipeline/bim2gis/ifc_source.py`
- Test: `pipeline/tests/test_ifc_source.py`

> Denne modulen er det tynne laget mot ifcopenshell. Enhetstesten kjører
> selektorene mot fake-objekter; en integrasjonstest kjører mot en ekte
> `sample.ifc` hvis den finnes (ellers skippes den). Last ned en liten IFC fra
> StreamBIM til `pipeline/tests/fixtures/sample.ifc` for å aktivere integrasjonen.

- [ ] **Step 1: Skriv tester (enhet med fakes + skippet integrasjon)**

```python
# pipeline/tests/test_ifc_source.py
import os
import pytest
from types import SimpleNamespace
from bim2gis.ifc_source import space_attrs, FIXTURE_ENV

def test_space_attrs_maps_ifc_fields():
    storey = SimpleNamespace(GlobalId="ST1", Name="Plan 1")
    space = SimpleNamespace(
        GlobalId="0aB", Name="A101", LongName="Kontor",
        is_a=lambda: "IfcSpace",
    )
    attrs = space_attrs(space, storey=storey, building_name="Bygg A", source="sample.ifc")
    assert attrs["guid"] == "0aB"
    assert attrs["ifc_class"] == "IfcSpace"
    assert attrs["name"] == "A101"
    assert attrs["long_name"] == "Kontor"
    assert attrs["storey"] == "Plan 1"
    assert attrs["storey_id"] == "ST1"
    assert attrs["building"] == "Bygg A"
    assert attrs["source_ifc"] == "sample.ifc"

@pytest.mark.skipif(not os.environ.get(FIXTURE_ENV), reason="ingen IFC-fixture satt")
def test_extract_from_fixture_produces_features():
    from bim2gis.ifc_source import extract_features
    path = os.environ[FIXTURE_ENV]
    gdf = extract_features(path, manual_mc=None)
    assert len(gdf) > 0
    assert "guid" in gdf.columns
    assert gdf["guid"].notna().all()
    assert gdf.crs.to_epsg() == 25833
```

- [ ] **Step 2: Kjør for å bekrefte at enhetstesten feiler**

Run: `pytest tests/test_ifc_source.py::test_space_attrs_maps_ifc_fields -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.ifc_source)

- [ ] **Step 3: Implementer ifc_source**

```python
# pipeline/bim2gis/ifc_source.py
import os
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as ue
from shapely.ops import unary_union

from . import georef as georef_mod
from . import geometry as geom_mod
from . import assemble

FIXTURE_ENV = "IFC_FIXTURE"

def _settings():
    s = ifcopenshell.geom.settings()
    s.set(s.USE_WORLD_COORDS, True)
    return s

def _polygon(element, settings):
    shape = ifcopenshell.geom.create_shape(settings, element)
    return geom_mod.mesh_to_polygon(shape.geometry.verts, shape.geometry.faces)

def space_attrs(space, storey, building_name, source):
    return {
        "guid": space.GlobalId,
        "ifc_class": space.is_a(),
        "name": getattr(space, "Name", None),
        "long_name": getattr(space, "LongName", None),
        "room_number": None,
        "storey": getattr(storey, "Name", None) if storey else None,
        "storey_id": getattr(storey, "GlobalId", None) if storey else None,
        "building": building_name,
        "elevation_z": None,
        "source_ifc": source,
    }

def _building_name(ifc_file):
    buildings = ifc_file.by_type("IfcBuilding")
    return getattr(buildings[0], "Name", None) if buildings else None

def extract_features(ifc_path, manual_mc=None):
    """Åpne IFC, trekk ut rom (IfcSpace) + fotavtrykk (union av IfcSlab) og
    returner en geopandas GeoDataFrame i prosjektets CRS."""
    ifc_file = ifcopenshell.open(ifc_path)
    mc = georef_mod.resolve(ifc_file, manual_mc)
    epsg = mc.epsg or 25833
    settings = _settings()
    source = os.path.basename(ifc_path)
    building_name = _building_name(ifc_file)

    records = []

    # Rom
    spaces = ifc_file.by_type("IfcSpace")
    records += assemble.build_records(
        spaces,
        polygon_fn=lambda s: _polygon(s, settings),
        attrs_fn=lambda s: space_attrs(s, ue.get_container(s), building_name, source),
        mc=mc,
    )

    # Fotavtrykk: union av alle IfcSlab i lokal XY, per bygning (v1: hele modellen)
    slabs = ifc_file.by_type("IfcSlab")
    if slabs:
        local_union = unary_union(
            [_polygon(s, settings) for s in slabs]
        ).buffer(0)
        building = ifc_file.by_type("IfcBuilding")
        footprint_attrs = {
            "guid": building[0].GlobalId if building else "footprint",
            "ifc_class": "IfcBuilding",
            "name": building_name,
            "long_name": None, "room_number": None,
            "storey": None, "storey_id": None,
            "building": building_name, "elevation_z": None,
            "source_ifc": source,
        }
        footprint_geom = georef_mod.apply(mc, local_union)
        from .schema import make_feature
        rec = make_feature(footprint_geom, footprint_attrs)
        if rec is not None:
            records.append(rec)

    return assemble.to_geodataframe(records, epsg)
```

- [ ] **Step 4: Kjør enhetstesten**

Run: `pytest tests/test_ifc_source.py::test_space_attrs_maps_ifc_fields -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Kjør integrasjonstesten hvis fixture finnes**

Run (med fixture): `IFC_FIXTURE=pipeline/tests/fixtures/sample.ifc pytest tests/test_ifc_source.py -v`
Run (uten fixture): `pytest tests/test_ifc_source.py -v`
Expected: med fixture PASS (2 passed); uten fixture 1 passed, 1 skipped

- [ ] **Step 6: Commit**

```bash
git add pipeline/bim2gis/ifc_source.py pipeline/tests/test_ifc_source.py
git commit -m "Legg til IFC-binding for rom og fotavtrykk"
```

---

### Task 8: publish.py — GeoDataFrame → ArcGIS Online

**Files:**
- Create: `pipeline/bim2gis/publish.py`
- Test: `pipeline/tests/test_publish.py`

- [ ] **Step 1: Skriv feilende test (mock GIS + SEDF)**

```python
# pipeline/tests/test_publish.py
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
```

- [ ] **Step 2: Kjør for å bekrefte at den feiler**

Run: `pytest tests/test_publish.py -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.publish)

- [ ] **Step 3: Implementer publish_layer**

```python
# pipeline/bim2gis/publish.py
from arcgis.gis import GIS
from arcgis.features import GeoAccessor  # noqa: F401  (registrerer .spatial-accessor)

def connect(profile: str | None = None) -> GIS:
    """Koble til ArcGIS Online via lagret profil (aldri credentials i repo)."""
    return GIS(profile=profile)

def publish_layer(gdf, title: str, gis, tags=None) -> dict:
    """Publiser en GeoDataFrame som hosted feature layer i ArcGIS Online."""
    sdf = GeoAccessor.from_geodataframe(gdf)
    item = sdf.spatial.to_featurelayer(title, gis=gis, tags=tags or [])
    return {"item_id": item.id, "url": item.url}
```

- [ ] **Step 4: Kjør testen**

Run: `pytest tests/test_publish.py -v`
Expected: PASS (1 passed)

- [ ] **Step 5: Commit**

```bash
git add pipeline/bim2gis/publish.py pipeline/tests/test_publish.py
git commit -m "Legg til publisering til ArcGIS Online"
```

---

### Task 9: cli.py — kommandolinje-wiring

**Files:**
- Create: `pipeline/bim2gis/cli.py`
- Test: `pipeline/tests/test_cli.py`

- [ ] **Step 1: Skriv feilende tester (parser + manuell MapConversion)**

```python
# pipeline/tests/test_cli.py
import math
import pytest
from bim2gis.cli import build_parser, manual_mc_from_args

def test_parser_defaults():
    args = build_parser().parse_args(["model.ifc"])
    assert args.ifc == "model.ifc"
    assert args.crs == 25833
    assert args.publish is False
    assert args.dump_geojson is None

def test_manual_mc_none_without_e0():
    args = build_parser().parse_args(["model.ifc"])
    assert manual_mc_from_args(args) is None

def test_manual_mc_converts_rotation_degrees():
    args = build_parser().parse_args(
        ["model.ifc", "--e0", "600000", "--n0", "6700000", "--rotation", "90"]
    )
    mc = manual_mc_from_args(args)
    assert mc.eastings == 600000.0
    assert math.isclose(mc.x_axis_abscissa, 0.0, abs_tol=1e-9)
    assert math.isclose(mc.x_axis_ordinate, 1.0, abs_tol=1e-9)
    assert mc.epsg == 25833
```

- [ ] **Step 2: Kjør for å bekrefte at de feiler**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL (ModuleNotFoundError: bim2gis.cli)

- [ ] **Step 3: Implementer cli**

```python
# pipeline/bim2gis/cli.py
import argparse
import math
import sys

from .georef import MapConversion

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bim2gis",
                                description="IFC -> georeferert feature layer (ArcGIS Online)")
    p.add_argument("ifc", help="Sti til IFC-fil")
    p.add_argument("--crs", type=int, default=25833, help="EPSG-kode (default 25833)")
    p.add_argument("--dump-geojson", default=None, metavar="PATH",
                   help="Skriv GeoJSON for QA før publisering")
    p.add_argument("--guids", default=None, metavar="PATH",
                   help="Skriv utvalg av GUID-er for StreamBIM-verifisering")
    p.add_argument("--publish", action="store_true", help="Publiser til ArcGIS Online")
    p.add_argument("--title", default=None, help="Tittel på feature layer ved publisering")
    p.add_argument("--profile", default=None, help="ArcGIS-profilnavn for autentisering")
    # Manuell georeferering (fallback når IFC mangler IfcMapConversion)
    p.add_argument("--e0", type=float, default=None, help="Eastings-offset")
    p.add_argument("--n0", type=float, default=None, help="Northings-offset")
    p.add_argument("--rotation", type=float, default=0.0, help="Rotasjon i grader")
    p.add_argument("--h0", type=float, default=0.0, help="Høyde-offset (NN2000)")
    p.add_argument("--scale", type=float, default=1.0, help="Skala")
    return p

def manual_mc_from_args(args) -> MapConversion | None:
    if args.e0 is None or args.n0 is None:
        return None
    theta = math.radians(args.rotation)
    return MapConversion(
        eastings=args.e0, northings=args.n0, orthogonal_height=args.h0,
        x_axis_abscissa=math.cos(theta), x_axis_ordinate=math.sin(theta),
        scale=args.scale, epsg=args.crs,
    )

def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    from .ifc_source import extract_features
    from . import assemble

    gdf = extract_features(args.ifc, manual_mc=manual_mc_from_args(args))
    print(f"Trakk ut {len(gdf)} features fra {args.ifc}")

    if args.dump_geojson:
        assemble.dump_geojson(gdf, args.dump_geojson)
        print(f"Skrev GeoJSON: {args.dump_geojson}")
    if args.guids:
        assemble.write_guids(gdf, args.guids)
        print(f"Skrev GUID-utvalg: {args.guids}")
    if args.publish:
        from . import publish
        title = args.title or f"BIM {args.ifc}"
        gis = publish.connect(args.profile)
        result = publish.publish_layer(gdf, title=title, gis=gis)
        print(f"Publisert: {result['item_id']} -> {result['url']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Kjør parser-testene**

Run: `pytest tests/test_cli.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Verifiser at CLI starter**

Run (fra `pipeline/`): `python -m bim2gis.cli --help`
Expected: exit 0, viser bruks-tekst med `--crs`, `--publish`, `--dump-geojson`

- [ ] **Step 6: Commit**

```bash
git add pipeline/bim2gis/cli.py pipeline/tests/test_cli.py
git commit -m "Legg til CLI-wiring for bim2gis-pipeline"
```

---

### Task 10: Full test-kjøring + README for pipelinen

**Files:**
- Create: `pipeline/README.md`

- [ ] **Step 1: Kjør hele test-suiten**

Run (fra `pipeline/`): `pytest -v`
Expected: alle PASS (integrasjonstesten skippes uten fixture)

- [ ] **Step 2: Skriv pipeline/README.md**

```markdown
# bim2gis — BIM2GIS-pipeline

IFC → georeferert hosted feature layer (ArcGIS Online). Rom (IfcSpace) +
bygningsfotavtrykk, tagget med IFC-GlobalId som `guid`.

## Oppsett
```bash
cd pipeline
pip install -e ".[dev]"
```

## Bruk
```bash
# QA lokalt uten publisering:
python -m bim2gis.cli model.ifc --dump-geojson out.geojson --guids guids.txt

# Manuell georeferering når IFC mangler IfcMapConversion:
python -m bim2gis.cli model.ifc --e0 600000 --n0 6700000 --rotation 1.25 --h0 100

# Publiser til ArcGIS Online (krever lagret arcgis-profil):
python -m bim2gis.cli model.ifc --publish --title "BIM Bygg A" --profile min_agol
```

## CRS
Default EPSG:25833 (UTM33). Settes med `--crs`. Z bæres som attributt (NN2000).

## Test
```bash
pytest -v
# Integrasjonstest mot ekte IFC:
IFC_FIXTURE=tests/fixtures/sample.ifc pytest -v
```

## Kontrakt mot runtime
Feltet `guid` = IFC GlobalId er nøkkelen runtime-appen bruker i `gotoObject(guid)`.
Se `docs/superpowers/specs/2026-06-18-bim2gis-pipeline-design.md`.
```

- [ ] **Step 3: Commit**

```bash
git add pipeline/README.md
git commit -m "Legg til README for bim2gis-pipeline"
```

---

## Notater for implementøren

- **Avhengigheter på Windows:** `ifcopenshell`, `shapely` og `geopandas` har wheels på PyPI; `pip install -e ".[dev]"` skal være nok. `arcgis`-pakken er stor — la den installere ferdig.
- **shapely 2.x:** `unary_union` importeres fra `shapely.ops`. `.buffer(0)` brukes for å rense self-intersections etter union.
- **ifcopenshell-versjon:** `settings.USE_WORLD_COORDS` finnes i 0.7+. Hvis `ue.get_container` mangler i din versjon, bruk `ifcopenshell.util.element.get_container` direkte (samme funksjon).
- **Ytelse:** union av mange slab-trekanter kan være tregt for store modeller. Akseptabelt for v1; optimaliser (f.eks. seksjonering i stedet for full mesh-union) først når en ekte modell viser behov.
- **Ingen ekte AGOL-kall i tester:** publiseringen er mocket. Første ekte publisering krever en lagret `arcgis`-profil (`GIS(profile=...)`) — sett den opp utenfor repo.
- **GUID-verifisering** (spec §5) skjer i runtime-delprosjektet via en JS-snutt; her produseres bare `guids.txt`.
