// A change shows at once. When the app does not take it, the page goes back to what the app took last.
import { connection } from './connection';
import { type PageValues, showOnPage } from './pageValues';

/** One value while changes of it wait for their answer. */
interface OpenValue {
  waiting: number;
  taken: unknown; // what the app took last
}

type PageKey = keyof PageValues;

const openValues = new Map<PageKey, OpenValue>();

/** Note one more change of a value; `before` is what the app holds if none was waiting yet. */
function openValue(key: PageKey, before: unknown): OpenValue {
  const open = openValues.get(key) ?? { waiting: 0, taken: before };
  open.waiting += 1;
  openValues.set(key, open);
  return open;
}

/**
 * Save a change the page shows already. `save` answers false for every failure. A refused value goes
 * back only when no newer change of it waits: that one's own answer decides then. Without an app the
 * page holds the only copy, so nothing is taken back.
 */
export async function keepWhenSaved(
  shown: Partial<PageValues>, before: Partial<PageValues>, save: () => Promise<boolean>,
): Promise<boolean> {
  const opened = (Object.keys(shown) as PageKey[]).map((key) => ({ key, open: openValue(key, before[key]) }));
  const isTaken = await save();
  const takenBack: Partial<PageValues> = {};
  for (const { key, open } of opened) {
    if (openValues.get(key) !== open) continue; // other settings replaced the page's meanwhile
    open.waiting -= 1;
    if (isTaken) open.taken = shown[key];
    if (open.waiting > 0) continue;
    openValues.delete(key);
    if (!isTaken && connection.online) Object.assign(takenBack, { [key]: open.taken });
  }
  showOnPage(takenBack);
  return isTaken;
}

/** The app replaced the page's settings: no answer to an older change may bring back what was before. */
export function forgetOpenChanges(): void {
  openValues.clear();
}

/** Make the change only once the server took it. Without a server the page holds the only copy. */
export async function applyWhenSaved(save: () => Promise<boolean>, apply: () => void): Promise<boolean> {
  const isSaved = await save();
  if (!isSaved && connection.online) return false;
  apply();
  return true;
}
