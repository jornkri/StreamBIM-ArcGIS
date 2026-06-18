import { describe, it, expect, vi } from 'vitest';

vi.mock('streambim-widget-api', () => {
  return {
    default: {
      connectToChild: vi.fn(),
      get API() { return {}; },
    },
  };
});

import { selectBridgeFactory } from './index.js';
import { createMockBridge } from './mockBridge.js';
import { createBridge } from './bridge.js';

describe('selectBridgeFactory', () => {
  it('velger mock-bro når useMockBridge er true', () => {
    expect(selectBridgeFactory({ useMockBridge: true })).toBe(createMockBridge);
  });

  it('velger ekte bro når useMockBridge er false', () => {
    expect(selectBridgeFactory({ useMockBridge: false })).toBe(createBridge);
  });
});
