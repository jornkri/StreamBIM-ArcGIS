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
