# Frontend StreamBIM-bro Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ArcGIS som vert med innebygd StreamBIM-panel: klikk en GUID-tagget feature → panelet glir inn og navigerer til objektet; klikk i StreamBIM → marker feature i kartet (toveis).

**Architecture:** Modulær med eksplisitt bro-grensesnitt. `config.js` leser env. `map.js` bygger MapView og en `guid→graphic`-indeks. `streambim/`-broen finnes i mock- og ekte-variant bak samme signatur, valgt av config. `main.js` er tynn wiring mellom kart og bro.

**Tech Stack:** Vite, vanilla ES-moduler (JS), `@arcgis/core` (MapView, GeoJSONLayer/FeatureLayer), `streambim-widget-api` v3, Vitest for enhetstester.

## Global Constraints

- Språk: norsk i kommentarer/dokumentasjon; engelske identifikatorer.
- Hemmeligheter kun i `.env` (aldri committes); `.env.example` holdes oppdatert.
- CRS settes eksplisitt på MapView (EPSG:25832/25833) — unngå Web Mercator-drift.
- streambim-widget-api v3: koble med `StreamBIM.connectToChild(iframe, callbacks)`, bruk metoder på `StreamBIM.API.*` etter resolve.
- iframe-URL: `${baseUrl}/webapp/default/#/viewer?projectId=<id>&embedded=true`.
- Bro-feil: promises rejectes med `{ code, detail }`, `code ∈ invalid|notFound|unknown|unauthorized|notAllowed`.
- Bro-grensesnitt (mock og ekte deler signatur): `createXBridge(frame, config, callbacks) → Promise<{ open(guid), close() }>`.
- Felles attributtnavn for IFC-GUID: `config.guidField` (default `'guid'`).

---

### Task 1: Testoppsett + `config.js`

**Files:**
- Modify: `package.json` (legg til vitest + test-script)
- Create: `vitest.config.js`
- Create: `src/config.js`
- Test: `src/config.test.js`

**Interfaces:**
- Consumes: ingenting.
- Produces: `loadConfig(env) → { useMockBridge: boolean, layer: {kind: 'geojson'|'featurelayer', url: string}, streambim: {projectId: string, baseUrl: string}, guidField: string }`

- [ ] **Step 1: Installer Vitest**

Run: `npm install -D vitest`
Expected: vitest legges til i devDependencies, exit 0.

- [ ] **Step 2: Legg til test-script i package.json**

I `package.json` `"scripts"`, legg til:

```json
    "test": "vitest run",
    "test:watch": "vitest"
```

- [ ] **Step 3: Opprett vitest.config.js**

```js
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    include: ['src/**/*.test.js'],
  },
});
```

- [ ] **Step 4: Skriv failing test for loadConfig**

`src/config.test.js`:

```js
import { describe, it, expect } from 'vitest';
import { loadConfig } from './config.js';

describe('loadConfig', () => {
  it('bruker mock-bro som standard når VITE_USE_MOCK_BRIDGE ikke er satt', () => {
    const cfg = loadConfig({});
    expect(cfg.useMockBridge).toBe(true);
    expect(cfg.layer.kind).toBe('geojson');
    expect(cfg.layer.url).toBe('/mock-features.geojson');
    expect(cfg.streambim.baseUrl).toBe('https://app.streambim.com');
    expect(cfg.guidField).toBe('guid');
  });

  it('slår av mock-bro kun ved eksplisitt "false"', () => {
    expect(loadConfig({ VITE_USE_MOCK_BRIDGE: 'false' }).useMockBridge).toBe(false);
    expect(loadConfig({ VITE_USE_MOCK_BRIDGE: 'true' }).useMockBridge).toBe(true);
  });

  it('leser ekte lag- og streambim-verdier fra env', () => {
    const cfg = loadConfig({
      VITE_LAYER_KIND: 'featurelayer',
      VITE_LAYER_URL: 'https://services.arcgis.com/x/FeatureServer/0',
      VITE_STREAMBIM_PROJECT_ID: 'p123',
      VITE_STREAMBIM_BASE_URL: 'https://example.streambim.com',
    });
    expect(cfg.layer.kind).toBe('featurelayer');
    expect(cfg.layer.url).toBe('https://services.arcgis.com/x/FeatureServer/0');
    expect(cfg.streambim.projectId).toBe('p123');
    expect(cfg.streambim.baseUrl).toBe('https://example.streambim.com');
  });
});
```

- [ ] **Step 5: Kjør testen og bekreft at den feiler**

Run: `npm test`
Expected: FAIL — `loadConfig` finnes ikke / `src/config.js` mangler.

- [ ] **Step 6: Implementer config.js**

`src/config.js`:

```js
// Leser Vite-miljøvariabler og normaliserer til ett config-objekt.
// Tar env som argument slik at det er testbart uten import.meta.env.
export function loadConfig(env = import.meta.env) {
  return {
    // Mock-bro brukes med mindre eksplisitt avslått (embed ikke whitelistet enda).
    useMockBridge: env.VITE_USE_MOCK_BRIDGE !== 'false',
    layer: {
      kind: env.VITE_LAYER_KIND || 'geojson',
      url: env.VITE_LAYER_URL || '/mock-features.geojson',
    },
    streambim: {
      projectId: env.VITE_STREAMBIM_PROJECT_ID || '',
      baseUrl: env.VITE_STREAMBIM_BASE_URL || 'https://app.streambim.com',
    },
    guidField: 'guid',
  };
}
```

- [ ] **Step 7: Kjør testen og bekreft at den passerer**

Run: `npm test`
Expected: PASS (3 tester).

- [ ] **Step 8: Commit**

```bash
git add package.json package-lock.json vitest.config.js src/config.js src/config.test.js
git commit -m "Legg til Vitest-oppsett og config-modul"
```

---

### Task 2: Mock-bro (`mockBridge.js`)

**Files:**
- Create: `src/streambim/mockBridge.js`
- Test: `src/streambim/mockBridge.test.js`

**Interfaces:**
- Consumes: bro-signatur fra Global Constraints.
- Produces: `createMockBridge(frame, config, callbacks) → Promise<{ open(guid), close(), _calls: Array, _simulatePick(guid) }>`. `_calls` logger `[metode, ...args]` i rekkefølge; `_simulatePick(guid)` kaller `callbacks.pickedObject({guid})`.

- [ ] **Step 1: Skriv failing test**

`src/streambim/mockBridge.test.js`:

```js
import { describe, it, expect, vi } from 'vitest';
import { createMockBridge } from './mockBridge.js';

describe('createMockBridge', () => {
  it('open logger setExpanded(true), gotoObject, highlightObject i rekkefølge', async () => {
    const bridge = await createMockBridge(null, {}, {});
    await bridge.open('GUID-1');
    expect(bridge._calls).toEqual([
      ['setExpanded', true],
      ['gotoObject', 'GUID-1'],
      ['highlightObject', 'GUID-1'],
    ]);
  });

  it('close logger deHighlightAllObjects og setExpanded(false)', async () => {
    const bridge = await createMockBridge(null, {}, {});
    await bridge.close();
    expect(bridge._calls).toEqual([
      ['deHighlightAllObjects'],
      ['setExpanded', false],
    ]);
  });

  it('_simulatePick videresender til pickedObject-callback', async () => {
    const pickedObject = vi.fn();
    const bridge = await createMockBridge(null, {}, { pickedObject });
    bridge._simulatePick('GUID-9');
    expect(pickedObject).toHaveBeenCalledWith({ guid: 'GUID-9' });
  });
});
```

- [ ] **Step 2: Kjør testen og bekreft at den feiler**

Run: `npm test src/streambim/mockBridge.test.js`
Expected: FAIL — modulen finnes ikke.

- [ ] **Step 3: Implementer mockBridge.js**

`src/streambim/mockBridge.js`:

```js
// Mock-variant av StreamBIM-broen. Samme signatur og grensesnitt som ekte bro,
// men kaller ikke noen ekte viewer — logger kall og kan simulere pickedObject.
// Brukes til å verifisere klikk→open- og pickedObject→marker-flyten uten whitelistet embed.
export async function createMockBridge(frame, config, callbacks = {}) {
  const _calls = [];
  return {
    async open(guid) {
      _calls.push(['setExpanded', true]);
      _calls.push(['gotoObject', guid]);
      _calls.push(['highlightObject', guid]);
      console.info('[mockBridge] open', guid);
    },
    async close() {
      _calls.push(['deHighlightAllObjects']);
      _calls.push(['setExpanded', false]);
      console.info('[mockBridge] close');
    },
    _calls,
    _simulatePick(guid) {
      callbacks.pickedObject?.({ guid });
    },
  };
}
```

- [ ] **Step 4: Kjør testen og bekreft at den passerer**

Run: `npm test src/streambim/mockBridge.test.js`
Expected: PASS (3 tester).

- [ ] **Step 5: Commit**

```bash
git add src/streambim/mockBridge.js src/streambim/mockBridge.test.js
git commit -m "Legg til mock StreamBIM-bro"
```

---

### Task 3: Ekte bro (`bridge.js`)

**Files:**
- Create: `src/streambim/bridge.js`
- Test: `src/streambim/bridge.test.js`

**Interfaces:**
- Consumes: `streambim-widget-api` default-eksport (`StreamBIM.connectToChild`, `StreamBIM.API`); bro-signatur fra Global Constraints.
- Produces: `createBridge(frame, config, callbacks) → Promise<{ open(guid), close() }>`. Setter `frame.src`, kaller `connectToChild`, og bruker `StreamBIM.API.*`.

- [ ] **Step 1: Skriv failing test (med mocket streambim-widget-api)**

`src/streambim/bridge.test.js`:

```js
import { describe, it, expect, vi, beforeEach } from 'vitest';

const api = {
  setExpanded: vi.fn().mockResolvedValue(true),
  gotoObject: vi.fn().mockResolvedValue(true),
  highlightObject: vi.fn().mockResolvedValue(true),
  deHighlightAllObjects: vi.fn().mockResolvedValue(true),
};
const connectToChild = vi.fn().mockResolvedValue(undefined);

vi.mock('streambim-widget-api', () => ({
  default: { connectToChild, get API() { return api; } },
}));

import { createBridge } from './bridge.js';

const config = { streambim: { baseUrl: 'https://app.streambim.com', projectId: 'p1' } };

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockClear());
  connectToChild.mockClear();
});

describe('createBridge', () => {
  it('setter iframe-src med hash-routing og embedded=true', async () => {
    const frame = {};
    await createBridge(frame, config, {});
    expect(frame.src).toBe('https://app.streambim.com/webapp/default/#/viewer?projectId=p1&embedded=true');
  });

  it('connectToChild kalles med frame og callbacks', async () => {
    const frame = {};
    const cb = { pickedObject: () => {} };
    await createBridge(frame, config, cb);
    expect(connectToChild).toHaveBeenCalledTimes(1);
    expect(connectToChild.mock.calls[0][0]).toBe(frame);
  });

  it('open kaller setExpanded(true), gotoObject, highlightObject', async () => {
    const bridge = await createBridge({}, config, {});
    await bridge.open('GUID-1');
    expect(api.setExpanded).toHaveBeenCalledWith(true);
    expect(api.gotoObject).toHaveBeenCalledWith('GUID-1');
    expect(api.highlightObject).toHaveBeenCalledWith('GUID-1');
  });

  it('close kaller deHighlightAllObjects og setExpanded(false)', async () => {
    const bridge = await createBridge({}, config, {});
    await bridge.close();
    expect(api.deHighlightAllObjects).toHaveBeenCalled();
    expect(api.setExpanded).toHaveBeenCalledWith(false);
  });
});
```

- [ ] **Step 2: Kjør testen og bekreft at den feiler**

Run: `npm test src/streambim/bridge.test.js`
Expected: FAIL — `bridge.js` finnes ikke.

- [ ] **Step 3: Implementer bridge.js**

`src/streambim/bridge.js`:

```js
// Ekte StreamBIM-bro: kobler en iframe via connectToChild og styrer vieweren
// gjennom StreamBIM.API. Samme grensesnitt som mockBridge.
import StreamBIM from 'streambim-widget-api';

export async function createBridge(frame, config, callbacks = {}) {
  const { baseUrl, projectId } = config.streambim;
  frame.src = `${baseUrl}/webapp/default/#/viewer?projectId=${projectId}&embedded=true`;

  await StreamBIM.connectToChild(frame, {
    // beforeInit står tom i v1 (eksisterende sesjon). Her kan setAuthToken legges senere.
    beforeInit: callbacks.beforeInit ?? (() => {}),
    pickedObject: callbacks.pickedObject ?? (() => {}),
  });

  const api = StreamBIM.API;
  return {
    async open(guid) {
      await api.setExpanded(true);
      await api.gotoObject(guid);
      await api.highlightObject(guid);
    },
    async close() {
      await api.deHighlightAllObjects();
      await api.setExpanded(false);
    },
  };
}
```

- [ ] **Step 4: Kjør testen og bekreft at den passerer**

Run: `npm test src/streambim/bridge.test.js`
Expected: PASS (4 tester).

- [ ] **Step 5: Commit**

```bash
git add src/streambim/bridge.js src/streambim/bridge.test.js
git commit -m "Legg til ekte StreamBIM-bro (connectToChild)"
```

---

### Task 4: Bro-velger (`streambim/index.js`)

**Files:**
- Create: `src/streambim/index.js`
- Test: `src/streambim/index.test.js`

**Interfaces:**
- Consumes: `createBridge`, `createMockBridge`, `config.useMockBridge`.
- Produces: `selectBridgeFactory(config) → factory` der factory har signatur `(frame, config, callbacks) → Promise<{open, close}>`.

- [ ] **Step 1: Skriv failing test**

`src/streambim/index.test.js`:

```js
import { describe, it, expect } from 'vitest';
import { selectBridgeFactory } from './index.js';
import { createMockBridge } from './mockBridge.js';
import { createBridge } from './bridge.js';

describe('selectBridgeFactory', () => {
  it('velger mock-bro når useMockBridge er true', () => {
    expect(selectBridgeFactory({ useMockBridge: true })).toBe(createMockBridge);
  });

  it('velger ekte bro når useMockBridge er false', () => {
    expect(selectBridgeFactory({ useMockBridge: false })).toBe(createBridge);
  });
});
```

- [ ] **Step 2: Kjør testen og bekreft at den feiler**

Run: `npm test src/streambim/index.test.js`
Expected: FAIL — `selectBridgeFactory` finnes ikke.

- [ ] **Step 3: Implementer index.js**

`src/streambim/index.js`:

```js
// Velger bro-implementasjon ut fra config. Begge fabrikker deler signaturen
// (frame, config, callbacks) → Promise<{ open, close }>.
import { createBridge } from './bridge.js';
import { createMockBridge } from './mockBridge.js';

export function selectBridgeFactory(config) {
  return config.useMockBridge ? createMockBridge : createBridge;
}
```

- [ ] **Step 4: Kjør testen og bekreft at den passerer**

Run: `npm test src/streambim/index.test.js`
Expected: PASS (2 tester).

- [ ] **Step 5: Commit**

```bash
git add src/streambim/index.js src/streambim/index.test.js
git commit -m "Legg til bro-velger (mock vs ekte)"
```

---

### Task 5: GUID-indeks-hjelpere (`map/guidIndex.js`)

**Files:**
- Create: `src/map/guidIndex.js`
- Test: `src/map/guidIndex.test.js`

**Interfaces:**
- Consumes: liste av features med `attributes`-objekt.
- Produces: `buildGuidIndex(features, guidField) → Map<guid, feature>`; `findFeatureByGuid(index, guid) → feature|null`.

- [ ] **Step 1: Skriv failing test**

`src/map/guidIndex.test.js`:

```js
import { describe, it, expect } from 'vitest';
import { buildGuidIndex, findFeatureByGuid } from './guidIndex.js';

const features = [
  { attributes: { guid: 'A', name: 'Dør' } },
  { attributes: { guid: 'B', name: 'Vegg' } },
  { attributes: { name: 'Uten guid' } },
];

describe('buildGuidIndex', () => {
  it('indekserer features på guid og hopper over de uten', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(index.size).toBe(2);
    expect(index.get('A').attributes.name).toBe('Dør');
  });
});

describe('findFeatureByGuid', () => {
  it('returnerer feature ved treff', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(findFeatureByGuid(index, 'B').attributes.name).toBe('Vegg');
  });

  it('returnerer null ved bom', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(findFeatureByGuid(index, 'Z')).toBeNull();
  });
});
```

- [ ] **Step 2: Kjør testen og bekreft at den feiler**

Run: `npm test src/map/guidIndex.test.js`
Expected: FAIL — modulen finnes ikke.

- [ ] **Step 3: Implementer guidIndex.js**

`src/map/guidIndex.js`:

```js
// Bygger og slår opp i en in-memory indeks fra IFC-GUID til feature/graphic,
// slik at pickedObject→marker-i-kart blir et O(1)-oppslag uten ny spørring.
export function buildGuidIndex(features, guidField) {
  const index = new Map();
  for (const feature of features) {
    const guid = feature.attributes?.[guidField];
    if (guid) index.set(guid, feature);
  }
  return index;
}

export function findFeatureByGuid(index, guid) {
  return index.get(guid) ?? null;
}
```

- [ ] **Step 4: Kjør testen og bekreft at den passerer**

Run: `npm test src/map/guidIndex.test.js`
Expected: PASS (3 tester).

- [ ] **Step 5: Commit**

```bash
git add src/map/guidIndex.js src/map/guidIndex.test.js
git commit -m "Legg til guid→graphic-indekshjelpere"
```

---

### Task 6: Kart-modul (`map.js`)

**Files:**
- Create: `src/map.js`
- Create: `public/mock-features.geojson`

**Interfaces:**
- Consumes: `@arcgis/core` (Map, MapView, SpatialReference, GeoJSONLayer, FeatureLayer); `buildGuidIndex`, `findFeatureByGuid` fra `./map/guidIndex.js`; config-objekt.
- Produces: `createMap(config) → Promise<{ view, layer, onFeatureClick(cb), highlightFeatureByGuid(guid) }>`. `onFeatureClick(cb)` kaller `cb(guid)` ved klikk på feature med guid-attributt. `highlightFeatureByGuid(guid)` markerer og panorerer til tilsvarende feature.

Ingen enhetstest (ArcGIS-avhengig); dekkes av røyktesten i Task 8. Ren oppslagslogikk er allerede testet i Task 5.

- [ ] **Step 1: Opprett mock-lag**

`public/mock-features.geojson` (WGS84-koordinater nær Oslo for enkel visning; bytt CRS for ekte prosjekt):

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "properties": { "guid": "GUID-DOOR-001", "name": "Inngangsdør", "type": "IfcDoor" },
      "geometry": { "type": "Point", "coordinates": [10.7522, 59.9120] }
    },
    {
      "type": "Feature",
      "properties": { "guid": "GUID-WALL-002", "name": "Yttervegg nord", "type": "IfcWall" },
      "geometry": { "type": "Point", "coordinates": [10.7531, 59.9126] }
    },
    {
      "type": "Feature",
      "properties": { "guid": "GUID-SPACE-003", "name": "Rom 101", "type": "IfcSpace" },
      "geometry": { "type": "Point", "coordinates": [10.7515, 59.9131] }
    }
  ]
}
```

- [ ] **Step 2: Implementer map.js**

`src/map.js`:

```js
// Bygger ArcGIS MapView og det GUID-taggede laget (mock GeoJSON eller ekte FeatureLayer).
// Eksponerer klikk→guid og guid→marker-i-kart for toveis-koblingen.
import Map from '@arcgis/core/Map.js';
import MapView from '@arcgis/core/views/MapView.js';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer.js';
import FeatureLayer from '@arcgis/core/layers/FeatureLayer.js';
import { buildGuidIndex, findFeatureByGuid } from './map/guidIndex.js';

function createLayer(config) {
  if (config.layer.kind === 'featurelayer') {
    return new FeatureLayer({ url: config.layer.url });
  }
  return new GeoJSONLayer({ url: config.layer.url });
}

export async function createMap(config) {
  const layer = createLayer(config);
  const map = new Map({ basemap: 'topo-vector', layers: [layer] });

  const view = new MapView({
    container: 'viewDiv',
    map,
    center: [10.7522, 59.912],
    zoom: 16,
    // Sett CRS eksplisitt for ekte prosjekt (EPSG:25832/25833):
    // spatialReference: new SpatialReference({ wkid: 25832 }),
  });

  await view.when();
  const layerView = await view.whenLayerView(layer);

  // Bygg guid→graphic-indeks når laget er ferdig lastet.
  let index = new Map();
  async function refreshIndex() {
    const { features } = await layerView.queryFeatures();
    index = buildGuidIndex(features, config.guidField);
  }
  await refreshIndex();

  let highlightHandle = null;

  return {
    view,
    layer,
    onFeatureClick(cb) {
      view.on('click', async (event) => {
        const { results } = await view.hitTest(event);
        const hit = results.find((r) => r.graphic?.attributes?.[config.guidField]);
        if (!hit) return;
        cb(hit.graphic.attributes[config.guidField]);
      });
    },
    highlightFeatureByGuid(guid) {
      const feature = findFeatureByGuid(index, guid);
      if (!feature) {
        console.warn('[map] fant ingen feature for guid', guid);
        return;
      }
      highlightHandle?.remove();
      highlightHandle = layerView.highlight(feature);
      view.goTo({ target: feature.geometry, scale: view.scale });
    },
  };
}
```

- [ ] **Step 3: Verifiser bygg**

Run: `npm run build`
Expected: Vite-bygg fullfører uten import-/syntaksfeil (exit 0).

- [ ] **Step 4: Commit**

```bash
git add src/map.js public/mock-features.geojson
git commit -m "Legg til kart-modul med GUID-indeks og toveis-markering"
```

---

### Task 7: Wiring i `main.js` + env

**Files:**
- Modify: `src/main.js` (erstatt scaffold)
- Modify: `.env.example`

**Interfaces:**
- Consumes: `loadConfig`, `createMap`, `selectBridgeFactory`.
- Produces: kjørende app — wiring av kart-klikk → bridge.open og pickedObject → map.highlightFeatureByGuid.

- [ ] **Step 1: Erstatt src/main.js**

`src/main.js`:

```js
// ArcGIS som vert. Tynn wiring: kart-klikk → StreamBIM-bro (gotoObject/highlight),
// og StreamBIM-klikk (pickedObject) → marker feature i kartet. Se CLAUDE.md.
import { loadConfig } from './config.js';
import { createMap } from './map.js';
import { selectBridgeFactory } from './streambim/index.js';

const config = loadConfig();
const panel = document.getElementById('bimPanel');
const frame = document.getElementById('bimFrame');

const map = await createMap(config);

let bridge = null;
const createBridge = selectBridgeFactory(config);

// Koble broen lazy ved første feature-klikk (unngår å laste viewer før den trengs).
async function ensureBridge() {
  if (bridge) return bridge;
  try {
    bridge = await createBridge(frame, config, {
      beforeInit: () => {}, // eksisterende sesjon i v1
      pickedObject: ({ guid }) => map.highlightFeatureByGuid(guid), // toveis
    });
  } catch (err) {
    console.error('[main] kunne ikke koble StreamBIM-bro', err);
    panel.classList.add('open');
    frame.removeAttribute('src');
    panel.setAttribute('data-error', 'Kunne ikke koble StreamBIM');
  }
  return bridge;
}

// Kart → StreamBIM
map.onFeatureClick(async (guid) => {
  panel.classList.add('open');
  const b = await ensureBridge();
  if (!b) return;
  try {
    await b.open(guid);
  } catch (err) {
    // Bro-feil: { code, detail }. notFound → diskret, ikke krasj.
    if (err?.code === 'notFound') {
      console.warn('[main] objekt ikke i modellen', guid);
    } else {
      console.error('[main] open feilet', err);
    }
  }
});

console.info('[main] ArcGIS-vert klar.', config.useMockBridge ? '(mock-bro)' : '(ekte bro)');
```

- [ ] **Step 2: Oppdater .env.example**

Legg til i `.env.example`:

```
# Frontend-bro / lag
VITE_USE_MOCK_BRIDGE=true   # false når StreamBIM-embed er whitelistet av Rendra
VITE_LAYER_KIND=geojson     # eller 'featurelayer'
VITE_LAYER_URL=             # ekte FeatureLayer-URL når den finnes (tom = mock /mock-features.geojson)
```

- [ ] **Step 3: Verifiser bygg**

Run: `npm run build`
Expected: exit 0, ingen import-feil. (Top-level await i main.js krever ESM — Vite støtter dette.)

- [ ] **Step 4: Kjør alle enhetstester**

Run: `npm test`
Expected: PASS — alle tester fra Task 1–5.

- [ ] **Step 5: Commit**

```bash
git add src/main.js .env.example
git commit -m "Wire kart↔StreamBIM-bro i main.js"
```

---

### Task 8: Manuell røyktest + README-notat

**Files:**
- Modify: `README.md` (kort kjør-instruksjon for frontend)

**Interfaces:**
- Consumes: hele appen.
- Produces: bekreftet manuell flyt + dokumentasjon.

- [ ] **Step 1: Start dev-server**

Run: `npm run dev`
Expected: Vite serverer på localhost. Kartet viser Oslo med tre mock-punkter.

- [ ] **Step 2: Verifiser kart → StreamBIM (mock)**

Handling: klikk et av punktene. Forventet i konsoll: `[mockBridge] open GUID-...` og panelet (`#bimPanel`) glir inn (klasse `open`, 45% bredde).

- [ ] **Step 3: Verifiser StreamBIM → kart (toveis, simulert)**

Handling i devtools-konsoll: hent bro-handle ved å midlertidig eksponere den (eller kall via en `window`-hook lagt til kun for test), kjør `_simulatePick('GUID-WALL-002')`. Forventet: kartet panorerer til og markerer Yttervegg nord.

> Merk: hvis broen ikke er global, verifiser toveis via enhetstesten i Task 2 (`_simulatePick` → pickedObject) som allerede dekker callback-flyten; den visuelle markeringen dekkes når ekte StreamBIM kobles.

- [ ] **Step 4: Oppdater README.md**

Legg til seksjon:

```markdown
## Frontend (ArcGIS-vert + StreamBIM)

    npm install
    cp .env.example .env   # juster ved behov
    npm run dev

Som standard kjører appen med mock StreamBIM-bro og et lokalt GeoJSON-lag
(`public/mock-features.geojson`). Klikk en feature → mock-broen logger `open(guid)`
og panelet glir inn. Sett `VITE_USE_MOCK_BRIDGE=false` + reelle StreamBIM-verdier
når embed er whitelistet av Rendra, og `VITE_LAYER_*` for ekte feature layer.

Tester: `npm test`.
```

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "Dokumenter frontend-kjøring og røyktest"
```

---

## Self-Review

**Spec coverage:**
- Inline-panel + connectToChild → Task 3, 7. ✓
- Konfigurerbar lagkilde (mock GeoJSON / ekte FeatureLayer) → Task 1 (config), 6 (createLayer). ✓
- Toveis-kobling → Task 6 (highlightFeatureByGuid), 7 (pickedObject-wiring), 2 (_simulatePick-test). ✓
- Eksisterende sesjon / tom beforeInit → Task 3, 7. ✓
- Mock-first bak grensesnitt, byttbar → Task 2, 4, config. ✓
- Feilhåndtering (notFound, connect-feil, manglende env) → Task 7. ✓
- CRS eksplisitt → Task 6 (kommentert hook + sentrert mock). ✓
- Testing (Vitest enhet, bro-kontrakt via mock av api, manuell røyk) → Task 1–5, 8. ✓

**Placeholder scan:** Ingen TBD/TODO. Alle kodesteg har konkret kode.

**Type consistency:** Bro-fabrikker deler signaturen `(frame, config, callbacks) → Promise<{open, close}>` på tvers av Task 2/3/4/7. `config.guidField` brukt konsistent i Task 1/5/6. `buildGuidIndex`/`findFeatureByGuid` definert i Task 5, brukt i Task 6.
