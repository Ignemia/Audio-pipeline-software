// A change shows at once. When the app does not take it, the page goes back to what the app took last.
import { connection } from './connection';
import { type PageValues, readPage, showOnPage } from './pageValues';

/** One value while changes of it wait for their answer. */
interface OpenValue {
  waiting: number;
  taken: unknown; // what the app took last
}

type PageKey = keyof PageValues;

/** Whether the app took a change; the values it uses instead of the ones that were asked for, if it names any. */
export type SaveAnswer = boolean | Partial<PageValues>;

const openValues = new Map<PageKey, OpenValue>();

/** Note one more change of a value; `before` is what the app holds if none was waiting yet. */
function openValue(key: PageKey, before: unknown): OpenValue {
  const open = openValues.get(key) ?? { waiting: 0, taken: before };
  open.waiting += 1;
  openValues.set(key, open);
  return open;
}

/** Note values the app names in an answer; returns those no newer change waits for. */
function takeUnlessWaiting(named: Partial<PageValues>): Partial<PageValues> {
  const free: Partial<PageValues> = {};
  for (const [key, value] of Object.entries(named)) {
    const open = openValues.get(key as PageKey);
    if (open) open.taken = value;
    else Object.assign(free, { [key]: value });
  }
  return free;
}

/**
 * Save a change the page shows already. `save` answers false for every failure. A refused value goes
 * back only when no newer change of it waits: that one's own answer decides then. Without an app the
 * page holds the only copy, so nothing is taken back.
 */
export async function keepWhenSaved(
  shown: Partial<PageValues>, before: Partial<PageValues>, save: () => Promise<SaveAnswer>,
): Promise<boolean> {
  const opened = (Object.keys(shown) as PageKey[]).map((key) => ({ key, open: openValue(key, before[key]) }));
  const answer = await save();
  const isTaken = answer !== false;
  const toShow: Partial<PageValues> = {};
  for (const { key, open } of opened) {
    if (openValues.get(key) !== open) continue; // other settings replaced the page's meanwhile
    open.waiting -= 1;
    if (isTaken) open.taken = shown[key];
    if (open.waiting > 0) continue;
    openValues.delete(key);
    if (!isTaken && connection.online) Object.assign(toShow, { [key]: open.taken });
  }
  if (typeof answer === 'object') Object.assign(toShow, takeUnlessWaiting(answer));
  showOnPage(toShow);
  return isTaken;
}

/** Show these values and save them; a refused one goes back as above. */
export async function saveChange(values: Partial<PageValues>, save: () => Promise<SaveAnswer>): Promise<boolean> {
  const before = readPage(Object.keys(values) as PageKey[]);
  showOnPage(values);
  return keepWhenSaved(values, before, save);
}

/**
 * Note what the page shows while everything is sent at once. The result tells, when the app took it, the
 * values of changes that still wait: a refused one of them goes back to what was sent here.
 */
export function noteWholePage(): () => Partial<PageValues> {
  const sent = readPage([...openValues.keys()]);
  return () => Object.fromEntries(Object.entries(sent).filter(([name]) => openValues.has(name as PageKey)));
}

/** The app replaced the page's settings: no answer to an older change may bring back what was before. */
export function forgetOpenChanges(): void {
  openValues.clear();
}
