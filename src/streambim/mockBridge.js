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
