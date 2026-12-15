// Small wrapper around localStorage that tests can replace and that never throws (private mode, full disk).
export interface KeyValueStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

/**
 * The preview (decorped.com/preview/) shares the public site's address, so it keeps its games, stats and
 * settings under its own prefix: testing there never touches your real streak.
 */
export const KEY_PREFIX = __DEMO_CONTENT__ ? 'decorped-preview:' : 'decorped:';

export function browserStore(): KeyValueStore | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage;
  } catch {
    return null;
  }
}

export function readJson<T>(store: KeyValueStore | null, key: string): T | null {
  try {
    const raw = store?.getItem(KEY_PREFIX + key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export function writeJson(store: KeyValueStore | null, key: string, value: unknown): void {
  try {
    store?.setItem(KEY_PREFIX + key, JSON.stringify(value));
  } catch {
    // Storage full or blocked: the game still works, it just won't remember.
  }
}

/** A store whose keys can be listed and removed, such as localStorage. */
export interface ClearableStore extends KeyValueStore {
  readonly length: number;
  key(index: number): string | null;
  removeItem(key: string): void;
}

/** Admin tools only: removes everything the game saved (games, results, stats, settings). */
export function clearSaved(store: ClearableStore | null): void {
  try {
    if (!store) return;
    const keys = Array.from({ length: store.length }, (_v, i) => store.key(i)).filter(
      (k): k is string => k !== null && k.startsWith(KEY_PREFIX),
    );
    for (const k of keys) store.removeItem(k);
  } catch {
    // Storage blocked: nothing was saved either.
  }
}
