// The colour theme: light unless the player switched dark mode on. Remembered in localStorage.
import { readJson, writeJson } from './storage';
import type { KeyValueStore } from './storage';

export type Theme = 'light' | 'dark';

/** The browser bar colour for each theme (matches --bg). */
export const THEME_COLOR: Record<Theme, string> = { light: '#ffffff', dark: '#161618' };

export function loadTheme(store: KeyValueStore | null): Theme {
  return readJson<unknown>(store, 'theme') === 'dark' ? 'dark' : 'light';
}

export function saveTheme(store: KeyValueStore | null, theme: Theme): void {
  writeJson(store, 'theme', theme);
}
