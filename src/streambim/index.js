// Velger bro-implementasjon ut fra config. Begge fabrikker deler signaturen
// (frame, config, callbacks) → Promise<{ open, close }>.
import { createBridge } from './bridge.js';
import { createMockBridge } from './mockBridge.js';

export function selectBridgeFactory(config) {
  return config.useMockBridge ? createMockBridge : createBridge;
}
