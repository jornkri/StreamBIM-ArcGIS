# BIM2GIS-pipeline — designdokument

> Delprosjekt 1 av 2 i StreamBIM × ArcGIS-integrasjonen.
> Dato: 2026-06-18. Status: godkjent design, klar for implementasjonsplan.

## Kontekst og avgrensning

Integrasjonen består av to uavhengige delprosjekter som henger sammen via ett
grensesnitt — **attributt-skjemaet på feature-laget**:

1. **BIM2GIS-pipelinen** (dette dokumentet, build-time): rå IFC → georeferert
   feature layer i ArcGIS Online, der hver feature bærer IFC-GUID.
2. **Runtime-integrasjonen** (eget delprosjekt, senere): ArcGIS som vert, klikk på
   feature → les GUID → `StreamBIM.API.gotoObject(guid)`.

Dette dokumentet dekker **kun pipelinen**. Runtime får egen spec → plan →
implementasjon.

### Avklarte forutsetninger

- **Geometrikilde:** rå IFC-filer, lastet ned fra StreamBIM-prosjektet.
  (Undersøkt: `streambim-widget-api` eksponerer properties + GUID, men *ikke*
  3D-geometri for eksport — geometri må derfor komme fra IFC.)
- **Verktøy:** ifcopenshell (uttrekk/geometri) + shapely (2D-operasjoner) +
  ArcGIS API for Python (publisering).
- **Publiseringsmål:** hosted feature layer på **ArcGIS Online**.
- **CRS:** EPSG:25833 (EUREF89 UTM33) horisontalt, NN2000 vertikalt. CRS er en
  parameter, ikke hardkodet.
- **Objektutvalg v1:** bygningsfotavtrykk + rom (`IfcSpace`).
- **Kontrakt:** feature-`guid` = IFC `GlobalId`, krysssjekket mot StreamBIM slik at
  `gotoObject(guid)` garantert treffer.

## Arkitektur

Tostegs pipeline med et **in-memory Spatially Enabled DataFrame (SEDF)** som
kontrakt mellom stegene — ikke en obligatorisk fil:

```
IFC → (ifcopenshell + shapely) → GeoDataFrame/SEDF (SR 25833) → sedf.spatial.to_featurelayer(...)
```

- Steg 1 (`ifc → SEDF`) er rent og uten portal-avhengighet → testbart isolert.
- Steg 2 (`SEDF → AGOL`) holder credentials ute av geometri-logikken.
- GeoJSON er **valgfritt** (`--dump-geojson`): for QA av georeferering før
  publisering, og for at runtime-appen kan laste laget lokalt før portalen er satt
  opp. Ikke et påkrevd mellomsteg.

### Repo-struktur

```
streamBIM/
├─ src/ …                    # eksisterende JS-runtime (eget delprosjekt)
└─ pipeline/
   ├─ pyproject.toml         # ifcopenshell, shapely, arcgis, pytest
   ├─ bim2gis/
   │  ├─ extract.py          # ifc → GeoDataFrame/SEDF (ren, ingen portal)
   │  ├─ georef.py           # lokal XY → UTM33 (map conversion)
   │  ├─ footprints.py       # bygningsfotavtrykk
   │  ├─ spaces.py           # rom (IfcSpace)
   │  ├─ publish.py          # SEDF → AGOL
   │  └─ cli.py              # bim2gis <ifc> --crs 25833 [--dump-geojson] [--publish]
   └─ tests/
```

Python-miljøet er isolert fra Vite-appen; ingen kobling til `node_modules`.

## Georeferering (`georef.py`)

Kjernen i pipelinen. IFC-vertices er i modellens lokale system; vi transformerer
til UTM33.

- **Auto-deteksjon først:** les `IfcMapConversion` + `IfcProjectedCRS` (IFC4).
  Gir `Eastings`, `Northings`, `OrthogonalHeight`, `XAxisAbscissa`/`XAxisOrdinate`
  (rotasjon) og `Scale`. Hvis `IfcProjectedCRS.Name` finnes, valider mot forventet
  EPSG.
- **Fallback (IFC2x3 / manglende map conversion):** eksplisitte parametre
  `--e0 --n0 --rotation --h0` fra prosjektets innmålingspunkt.
- **Ingen gjetting:** pipelinen feiler tydelig hvis verken auto-deteksjon eller
  manuelle parametre finnes.
- Transform: `[E, N] = [E0, N0] + R(θ) · s · [x, y]`.
- Geometri hentes fra ifcopenshell med `USE_WORLD_COORDS`, slik at objektets egen
  plassering i modellen er løst før map conversion.
- Z bæres som attributt/Z-verdi (NN2000), reprosjiseres ikke.

## Geometriuttrekk

### Rom (`spaces.py`)
- `IfcSpace` er typisk `IfcExtrudedAreaSolid`. Vi henter **basisprofilen direkte**
  (2D-polygon ved gulvnivå) framfor å mesh-e hele solidet → renere polygon.
- Attributter: navn, romnummer, etasje (se skjema).

### Fotavtrykk (`footprints.py`)
- Dissolve (`shapely.unary_union`) av etasjens `IfcSlab`-polygoner per bygning →
  ytterkontur. `buffer(0)`-rens + liten `simplify`.
- Fallback: samlet 2D-bounding-outline hvis slabs mangler.
- Ett polygon per bygning i v1 (per etasje kan legges til senere).

Begge går gjennom samme `georef`-transform før de havner i SEDF-et.

## Attributt-skjema — kontrakten mot runtime

Hver feature:

| Felt | Type | Kilde / merknad |
|---|---|---|
| `guid` | string(22) | IFC `GlobalId` — nøkkelen `gotoObject(guid)` bruker |
| `ifc_class` | string | `IfcSpace` / `IfcBuilding` (footprint) |
| `name` | string | `Name` |
| `long_name` | string | `LongName` (romnavn) |
| `room_number` | string | romnummer fra pset hvis finnes |
| `storey` | string | etasjenavn (`IfcBuildingStorey`) |
| `storey_id` | string | etasje-GUID → `gotoFloor` senere |
| `building` | string | `IfcBuilding.Name` |
| `elevation_z` | double | gulvkote (NN2000) |
| `source_ifc` | string | filnavn/modell-id for sporbarhet |

- `guid` er obligatorisk og unik; features uten `GlobalId` droppes (med logglinje).
- Geometri: Polygon, SR 25833.
- Skjemaet er kilden til sannhet for runtime-delprosjektet.

## GUID-verifisering mot StreamBIM

Garanterer at feature-`guid` treffer `gotoObject` *før* vi stoler på laget:

- Pipelinen skriver `guids.txt` for et utvalg (f.eks. 20) GUID-er.
- Selve oppslaget kjøres som en liten JS-snutt i runtime-appen (StreamBIM-API-et er
  nettleser-basert: `connectToChild`/`makeApiRequest`), som logger treff/bom.
- Dokumentert antakelse: IFC `GlobalId` (22-tegns base64) er nøyaktig samme format
  StreamBIM indekserer. Mismatch (f.eks. annen IFC-versjon enn StreamBIM lastet) er
  den største risikoen og fanges eksplisitt tidlig.

## Publisering til ArcGIS Online (`publish.py`)

- `GIS(profile=...)` — autentisering via lagret ArcGIS-profil. Aldri credentials i
  repo (følger `.env`/secrets-konvensjonen).
- `sedf.spatial.to_featurelayer(title, gis=gis, tags=[...])` → hosted feature layer,
  SR 25833.
- **Idempotens:** ved re-kjøring oppdateres eksisterende item
  (overwrite/truncate-append) framfor duplikater — bak flagg; default «lag nytt» med
  tydelig tittel/timestamp.
- Returnerer item-id + URL (logges; input til runtime-delprosjektet).

## Testing

- **Enhetstester (TDD):** `georef`-transformen er ren matematikk → testes mot kjente
  E/N med fast rotasjon/skala. Skjema-mapping testes på små IFC-fixturer.
- **IFC-fixture:** liten modell (én bygning + et par rom) committes for
  deterministiske tester. Ekte prosjekt-IFC holdes utenfor repo.
- **Geometri-QA:** `--dump-geojson` + visuell kartsjekk at fotavtrykk havner riktig
  før publisering.
- Publiseringssteget mockes i tester (ingen ekte AGOL-kall i CI).

## Risiko og åpne punkter

- **GUID-format-mismatch** mellom vår IFC og StreamBIMs indeks — verifiseres tidlig
  (se over).
- **Georeferering mangler i IFC** — krever manuelle params fra innmåling; avklares
  per modell.
- **IfcSpace-geometri varierer** mellom modeller (ikke alltid ren extrude) — fallback
  til mesh-projeksjon kan bli nødvendig; vurderes når vi ser ekte data.
- **AGOL-org/konto og profilnavn** må avklares før publiseringssteget kjøres.
