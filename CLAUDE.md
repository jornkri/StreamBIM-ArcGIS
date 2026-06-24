# CLAUDE.md â€” Stream BIM Ã— ArcGIS/Esri

> Delt prosjektkontekst for Claude Code og Cowork. Ligger i Git-repoet og synkes
> mellom hjemme-PC (Windows) og kontor-Mac. Dette er kilden til sannhet for
> prosjektets mÃ¥l, arkitektur og konvensjoner.

## MÃ¥l

Bygge en integrasjon der **ArcGIS er verten**. Brukeren paner rundt i et 2D-kart
(ArcGIS/Esri, med kartdata fra bl.a. Geodata Online), finner et BIM-objekt i kartet,
klikker pÃ¥ det (eller en GUI-knapp), og da Ã¥pner StreamBIMs 3D-visning seg og
navigerer til/markerer det valgte objektet.

## Arkitektur (ArcGIS som vert / embedded-modus)

ArcGIS-appen er hovedsiden. StreamBIM kjÃ¸res innebygd og styres derfra via
`streambim-widget-api` (promise-basert; v3 har metodene under `StreamBIM.API.*`).

To varianter for Â«3D-vinduet som Ã¥pner segÂ»:
- **Inline-panel** â€” StreamBIM i en `<iframe ... ?embedded=true>`. Koble med
  `connectToChild(iframe, callbacks)`. Ekspander/kollaps panelet med `setExpanded(true|false)`.
- **Eget vindu** â€” Ã¥pne StreamBIM i et separat vindu og koble med
  `connectToWindow(window, url, callbacks)` (v3). NÃ¦rmest bokstavelig Â«vinduet Ã¥pner segÂ».

### Run-time-flyt

```
ArcGIS 2D MapView (vert)
   |  bruker paner og klikker en feature
   |  feature bÃ¦rer StreamBIM IFC-GUID som attributt
   v
les guid fra featuren
   |
   +--> StreamBIM.API.setExpanded(true)        // eller connectToWindow(...)
   +--> StreamBIM.API.gotoObject(guid)         // naviger kamera til objektet
   +--> StreamBIM.API.highlightObject(guid)    // marker/velg objektet
```

Valgfri toveis kobling: `pickedObject({ guid, point })` fra StreamBIM kan markere
tilsvarende feature i ArcGIS-kartet.

### Sentrale API-metoder vi bygger pÃ¥ (StreamBIM.API.*)
- `gotoObject(guid)` â€” naviger kamera til objekt. `gotoSpace(guid)`, `gotoFloor(floorId)`.
- `highlightObject(guid)` / `deHighlightAllObjects()` â€” marker/avmarker.
- `setExpanded(bool)` / `setShowExpandButton(bool)` â€” styr panel/GUI-knapp.
- `setCameraState(state)` / `setCameraPosition([x,y,z])` / `applyViewpoint(vp)`.
- `findObjects({ key, value, limit })` â€” finn GUID-er via property-filter.
- `getObjectInfo(guid)` â€” full IFC-objektinfo/properties.
- `getMapImage({ width, height, resolution })` â€” oversiktsbilde fra StreamBIM (resolution i m/px).
- Callbacks (2. arg til connect): `pickedObject({guid, point})`, `cameraChanged`,
  `floorChanged`, `spacesChanged`, `beforeInit`.
- Feil: promises rejectes med `{ code, detail }`,
  `code âˆˆ invalid | notFound | unknown | unauthorized | notAllowed`.
- `setAuthToken(token)` i `beforeInit` hvis vi ikke baserer oss pÃ¥ eksisterende sesjon.

### Forutsetninger / oppsett hos StreamBIM
- Widgets/embeds **mÃ¥ whitelistes og aktiveres per prosjekt** â€” kontakt support@rendra.io.
- Auth ved behov: OpenID Connect (StreamBIM Ã¥pner vÃ¥rt login i popup, persisterer token),
  eller `setAuthToken`.

## KRITISK forutsetning: GUID-tagget feature layer i GIS

Siden ArcGIS er vert, hviler hele flyten pÃ¥ at kartet allerede har geolokaliserte
features som representerer BIM-objektene, **hver tagget med StreamBIM IFC-GUID** som
attributt. Lenken er: `klikket feature â†’ GUID â†’ gotoObject(guid)`.

Det betyr at vi mÃ¥ publisere BIM-objektene (eller et utvalg â€” fotavtrykk, rom,
utvalgte systemer) som et feature layer **fÃ¸r** run-time. Dette er BIM2GIS-/IFC-ingest-
arbeidet:
- Hent geometri + IFC-GUID med ifcopenshell eller FME.
- Plasser via `IfcMapConversion` / shared coordinates til projisert CRS.
- Publiser som ArcGIS feature layer med `guid` som attributt (+ navn, type, etasje o.l.).

**Konsekvens:** koordinattransformasjonen skjer i **build-time** (plassering av features),
ikke i run-time. Selve klikkâ†’kommando-flyten trenger bare GUID-en, ingen koordinatkonvertering.

## Koordinatsystemer

- **Horisontalt:** EUREF89 UTM sone 32 (EPSG:25832) eller 33 (EPSG:25833). NTM-soner
  kan vÃ¦re aktuelt for enkelte SVV-prosjekter.
- **Vertikalt:** NN2000.
- Avklar tidlig hvilket datum/sone hver modell er levert i â€” ikke anta.
- I ArcGIS: sett kartets `spatialReference` eksplisitt; unngÃ¥ utilsiktet reprojisering
  til Web Mercator (EPSG:3857) som Ã¸delegger nÃ¸yaktigheten.

## Teknisk stack
- **Kart/vert:** ArcGIS Maps SDK for JavaScript (`@arcgis/core`). 2D `MapView`.
- **BIM-bro:** `streambim-widget-api` (npm; v3, `StreamBIM.API.*`). Ingen offisiell CDN â€”
  bundle den minifiserte filen selv eller importer som modul.
- **BIM2GIS-pipeline:** ifcopenshell / FME for geometri + GUID-uttrekk.
- **Build/dev:** Vite + JavaScript. Hold konsistent pÃ¥ begge maskiner.
- Ressurslenker:
  - StreamBIM: https://streambim.com/nb-no/
  - streambim-widget-api: https://github.com/streambim/streambim-widget-api
  - ArcGIS Developers: https://developers.arcgis.com/
  - Geodata Online dokumentasjon: https://dokumentasjon.geodataonline.no/

## Datakilder
- **Geodata Online** â€” norske basiskart og fagdata. Avklar tilgang/abonnement og
  hvilke tjenester (vektor/raster) som skal konsumeres.
- **ArcGIS/Esri** â€” feature layers (inkl. det GUID-taggede BIM-laget), basemaps.

## Konvensjoner
- **SprÃ¥k:** norsk i kommunikasjon, kommentarer og dokumentasjon. Kode/identifikatorer
  pÃ¥ engelsk der det er naturlig.
- **Git over alt annet:** ingen OneDrive over repo-mappa. CLAUDE.md og evt. Cursor-regler
  bor i repoet for konsistens mellom maskiner.
- Hemmeligheter (API-nÃ¸kler, klient-ID-er, tokens) utenfor repo â€” bruk `.env` + `.gitignore`.

## Ã…pne spÃ¸rsmÃ¥l / beslutninger som gjenstÃ¥r
- [x] Inline-panel (`setExpanded`) eller eget vindu (`connectToWindow`) for 3D-visningen? â€” **Inline-panel** (`connectToChild` + `setExpanded`) i v1.
- [ ] Hvilke BIM-objekter skal eksponeres i kartet (alle / fotavtrykk / rom / systemer)?
- [ ] Hvordan genereres og vedlikeholdes det GUID-taggede feature layer-et (ifcopenshell vs FME)?
- [x] Hvilket CRS per prosjekt (UTM32/33 vs NTM), og hÃ¥ndtering av flere modeller? â€” v1 lÃ¥st til **EPSG:25833** (env-overstyrbar via `VITE_MAP_WKID`); flere modeller/NTM gjenstÃ¥r.
- [ ] Trenger vi OpenID Connect-auth / `setAuthToken`, og mot hvilken identity provider?
- [x] Hvilke Geodata Online-tjenester, og under hvilken lisens? â€” v1 bruker **GeocacheKanvas** vector tiles (offentlig, ingen token, wkid 25833). Ãˆvrige fagdata/lisens gjenstÃ¥r.
- [ ] Whitelisting av embed hos Rendra â€” hvem eier den dialogen?
- [x] Toveis kobling (StreamBIM-klikk â†’ marker feature i kartet) i v1, eller senere? â€” **levert i v1** (`pickedObject({guid})` â†’ `highlightFeatureByGuid`).

## Arbeidsform med Claude Code
- Les denne fila ved start av hver Ã¸kt. Oppdater Â«Ã…pne spÃ¸rsmÃ¥lÂ» nÃ¥r beslutninger tas.
- SpÃ¸r fÃ¸r irreversible ting (sletting, force-push, endring av delt config).