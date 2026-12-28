// The main views of the app. The address keeps the open one, so a reload or a link comes back to it.
export type AppTab = 'graph' | 'stats' | 'compare' | 'settings';

export interface AppTabInfo {
  id: AppTab;
  label: string;
  hash: string;
}

const COMPARE_HASH = '#compare';
const TAKE_KEY = 'id';

export const APP_TABS: readonly AppTabInfo[] = [
  { id: 'graph', label: 'Graph view', hash: '#graph' },
  { id: 'stats', label: 'Stats', hash: '#stats' },
  { id: 'settings', label: 'Settings', hash: '#settings' },
  { id: 'compare', label: 'Compare', hash: COMPARE_HASH },
];

/** The address that opens a view. */
export function hashOf(tab: AppTab): string {
  return APP_TABS.find((info) => info.id === tab)?.hash ?? '';
}

/** The view an address names; the graph for anything unknown. */
export function parseAppHash(hash: string): AppTab {
  const name = hash.split('?')[0];
  return APP_TABS.find((tab) => tab.hash === name)?.id ?? 'graph';
}

/** The address of one recording in Compare; without an id, Compare picks the take itself. */
export function compareHash(takeId: string | null = null): string {
  return takeId ? `${COMPARE_HASH}?${TAKE_KEY}=${encodeURIComponent(takeId)}` : COMPARE_HASH;
}

/** The recording an address asks for. */
export function takeIdOf(hash: string): string | null {
  return new URLSearchParams(hash.split('?')[1] ?? '').get(TAKE_KEY);
}
