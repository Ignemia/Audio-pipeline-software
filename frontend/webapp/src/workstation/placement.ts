// Keeps menus and help boxes inside the browser window.
/** A size in pixels. */
export interface Box { width: number; height: number }
/** A position in pixels. */
export interface Place { left: number; top: number }

export const EDGE_GAP_PX = 8;

/** The place closest to the wanted one where the whole box is visible. */
export function placeInside(wanted: Place, box: Box, view: Box): Place {
  /** Move a start so that the box stays inside the window. */
  const fit = (value: number, size: number, limit: number): number =>
    Math.max(EDGE_GAP_PX, Math.min(value, limit - size - EDGE_GAP_PX));
  return { left: fit(wanted.left, box.width, view.width), top: fit(wanted.top, box.height, view.height) };
}

/** Below the control, or above it when there is no room below. */
export function placeBeside(anchor: { left: number; top: number; bottom: number }, box: Box, view: Box): Place {
  const below = anchor.bottom + EDGE_GAP_PX;
  const hasRoom = below + box.height + EDGE_GAP_PX <= view.height;
  return placeInside({ left: anchor.left, top: hasRoom ? below : anchor.top - EDGE_GAP_PX - box.height }, box, view);
}
