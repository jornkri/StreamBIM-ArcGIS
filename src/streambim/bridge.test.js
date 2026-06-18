import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('streambim-widget-api', () => {
  const api = {
    setExpanded: vi.fn().mockResolvedValue(true),
    gotoObject: vi.fn().mockResolvedValue(true),
    highlightObject: vi.fn().mockResolvedValue(true),
    deHighlightAllObjects: vi.fn().mockResolvedValue(true),
  };
  const connectToChild = vi.fn().mockResolvedValue(undefined);

  return {
    default: {
      connectToChild,
      get API() { return api; },
      // Export mocks for testing
      __mocks__: { api, connectToChild },
    },
  };
});

import StreamBIM from 'streambim-widget-api';
import { createBridge } from './bridge.js';

const config = { streambim: { baseUrl: 'https://app.streambim.com', projectId: 'p1' } };
const { api: mockApi, connectToChild: mockConnectToChild } = StreamBIM.__mocks__;

beforeEach(() => {
  Object.values(mockApi).forEach((f) => f.mockClear());
  mockConnectToChild.mockClear();
});

describe('createBridge', () => {
  it('setter iframe-src med hash-routing og embedded=true', async () => {
    const frame = {};
    await createBridge(frame, config, {});
    expect(frame.src).toBe('https://app.streambim.com/webapp/default/#/viewer?projectId=p1&embedded=true');
  });

  it('connectToChild kalles med frame og callbacks', async () => {
    const frame = {};
    const cb = { pickedObject: () => {} };
    await createBridge(frame, config, cb);
    expect(mockConnectToChild).toHaveBeenCalledTimes(1);
    expect(mockConnectToChild.mock.calls[0][0]).toBe(frame);
  });

  it('open kaller setExpanded(true), gotoObject, highlightObject', async () => {
    const bridge = await createBridge({}, config, {});
    await bridge.open('GUID-1');
    expect(mockApi.setExpanded).toHaveBeenCalledWith(true);
    expect(mockApi.gotoObject).toHaveBeenCalledWith('GUID-1');
    expect(mockApi.highlightObject).toHaveBeenCalledWith('GUID-1');
  });

  it('close kaller deHighlightAllObjects og setExpanded(false)', async () => {
    const bridge = await createBridge({}, config, {});
    await bridge.close();
    expect(mockApi.deHighlightAllObjects).toHaveBeenCalled();
    expect(mockApi.setExpanded).toHaveBeenCalledWith(false);
  });
});
