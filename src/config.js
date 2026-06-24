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
    map: {
      // Horisontal CRS for MapView. Standard 25833 (EUREF89 UTM33N) per CLAUDE.md.
      wkid: Number(env.VITE_MAP_WKID) || 25833,
      // Bakgrunnskart (vector tiles) fra Geodata Online — GeocacheKanvas er publisert i wkid 25833.
      basemapUrl:
        env.VITE_BASEMAP_URL ||
        'https://vector.services.geodataonline.no/arcgis/rest/services/GeocacheVector/GeocacheKanvas/VectorTileServer',
    },
    streambim: {
      projectId: env.VITE_STREAMBIM_PROJECT_ID || '',
      baseUrl: env.VITE_STREAMBIM_BASE_URL || 'https://app.streambim.com',
    },
    guidField: 'guid',
  };
}
