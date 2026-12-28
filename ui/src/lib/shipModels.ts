// Ship models for the shield overview (idea I-023, look C chosen by Martin on 2026-12-21).
// Each model is our own greybox top view made in design/ships/ (no game artwork). It comes as three
// greyscale masks that ShieldDiagram.svelte colours with the theme. A ship is found by the class
// name the game sends, for example `RSI_Constellation_Mk5_Centaurus`; ships without a model keep the
// generic shape.

export interface ShipModel {
  /** The class name the model was made for. */
  id: string;
  fill: string;
  lines: string;
  outline: string;
}

const FILES = import.meta.glob<string>('./ships/*.png', { eager: true, query: '?url', import: 'default' });

/** All models, by the class name they were made for. */
export const MODELS: Record<string, ShipModel> = {};
for (const [path, url] of Object.entries(FILES)) {
  const match = /\/([^/]+)\.(fill|lines|outline)\.png$/.exec(path);
  if (!match) continue;
  const [, id, kind] = match;
  MODELS[id] ??= { id, fill: '', lines: '', outline: '' };
  MODELS[id][kind as 'fill' | 'lines' | 'outline'] = url;
}

/** Variants whose names share no word with their base model: Origin sells the same hull under other numbers. */
const SAME_HULL: Record<string, string> = { '315p': '300i', '325a': '300i', '350r': '300i', '125a': '100i', '135c': '100i' };

function words(name: string): string[] {
  return name
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter(Boolean)
    .map((word) => SAME_HULL[word] ?? word);
}

/**
 * The model id for a class name, or null. An exact match wins. Otherwise a model matches when every
 * word of its id appears in the class name, so `RSI_Aurora_CL` also covers `RSI_Aurora_Mk1_CL`;
 * of several matches the one with the most words wins, and at the same number of words the one whose
 * words come first (`ANVL_Valkyrie_Liberator` is a Valkyrie, not a Liberator). Which names are
 * confirmed in the game is listed in design/ships/README.md; the other ids follow the same pattern.
 */
export function matchModel(className: string | null | undefined, ids: string[]): string | null {
  if (!className) return null;
  if (ids.includes(className)) return className;
  const have = words(className);
  let best: string | null = null;
  let bestWords = 0;
  let bestPlace = 0;
  for (const id of ids) {
    const places = words(id).map((word) => have.indexOf(word));
    if (places.length === 0 || places.includes(-1)) continue;
    const place = places.reduce((sum, at) => sum + at, 0);
    if (places.length > bestWords || (places.length === bestWords && place < bestPlace)) {
      best = id;
      bestWords = places.length;
      bestPlace = place;
    }
  }
  return best;
}

/** The model for the ship the player sits in, or null for the generic shape. */
export function modelFor(className: string | null | undefined): ShipModel | null {
  const id = matchModel(className, Object.keys(MODELS));
  return id === null ? null : MODELS[id];
}
