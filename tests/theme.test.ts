import { describe, expect, it } from 'vitest';
import { loadTheme, saveTheme } from '../src/share/theme';
import type { KeyValueStore } from '../src/share/storage';

function memoryStore(): KeyValueStore {
  const data = new Map<string, string>();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
}

describe('theme', () => {
  it('is light unless dark mode was switched on', () => {
    expect(loadTheme(memoryStore())).toBe('light');
    expect(loadTheme(null)).toBe('light');
  });
  it('remembers the choice', () => {
    const store = memoryStore();
    saveTheme(store, 'dark');
    expect(loadTheme(store)).toBe('dark');
    saveTheme(store, 'light');
    expect(loadTheme(store)).toBe('light');
  });
  it('treats anything unexpected as light', () => {
    const store = memoryStore();
    store.setItem('decorped:theme', '"sepia"');
    expect(loadTheme(store)).toBe('light');
    store.setItem('decorped:theme', 'not json');
    expect(loadTheme(store)).toBe('light');
  });
});
