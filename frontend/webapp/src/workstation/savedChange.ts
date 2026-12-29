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
let changeCount = 0; // counts changes when noted and when answered, so that an older state can be told
const changedAt = new Map<PageKey, number>(); // the count at the latest of these of each value
const notedAt = new Map<PageKey, number>(); // the count when the latest change of each value was noted
let replacedAt = 0; // the count when other settings last replaced the page's

/** Count one change of a value. */
function countChange(key: PageKey): void {
  changedAt.set(key, ++changeCount);
}

/** True while a change waits for its answer. */
export function hasOpenChanges(): boolean {
  return openValues.size > 0;
}

/** A mark for a question about the state that is sent now; isChangedSince wants it with the answer. */
export function changeMark(): number {
  return changeCount;
}

/** Whether the answer to a question sent at the mark may hold an older value than the page. */
export function isChangedSince(key: PageKey, mark: number): boolean {
  return openValues.has(key) || (changedAt.get(key) ?? 0) > mark;
}

/** Note one more change of a value; `before` is what the app holds if none was waiting yet. */
function openValue(key: PageKey, before: unknown): OpenValue {
  const open = openValues.get(key) ?? { waiting: 0, taken: before };
  open.waiting += 1;
  openValues.set(key, open);
  countChange(key);
  notedAt.set(key, changeCount);
  return open;
}

/** Note a value the app took after other settings replaced the page's; true when no newer change of it counts more. */
function takeOnNewPage(key: PageKey, value: unknown): boolean {
  const newer = openValues.get(key);
  countChange(key);
  if (newer) newer.taken = value;
  return (notedAt.get(key) ?? 0) <= replacedAt;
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
 * page holds the only copy, so nothing is taken back. Other settings may replace the page's meanwhile: a
 * change the app takes after them is shown again, as `takenAnew` names it.
 */
export async function keepWhenSaved(
  shown: Partial<PageValues>, before: Partial<PageValues>, save: () => Promise<SaveAnswer>,
  takenAnew: () => Partial<PageValues> = () => shown,
): Promise<boolean> {
  const opened = (Object.keys(shown) as PageKey[]).map((key) => ({ key, open: openValue(key, before[key]) }));
  const answer = await save();
  const isTaken = answer !== false;
  const toShow: Partial<PageValues> = {};
  const replaced = opened.filter(({ key, open }) => openValues.get(key) !== open).map(({ key }) => key);
  if (isTaken && replaced.length > 0) {
    const anew = takenAnew();
    for (const key of replaced) if (key in anew && takeOnNewPage(key, anew[key])) Object.assign(toShow, { [key]: anew[key] });
  }
  for (const { key, open } of opened) {
    if (replaced.includes(key)) continue;
    open.waiting -= 1;
    countChange(key);
    if (isTaken) open.taken = shown[key];
    if (open.waiting > 0) continue;
    openValues.delete(key);
    if (!isTaken && connection.online) Object.assign(toShow, { [key]: open.taken });
  }
  if (typeof answer === 'object') Object.assign(toShow, takeUnlessWaiting(answer));
  showOnPage(toShow);
  return isTaken;
}

/** Show these values and save them; a refused one goes back, and one taken late is shown again, as above. */
export async function saveChange(
  values: Partial<PageValues>, save: () => Promise<SaveAnswer>, takenAnew?: () => Partial<PageValues>,
): Promise<boolean> {
  const before = readPage(Object.keys(values) as PageKey[]);
  showOnPage(values);
  return keepWhenSaved(values, before, save, takenAnew);
}

/**
 * Note what the page shows while everything is sent at once. The result tells, when the app took it, the
 * values of changes that still wait: a refused one of them goes back to what was sent here.
 */
export function noteWholePage(): () => Partial<PageValues> {
  const sent = readPage([...openValues.keys()]);
  return () => Object.fromEntries(Object.entries(sent).filter(([name]) => openValues.has(name as PageKey)));
}

/** The app replaced the page's settings: a refused older change may not bring back what was before. */
export function forgetOpenChanges(): void {
  openValues.clear();
  replacedAt = changeCount;
}
