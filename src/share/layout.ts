// Laptop layout: side by side (the default) or one column, as the player chose. Remembered in localStorage.
import { readJson, writeJson } from './storage';
import type { KeyValueStore } from './storage';

export type Layout = 'split' | 'stacked';

/**
 * Whether the side-by-side layout and its switch exist in this build. For now only the preview
 * (https://decorped.com/preview/) and the dev server have them; the public site keeps one column.
 */
export const LAYOUT_SWITCH: boolean = __PREVIEW__ || import.meta.env.DEV;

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
