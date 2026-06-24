import { describe, it, expect, vi } from 'vitest';
import { createMockBridge } from './mockBridge.js';

describe('createMockBridge', () => {
  it('open logger setExpanded(true), gotoObject, highlightObject i rekkefølge', async () => {
    const bridge = await createMockBridge(null, {}, {});
    await bridge.open('GUID-1');
    expect(bridge._calls).toEqual([
      ['setExpanded', true],
      ['gotoObject', 'GUID-1'],
      ['highlightObject', 'GUID-1'],
    ]);
  });

  it('close logger deHighlightAllObjects og setExpanded(false)', async () => {
    const bridge = await createMockBridge(null, {}, {});
    await bridge.close();
    expect(bridge._calls).toEqual([
      ['deHighlightAllObjects'],
      ['setExpanded', false],
    ]);
  });

  it('_simulatePick videresender til pickedObject-callback', async () => {
    const pickedObject = vi.fn();
    const bridge = await createMockBridge(null, {}, { pickedObject });
    bridge._simulatePick('GUID-9');
    expect(pickedObject).toHaveBeenCalledWith({ guid: 'GUID-9' });
  });
});
