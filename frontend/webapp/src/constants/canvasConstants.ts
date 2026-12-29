import type { NodeId, PinId } from '../types/pipeline';

/** A pointer that moved less than this is a click, not a drag. */
export const DRAG_THRESHOLD_PX = 4;
/** A dragged card stays this far inside the top and left edge of the canvas, and whole at the other two. */
export const CANVAS_MARGIN_PX = 10;
/** The click that follows a drag must not open the card, so clicks are ignored this long. */
export const DRAG_CLICK_GUARD_MS = 80;
/** A focusing click moves the caret after the focus event, so the text is selected this much later. */
export const SELECT_AFTER_FOCUS_MS = 10;
/** Tooltip of a wire. */
export const WIRE_TITLE = 'Click wire to disconnect';
/** Shown while the output gets no sound from the microphone. */
export const VOICE_CUT_TEXT = 'Your voice does not reach the output: a wire is missing.';
/** Tooltips of a pin without a text of its own. */
export const PIN_CONNECT_TITLE = 'Drag or click to connect';
export const PIN_DISCONNECT_TITLE = 'Click to disconnect';
/** Pins that carry their own tooltip. */
export const PIN_TITLES: Partial<Record<NodeId, Partial<Record<PinId, string>>>> = {
  anc_input: { 'pin-out': 'Ambient Reference Audio Stream' },
  anc_filter: {
    'pin-in-main': 'Input 1: Main Vocal Stream',
    'pin-in-anc': 'Input 2: ANC Ambient Mic Reference',
    'pin-out': 'Output: Subtracted Clean Vocal Stream',
  },
};
