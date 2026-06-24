// ArcGIS som vert. Tynn wiring: kart-klikk → StreamBIM-bro (gotoObject/highlight),
// og StreamBIM-klikk (pickedObject) → marker feature i kartet. Se CLAUDE.md.
import { loadConfig } from './config.js';
import { createMap } from './map.js';
import { selectBridgeFactory } from './streambim/index.js';

const config = loadConfig();
const panel = document.getElementById('bimPanel');
const frame = document.getElementById('bimFrame');

const map = await createMap(config);

let bridgePromise = null;
const createBridge = selectBridgeFactory(config);

// Koble broen lazy ved første feature-klikk (singleton; unngår dobbel-connect ved raske klikk).
function ensureBridge() {
  if (bridgePromise) return bridgePromise;
  bridgePromise = createBridge(frame, config, {
    beforeInit: () => {}, // eksisterende sesjon i v1
    pickedObject: ({ guid }) => map.highlightFeatureByGuid(guid), // toveis
  }).catch((err) => {
    console.error('[main] kunne ikke koble StreamBIM-bro', err);
    panel.classList.add('open');
    frame.removeAttribute('src');
    panel.setAttribute('data-error', 'Kunne ikke koble StreamBIM');
    bridgePromise = null; // tillat ny tilkobling ved neste klikk
    return null;
  });
  return bridgePromise;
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

const closeBtn = document.getElementById('bimClose');
closeBtn.addEventListener('click', async () => {
  panel.classList.remove('open');
  // Lukk bare via broen hvis den allerede er koblet — ikke tving frem ny tilkobling.
  const b = bridgePromise ? await bridgePromise : null;
  if (b) {
    try {
      await b.close();
    } catch (err) {
      console.error('[main] close feilet', err);
    }
  }
});

console.info('[main] ArcGIS-vert klar.', config.useMockBridge ? '(mock-bro)' : '(ekte bro)');
