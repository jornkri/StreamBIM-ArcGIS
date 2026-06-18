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