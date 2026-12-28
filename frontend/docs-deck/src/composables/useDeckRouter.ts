import { onBeforeUnmount, onMounted, ref } from 'vue';
import type { DeckPageId, MilestoneTabId, NavState } from '../types/deck';

const VALID_PAGES: ReadonlySet<DeckPageId> = new Set([
  'main',
  'phase',
  'milestones',
  'milestone',
  'uml',
  'module',
]);

export function parseNavHash(rawHash: string): NavState {
  const clean = rawHash.replace(/^#\/?/, '');
  const [pagePart, queryPart] = clean.split('?');
  const page: DeckPageId = VALID_PAGES.has(pagePart as DeckPageId) ? (pagePart as DeckPageId) : 'main';
  const params = new URLSearchParams(queryPart ?? '');
  const clsRaw = params.get('cls');
  const tabRaw = params.get('tab');
  const tab: MilestoneTabId | undefined = tabRaw === 'plan' || tabRaw === 'progress' ? tabRaw : undefined;
  return {
    page,
    tab,
    p: params.get('p') ?? undefined,
    m: params.get('m') ?? undefined,
    task: params.get('task') ?? undefined,
    mod: params.get('mod') ?? undefined,
    cls: clsRaw !== null && Number.isFinite(Number(clsRaw)) ? Number(clsRaw) : undefined,
    fn: params.get('fn') ?? undefined,
  };
}

export function encodeNavHash(nav: NavState): string {
  const params = new URLSearchParams();
  if (nav.p) params.set('p', nav.p);
  if (nav.m) params.set('m', nav.m);
  if (nav.task) params.set('task', nav.task);
  if (nav.mod) params.set('mod', nav.mod);
  if (nav.cls !== undefined) params.set('cls', String(nav.cls));
  if (nav.fn) params.set('fn', nav.fn);
  if (nav.tab) params.set('tab', nav.tab);
  const qs = params.toString();
  return `#/${nav.page}${qs ? `?${qs}` : ''}`;
}

/**
 * The state after a move: what the move does not name stays. A method belongs to its class and a
 * task to its milestone, so both are dropped when that class or milestone changes.
 */
export function mergeNav(current: NavState, next: Partial<NavState> & { page: DeckPageId }): NavState {
  const merged: NavState = { ...current, ...next };
  if (merged.cls !== current.cls && !('fn' in next)) merged.fn = undefined;
  if (merged.m !== current.m && !('task' in next)) merged.task = undefined;
  return merged;
}

export function useDeckRouter() {
  const nav = ref<NavState>(parseNavHash(window.location.hash));

  function onHashChange(): void {
    nav.value = parseNavHash(window.location.hash);
  }

  function navigate(next: Partial<NavState> & { page: DeckPageId }): void {
    const merged = mergeNav(nav.value, next);
    const hash = encodeNavHash(merged);
    if (window.location.hash !== hash) {
      window.location.hash = hash;
    } else {
      nav.value = merged;
    }
  }

  onMounted(() => {
    window.addEventListener('hashchange', onHashChange);
    if (!window.location.hash) {
      window.location.hash = '#/main';
    }
  });

  onBeforeUnmount(() => {
    window.removeEventListener('hashchange', onHashChange);
  });

  return { nav, navigate };
}
