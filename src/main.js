// ArcGIS som vert. Bruker paner i 2D-kartet, klikker en BIM-feature,
// og StreamBIM-panelet apner seg og navigerer til objektet via IFC-GUID.
//
// Forutsetning (build-time): feature layer der hver feature har en
// StreamBIM IFC-GUID som attributt. Se CLAUDE.md.

import Map from '@arcgis/core/Map.js';
import MapView from '@arcgis/core/views/MapView.js';
import SpatialReference from '@arcgis/core/geometry/SpatialReference.js';
// import FeatureLayer from '@arcgis/core/layers/FeatureLayer.js';

// connectToChild kommer fra streambim-widget-api (v3, StreamBIM.API.*).
// import { connectToChild } from 'streambim-widget-api';

const GUID_FIELD = 'guid'; // attributtet som baerer IFC-GUID

// --- ArcGIS-kart ---
const map = new Map({ basemap: 'topo-vector' });

const view = new MapView({
  container: 'viewDiv',
  map,
  center: [10.75, 59.91], // Oslo, bytt til prosjektomradet
  zoom: 14,
  // Sett CRS eksplisitt for a unnga utilsiktet Web Mercator-reprojisering:
  // spatialReference: new SpatialReference({ wkid: 25832 }), // EUREF89 UTM32
});

// --- StreamBIM-bro (inline-panel) ---
const panel = document.getElementById('bimPanel');
const frame = document.getElementById('bimFrame');
let bim = null; // StreamBIM.API-handle

async function ensureStreamBIM() {
  if (bim) return bim;
  frame.src = `${import.meta.env.VITE_STREAMBIM_BASE_URL}/projects/${import.meta.env.VITE_STREAMBIM_PROJECT_ID}/viewer?embedded=true`;
  // bim = await connectToChild(frame, {
  //   beforeInit: async () => { /* api.setAuthToken(token) ved behov */ },
  //   pickedObject: ({ guid }) => highlightFeatureByGuid(guid), // valgfri toveis
  // });
  return bim;
}

async function openObject(guid) {
  panel.classList.add('open');
  const api = await ensureStreamBIM();
  if (!api) return; // bro ikke koblet enda (avkommenter import over)
  await api.setExpanded(true);
  await api.gotoObject(guid);
  await api.highlightObject(guid);
}

// --- Klikk i kartet -> les GUID -> apne StreamBIM ---
view.on('click', async (event) => {
  const { results } = await view.hitTest(event);
  const hit = results.find((r) => r.graphic?.attributes?.[GUID_FIELD]);
  if (!hit) return;
  const guid = hit.graphic.attributes[GUID_FIELD];
  await openObject(guid);
});

// function highlightFeatureByGuid(guid) { /* TODO: marker feature i kartet */ }

view.when(() => console.log('ArcGIS MapView klar. Legg til GUID-tagget feature layer.'));