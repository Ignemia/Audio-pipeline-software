// Whether a node's dialog has room for its live card above the sub-tabs. Without it the card becomes the
// "Live" tab, as in a small window, so that no page of a dialog has to scroll.
import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue';
import { LIVE_TAB } from '../constants/nodeSubTabs';
import { countDialogCards, FRESH_ROOM, nextLiveCardRoom } from './liveCardDecision';

const BODY = '#ra-popup-node-body';
const PANELS = '[role=tabpanel]';
const LIVE_PANEL = `#ra-subtab-panel-${LIVE_TAB.id}`;

/** The number of a CSS length; zero when there is none. */
const parsePx = (value: string): number => Number.parseFloat(value) || 0;

/** Height of a tab panel, also of one that is hidden at the moment. */
function panelHeight(panel: HTMLElement): number {
  const display = panel.style.display;
  panel.style.display = '';
  const height = panel.offsetHeight;
  panel.style.display = display;
  return height;
}

/** Height the body needs with the tallest tab open, or null while the live card is a tab. */
function heightWithLiveCard(body: HTMLElement): number | null {
  if (body.querySelector(LIVE_PANEL)) return null;
  const panels = [...body.querySelectorAll<HTMLElement>(PANELS)];
  const tallest = Math.max(0, ...panels.map(panelHeight));
  const open = panels.find((panel) => panel.offsetParent)?.offsetHeight ?? 0;
  const content = [...body.children] as HTMLElement[];
  const style = getComputedStyle(body);
  const gaps = parsePx(style.rowGap) * Math.max(0, content.length - 1);
  const around = parsePx(style.paddingTop) + parsePx(style.paddingBottom) + gaps;
  return content.reduce((sum, item) => sum + item.offsetHeight, around) - open + tallest;
}

/** The most the body can be before the dialog reaches the edge of the app window. */
function roomForBody(body: HTMLElement): number {
  const dialog = body.parentElement;
  const overlay = dialog?.parentElement;
  if (!dialog || !overlay) return Number.POSITIVE_INFINITY;
  const style = getComputedStyle(overlay);
  const frame = dialog.offsetHeight - body.offsetHeight;
  return overlay.clientHeight - parsePx(style.paddingTop) - parsePx(style.paddingBottom) - frame;
}

/** True while the open dialog is too low for its live card. Follows the window and the cards. */
export function useCrowdedDialog(): Ref<boolean> {
  const crowded = ref(false);
  let last = FRESH_ROOM;
  let observer: ResizeObserver | null = null;
  onMounted(() => {
    const body = document.querySelector<HTMLElement>(BODY);
    const overlay = body?.parentElement?.parentElement;
    if (!body || !overlay) return;
    observer = new ResizeObserver(() => {
      if (body.offsetHeight === 0) return;
      const seen = { room: roomForBody(body), cards: countDialogCards(body), measured: heightWithLiveCard(body) };
      last = nextLiveCardRoom(last, seen);
      crowded.value = last.crowded;
    });
    observer.observe(overlay);
    for (const item of body.children) observer.observe(item);
  });
  onBeforeUnmount(() => observer?.disconnect());
  return crowded;
}
