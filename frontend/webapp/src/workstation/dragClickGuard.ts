// The browser sends a click after a drag as well; the card under it must not open.
import { DRAG_CLICK_GUARD_MS } from '../constants/canvasConstants';
import { ui } from './wsState';

/** Ignore the click that ends this drag. */
export function ignoreClickAfterDrag(): void {
  ui.justDraggedNode = true;
  window.setTimeout(() => {
    ui.justDraggedNode = false;
  }, DRAG_CLICK_GUARD_MS);
}
