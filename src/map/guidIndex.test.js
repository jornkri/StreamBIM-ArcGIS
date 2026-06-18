import { describe, it, expect } from 'vitest';
import { buildGuidIndex, findFeatureByGuid } from './guidIndex.js';

const features = [
  { attributes: { guid: 'A', name: 'Dør' } },
  { attributes: { guid: 'B', name: 'Vegg' } },
  { attributes: { name: 'Uten guid' } },
];

describe('buildGuidIndex', () => {
  it('indekserer features på guid og hopper over de uten', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(index.size).toBe(2);
    expect(index.get('A').attributes.name).toBe('Dør');
  });
});

describe('findFeatureByGuid', () => {
  it('returnerer feature ved treff', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(findFeatureByGuid(index, 'B').attributes.name).toBe('Vegg');
  });

  it('returnerer null ved bom', () => {
    const index = buildGuidIndex(features, 'guid');
    expect(findFeatureByGuid(index, 'Z')).toBeNull();
  });
});
