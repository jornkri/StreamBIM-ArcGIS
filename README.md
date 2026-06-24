# StreamBIM x ArcGIS

Integrasjon der **ArcGIS er verten**: bruker paner i et 2D-kart, klikker en
BIM-feature (tagget med IFC-GUID), og StreamBIMs 3D-visning apner seg og
navigerer til objektet.

Se `CLAUDE.md` for mal, arkitektur, koordinatsystemer og apne beslutninger.

## Kom i gang

```bash
npm install
cp .env.example .env   # fyll inn verdier (gjores automatisk av setup-skriptet)
npm run dev
```

## Stack
- ArcGIS Maps SDK for JavaScript (`@arcgis/core`), 2D MapView
- `streambim-widget-api` (v3, `StreamBIM.API.*`)
- Vite + JavaScript

## Konvensjoner
- Repoet skal ligge **utenfor OneDrive**. Synk mellom maskiner via Git-remote.
- Hemmeligheter i `.env` (aldri committet). Se `.env.example`.

## Frontend (ArcGIS-vert + StreamBIM)

    npm install
    cp .env.example .env   # juster ved behov
    npm run dev

Som standard kjører appen med mock StreamBIM-bro og et lokalt GeoJSON-lag
(`public/mock-features.geojson`). Klikk en feature → mock-broen logger `open(guid)`
og panelet glir inn. Sett `VITE_USE_MOCK_BRIDGE=false` + reelle StreamBIM-verdier
når embed er whitelistet av Rendra, og `VITE_LAYER_*` for ekte feature layer.

Bakgrunnskartet er Geodata Online GeocacheKanvas (vector tiles) i EPSG:25833.
MapView får CRS satt eksplisitt (`VITE_MAP_WKID`, standard 25833) for å unngå
utilsiktet reprojisering til Web Mercator. GeoJSON-mocken er i WGS84 og
reprojiseres automatisk til view-CRS. Overstyr basemap med `VITE_BASEMAP_URL`.

Tester: `npm test`.
