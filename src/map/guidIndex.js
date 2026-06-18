// Bygger og slår opp i en in-memory indeks fra IFC-GUID til feature/graphic,
// slik at pickedObject→marker-i-kart blir et O(1)-oppslag uten ny spørring.
export function buildGuidIndex(features, guidField) {
  const index = new Map();
  for (const feature of features) {
    const guid = feature.attributes?.[guidField];
    if (guid) index.set(guid, feature);
  }
  return index;
}

export function findFeatureByGuid(index, guid) {
  return index.get(guid) ?? null;
}
