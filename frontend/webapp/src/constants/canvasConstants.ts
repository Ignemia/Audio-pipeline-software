/** A pointer that moved less than this is a click, not a drag. */
export const DRAG_THRESHOLD_PX = 4;
/** A dragged card stays this far inside the top and left edge of the canvas. */
export const CANVAS_MARGIN_PX = 10;
/** The click that follows a drag must not open the card, so clicks are ignored this long. */
export const DRAG_CLICK_GUARD_MS = 80;
/** A focusing click moves the caret after the focus event, so the text is selected this much later. */
export const SELECT_AFTER_FOCUS_MS = 10;
