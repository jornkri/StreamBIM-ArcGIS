// Bygger ArcGIS MapView og det GUID-taggede laget (mock GeoJSON eller ekte FeatureLayer).
// Eksponerer klikk→guid og guid→marker-i-kart for toveis-koblingen.
import ArcGISMap from '@arcgis/core/Map.js';
import MapView from '@arcgis/core/views/MapView.js';
import Basemap from '@arcgis/core/Basemap.js';
import VectorTileLayer from '@arcgis/core/layers/VectorTileLayer.js';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer.js';
import FeatureLayer from '@arcgis/core/layers/FeatureLayer.js';
import SpatialReference from '@arcgis/core/geometry/SpatialReference.js';
import Point from '@arcgis/core/geometry/Point.js';
import { buildGuidIndex, findFeatureByGuid } from './map/guidIndex.js';

function createLayer(config) {
  if (config.layer.kind === 'featurelayer') {
    return new FeatureLayer({ url: config.layer.url });
  }
  return new GeoJSONLayer({ url: config.layer.url });
}

export async function createMap(config) {
  const layer = createLayer(config);

  // Bakgrunnskart fra Geodata Online (vector tiles). GeocacheKanvas er publisert i
  // EPSG:25833 — samme CRS som settes eksplisitt på MapView under, så de matcher.
  const basemap = new Basemap({
    baseLayers: [new VectorTileLayer({ url: config.map.basemapUrl })],
  });
  const map = new ArcGISMap({ basemap, layers: [layer] });

  const view = new MapView({
    container: 'viewDiv',
    map,
    // WGS84-senter; ArcGIS reprojiserer til view-CRS (mock-GeoJSON er også WGS84).
    center: new Point({ longitude: 10.7522, latitude: 59.912 }),
    zoom: 16,
    // CRS settes EKSPLISITT (standard 25833) for å unngå utilsiktet Web Mercator-drift.
    spatialReference: new SpatialReference({ wkid: config.map.wkid }),
  });
  await view.when();
  const layerView = await view.whenLayerView(layer);
  let index = new Map();
  async function buildInitialIndex() {
    // ADVARSEL: For ekte FeatureLayer må queryFeatures() kalles med eksplisitt
    // where: '1=1', outFields: [config.guidField], og paginering/extent-håndtering.
    // Default query kan returnere bare synligt omfang eller treffgrense, noe som
    // gir ufullstendig guid-indeks før produksjon.
    const { features } = await layerView.queryFeatures();
    index = buildGuidIndex(features, config.guidField);
  }
  await buildInitialIndex();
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
