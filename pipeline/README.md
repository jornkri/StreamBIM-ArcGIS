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
