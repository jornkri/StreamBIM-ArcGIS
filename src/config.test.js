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
    expect(cfg.map.wkid).toBe(25833);
    expect(cfg.map.basemapUrl).toBe(
      'https://vector.services.geodataonline.no/arcgis/rest/services/GeocacheVector/GeocacheKanvas/VectorTileServer'
    );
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

  it('lar env overstyre kart-CRS og basemap-URL', () => {
    const cfg = loadConfig({
      VITE_MAP_WKID: '25832',
      VITE_BASEMAP_URL: 'https://example.com/MyVectorTileServer',
    });
    expect(cfg.map.wkid).toBe(25832);
    expect(cfg.map.basemapUrl).toBe('https://example.com/MyVectorTileServer');
  });
});
