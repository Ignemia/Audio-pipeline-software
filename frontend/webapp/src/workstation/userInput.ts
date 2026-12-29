// Whether the user holds something with the pointer or types now: values that come in by themselves wait then.
const POINTER_EVENTS = ['pointerdown', 'pointermove', 'pointerup', 'pointercancel'] as const;
const TYPED_INPUTS = 'textarea, input:not([type]), input[type="text"], input[type="number"]';

let isPointerDown = false;

/** Note whether a button is held; a release the page did not get shows with the next move. */
function notePointer(ev: PointerEvent): void {
  isPointerDown = ev.buttons !== 0;
}

/** Follow the pointer, also over parts that keep its events to themselves; returns the function that stops it. */
export function watchPointer(): () => void {
  for (const type of POINTER_EVENTS) window.addEventListener(type, notePointer, true);
  return () => {
    isPointerDown = false;
    for (const type of POINTER_EVENTS) window.removeEventListener(type, notePointer, true);
  };
}

/** True while something is dragged or a text field has the cursor. */
export function isUserBusy(): boolean {
  return isPointerDown || Boolean(document.activeElement?.matches(TYPED_INPUTS));
}
