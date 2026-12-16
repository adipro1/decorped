import { describe, expect, it } from 'vitest';
import { loadLayout, otherLayout, saveLayout } from '../src/share/layout';
import type { KeyValueStore } from '../src/share/storage';

function memoryStore(): KeyValueStore {
  const data = new Map<string, string>();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
}

describe('layout', () => {
  it('is side by side unless the player switched to one column', () => {
    expect(loadLayout(memoryStore())).toBe('split');
    expect(loadLayout(null)).toBe('split');
  });
  it('remembers the choice', () => {
    const store = memoryStore();
    saveLayout(store, 'stacked');
    expect(loadLayout(store)).toBe('stacked');
    saveLayout(store, 'split');
    expect(loadLayout(store)).toBe('split');
  });
  it('treats anything unexpected as side by side', () => {
    const store = memoryStore();
    store.setItem('decorped:layout', '"grid"');
    expect(loadLayout(store)).toBe('split');
    store.setItem('decorped:layout', 'not json');
    expect(loadLayout(store)).toBe('split');
  });
  it('switches between the two', () => {
    expect(otherLayout('split')).toBe('stacked');
    expect(otherLayout('stacked')).toBe('split');
  });
});
