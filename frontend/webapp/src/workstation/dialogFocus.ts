// Keeps the keyboard in the box that lies on top, and gives the focus back when the box closes.
import { nextTick, onBeforeUnmount, watch, type Ref } from 'vue';

const FOCUSABLE = 'a[href], button, input, select, textarea, [tabindex]';

/** One open box over the page. */
interface OpenBox {
  root: Ref<HTMLElement | null>;
  /** What had the focus before the box opened. */
  opener: HTMLElement | null;
}

const openBoxes: OpenBox[] = []; // the last one lies on top

/** The controls of the box Tab stops at, in order. */
function tabStops(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
    (element) => element.tabIndex >= 0 && !(element as HTMLButtonElement).disabled && element.getClientRects().length > 0,
  );
}

/** Tab goes around inside the box on top instead of out into the page behind it. */
function onKeydown(ev: KeyboardEvent): void {
  const root = openBoxes.at(-1)?.root.value;
  if (ev.key !== 'Tab' || !root) return;
  const stops = tabStops(root);
  const now = document.activeElement as HTMLElement | null;
  const isInside = now !== null && now !== root && root.contains(now);
  const [first, last] = [stops[0], stops.at(-1)];
  if (isInside && now !== (ev.shiftKey ? first : last)) return; // the browser finds the next one
  ev.preventDefault();
  (ev.shiftKey ? last ?? root : first ?? root).focus();
}

/** Take the box away; the focus goes back unless the user has put it somewhere else. */
function closeBox(box: OpenBox): void {
  const index = openBoxes.indexOf(box);
  if (index < 0) return;
  openBoxes.splice(index, 1);
  if (openBoxes.length === 0) document.removeEventListener('keydown', onKeydown, true);
  const now = document.activeElement;
  const hasFocus = !now || now === document.body || Boolean(box.root.value?.contains(now));
  if (hasFocus) void nextTick(() => box.opener?.focus({ preventScroll: true }));
}

/** While `isOpen`, the keyboard belongs to `root`; it needs a tabindex. */
export function useDialogFocus(root: Ref<HTMLElement | null>, isOpen: () => boolean): void {
  const box: OpenBox = { root, opener: null };
  watch(isOpen, (open) => {
    if (!open) {
      closeBox(box);
      return;
    }
    box.opener = document.activeElement as HTMLElement | null;
    if (openBoxes.length === 0) document.addEventListener('keydown', onKeydown, true);
    openBoxes.push(box);
    void nextTick(() => root.value?.focus()); // keyboard users start inside
  });
  onBeforeUnmount(() => closeBox(box));
}
