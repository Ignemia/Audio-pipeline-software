// The main views of the app. The address keeps the open one, so a reload or a link comes back to it.
export type AppTab = 'graph' | 'stats' | 'compare' | 'settings';

export interface AppTabInfo {
  id: AppTab;
  label: string;
}

const COMPARE_HASH = hashOf('compare');
const TAKE_KEY = 'id';

export const APP_TABS: readonly AppTabInfo[] = [
  { id: 'graph', label: 'Graph view' },
  { id: 'stats', label: 'Stats' },
  { id: 'settings', label: 'Settings' },
  { id: 'compare', label: 'Compare' },
];

/** The address that opens a view. */
export function hashOf(tab: AppTab): string {
  return `#${tab}`;
}

/** The view an address names; the graph for anything unknown. */
export function parseAppHash(hash: string): AppTab {
  const name = hash.split('?')[0];
  return APP_TABS.find((tab) => hashOf(tab.id) === name)?.id ?? 'graph';
}

/** The address of one recording in Compare; without an id, Compare picks the take itself. */
export function compareHash(takeId: string | null = null): string {
  return takeId ? `${COMPARE_HASH}?${TAKE_KEY}=${encodeURIComponent(takeId)}` : COMPARE_HASH;
}

/** The recording an address asks for. */
export function takeIdOf(hash: string): string | null {
  return new URLSearchParams(hash.split('?')[1] ?? '').get(TAKE_KEY);
}
