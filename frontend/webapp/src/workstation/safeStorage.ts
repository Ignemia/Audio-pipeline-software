// The browser's storage, which may be blocked: reading, writing and removing never throw.

/** What these helpers need of a storage; the browser's or a test's. */
export type TextStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;

/** Gives the storage; even reaching for the browser's may throw. */
export type StorageSource<Part extends keyof TextStorage> = () => Pick<TextStorage, Part>;

/** Kept across restarts of the browser. */
export const localStore = (): Storage => window.localStorage;
/** Kept until the tab closes. */
export const sessionStore = (): Storage => window.sessionStorage;

/** The stored text; null without one, or when storage is missing or blocked. */
export function readStored(key: string, storage: StorageSource<'getItem'> = localStore): string | null {
  try {
    return storage().getItem(key);
  } catch {
    return null;
  }
}

/** Keep a text; false when storage is missing, blocked or full. */
export function writeStored(key: string, value: string, storage: StorageSource<'setItem'> = localStore): boolean {
  try {
    storage().setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

/** Forget a text; false when storage is missing or blocked. */
export function removeStored(key: string, storage: StorageSource<'removeItem'> = localStore): boolean {
  try {
    storage().removeItem(key);
    return true;
  } catch {
    return false;
  }
}
