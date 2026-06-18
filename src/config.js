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
