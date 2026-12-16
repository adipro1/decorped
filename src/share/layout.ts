// Laptop layout: side by side (the default) or one column, as the player chose. Remembered in localStorage.
import { readJson, writeJson } from './storage';
import type { KeyValueStore } from './storage';

export type Layout = 'split' | 'stacked';

/** Side by side unless the player switched back to one column. */
export function loadLayout(store: KeyValueStore | null): Layout {
  return readJson<unknown>(store, 'layout') === 'stacked' ? 'stacked' : 'split';
}

export function saveLayout(store: KeyValueStore | null, layout: Layout): void {
  writeJson(store, 'layout', layout);
}

export function otherLayout(layout: Layout): Layout {
  return layout === 'split' ? 'stacked' : 'split';
}
