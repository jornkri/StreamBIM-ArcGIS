# Designdokument — Frontend StreamBIM-bro (ArcGIS som vert)

**Dato:** 2026-06-18
**Status:** Godkjent for implementasjonsplanlegging
**Kontekst:** Se `CLAUDE.md`. BIM2GIS-pipeline er ferdig og merget; dette er
frontend-integrasjonen der ArcGIS er vert og StreamBIM kjøres innebygd.

## Mål for v1

Bruker paner i 2D-kartet, klikker en BIM-feature (tagget med IFC-GUID), og et
inline StreamBIM-panel glir inn og navigerer til/markerer objektet. I tillegg:
et klikk inne i StreamBIM markerer tilsvarende feature i kartet (toveis).

## Beslutninger (fra brainstorming)

| Tema | Valg |
|------|------|
| StreamBIM-tilgang | Delvis/usikker → bygg bak grensesnitt, verifiser mot **mock**, byttbar til ekte |
| 3D-visning | **Inline-panel** (`connectToChild` + `setExpanded`) — ikke eget vindu i v1 |
| Lagkilde | **Konfigurerbar**: mock GeoJSON som standard, ekte FeatureLayer-URL via env |
| Toveis-kobling | **Ja i v1** (`pickedObject` → marker feature i kartet) |
| Auth | **Eksisterende sesjon**; tom `beforeInit`-hook klar for `setAuthToken` senere |
| Arkitektur | **Modulær med eksplisitt bro-grensesnitt** (alternativ A) |

## Verifisert API (streambim-widget-api v3.0.0)

- Koble: `StreamBIM.connectToChild(iframe, callbacks)` → Promise. Etter resolve
  brukes metodene på proxy-objektet **`StreamBIM.API.*`** (alle returnerer Promise).
- iframe-URL bruker hash-routing:
  `https://app.streambim.com/webapp/default/#/viewer?projectId=<id>&embedded=true`
  (NB: korrigerer path-formatet i nåværende scaffold-`main.js`).
- Callbacks (2. arg): `pickedObject({guid, point?})`, `cameraChanged`,
  `floorChanged`, `spacesChanged`, `beforeInit()`.
- Relevante metoder: `setExpanded(bool)`, `gotoObject(guid)`, `highlightObject(guid)`,
  `deHighlightAllObjects()`, `setAuthToken(token)` (i `beforeInit` ved behov).
- Feil: promises rejectes med `{ code, detail }`,
  `code ∈ invalid | notFound | unknown | unauthorized | notAllowed`.

## Arkitektur & moduler

```
index.html
  #viewDiv (kart)   #bimPanel > iframe#bimFrame (StreamBIM)

src/config.js              import.meta.env → { layer:{kind,url}, streambim:{projectId,baseUrl}, useMockBridge }
src/map.js                 createMap(config) → { view, onFeatureClick(cb), highlightFeatureByGuid(guid) }
src/streambim/bridge.js    createBridge(frame, config, callbacks) → ekte connectToChild-bro
src/streambim/mockBridge.js createMockBridge(callbacks) → samme grensesnitt, logger kall
src/streambim/index.js     velger ekte vs mock ut fra config.useMockBridge
src/main.js                tynn wiring (kart-klikk ↔ bro-callback)
```

### Bro-grensesnitt (likt for mock og ekte)

```
createBridge(frame, config, callbacks) → Promise<{
  open(guid): Promise<void>    // setExpanded(true) + gotoObject(guid) + highlightObject(guid)
  close(): Promise<void>       // deHighlightAllObjects() + setExpanded(false)
}>
callbacks: { pickedObject({guid, point}), beforeInit() }   // beforeInit tom i v1
```

### Kart-grensesnitt

```
createMap(config) → {
  view,
  onFeatureClick(cb)            // hitTest → graphic m/ guid → cb(guid)
  highlightFeatureByGuid(guid)  // O(1)-oppslag i guid→graphic-indeks → view.highlight + pan
}
```

## Dataflyt

**Kart → StreamBIM:**
```
view.on('click') → hitTest → graphic m/ guid-attributt
  → bridge.open(guid): setExpanded(true) → gotoObject(guid) → highlightObject(guid)
  → panel.classList.add('open')
```

**StreamBIM → kart (toveis):**
```
callbacks.pickedObject({guid}) → map.highlightFeatureByGuid(guid)
  → oppslag i in-memory Map<guid,graphic> (bygd ved lag-last via queryFeatures)
  → view.highlight(graphic) + valgfri pan
```

## Feilhåndtering

- Bro-promises rejectes med `{ code, detail }`. `bridge.open` fanger/logger;
  `notFound` → diskret melding «objekt ikke i modellen», ikke krasj.
- Klikk uten guid-attributt → ignoreres stille.
- `connectToChild` feiler/timer ut → panel viser feilmelding, kart-siden fungerer videre.
- Manglende env (projectId/baseUrl) → fall tilbake til mock-bro med console-advarsel.

## Testing

- **Enhet (Vitest):** `config.js` (env→config), `mockBridge` (kall-rekkefølge i
  `open`/`close`), `guid→graphic`-indeks + `highlightFeatureByGuid`. Ren logikk, ingen DOM/ArcGIS.
- **Bro-kontraktstest:** delt grensesnitt-assertion for mock og ekte bro.
- **Manuell/røyk:** `npm run dev` → mock-bro logger `open(guid)`; simulert
  `pickedObject` markerer feature. Byttes til ekte via env.
- ArcGIS `MapView`/`FeatureLayer` mockes ikke; holdes bak `map.js`, dekkes manuelt.

## Konfigurasjon (.env)

Eksisterende `.env.example` utvides med:
```
VITE_USE_MOCK_BRIDGE=true          # false når embed er whitelistet
VITE_LAYER_KIND=geojson            # eller 'featurelayer'
VITE_LAYER_URL=                    # ekte FeatureLayer-URL når den finnes
# VITE_STREAMBIM_PROJECT_ID / VITE_STREAMBIM_BASE_URL finnes allerede
```
Mock GeoJSON-features (med `guid`) ligger som en lokal fil i `src/` (ikke env).

## CRS

`MapView.spatialReference` settes eksplisitt (EPSG:25832/25833 iht. prosjekt) for å
unngå utilsiktet Web Mercator-reprojisering. Mock-GeoJSON legges i samme CRS.

## Avgrensning (ikke i v1)

- Eget vindu (`connectToWindow`) — pluggbar visningsstrategi vokser vi inn i senere.
- OpenID Connect / `setAuthToken` — hook forberedt, ikke implementert.
- Avansert kart-symbologi/popup utover markering.
