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
