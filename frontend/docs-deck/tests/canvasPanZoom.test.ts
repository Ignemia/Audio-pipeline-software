// Dragging the canvas ends when the system takes the pointer away, and follows one pointer only.
// The view follows the keyboard focus to a box that is not in sight.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { effectScope, ref } from 'vue';
import './deckHarness.ts';

const page = new EventTarget();
Object.assign(globalThis, { window: page });
const { useCanvasPanZoom } = await import('../src/composables/useCanvasPanZoom.ts');

function pointer(type: string, pointerId: number, clientX: number): PointerEvent {
  return Object.assign(new Event(type), { pointerId, clientX, clientY: 0, button: 0 }) as PointerEvent;
}

/** The place of an element on the screen. */
function placed(left: number, top: number, width: number, height: number): object {
  return { getBoundingClientRect: () => ({ left, top, width, height }) };
}

/** The keyboard (or a click) moved the focus to a box at this place on the screen. */
function focusOn(place: object, isKeyboard = true): FocusEvent {
  return { target: { ...place, matches: () => isKeyboard } } as unknown as FocusEvent;
}

function canvas(svg: object | null = null) {
  const warn = console.warn;
  console.warn = () => {}; // Vue says that there is no component to unmount
  try {
    return effectScope().run(() => useCanvasPanZoom(ref(svg as SVGSVGElement | null)))!;
  } finally {
    console.warn = warn;
  }
}

test('a cancelled pointer stops the drag', () => {
  const { view, onPointerDown } = canvas();
  onPointerDown(pointer('pointerdown', 1, 0));
  page.dispatchEvent(pointer('pointermove', 1, 30));
  page.dispatchEvent(pointer('pointercancel', 1, 30));
  page.dispatchEvent(pointer('pointermove', 1, 90));
  assert.equal(view.x, 30);
});

test('a second pointer neither takes over nor ends the drag', () => {
  const { view, onPointerDown } = canvas();
  onPointerDown(pointer('pointerdown', 1, 0));
  onPointerDown(pointer('pointerdown', 2, 500));
  page.dispatchEvent(pointer('pointermove', 2, 700));
  page.dispatchEvent(pointer('pointerup', 2, 700));
  page.dispatchEvent(pointer('pointermove', 1, 20));
  assert.equal(view.x, 20);
  page.dispatchEvent(pointer('pointerup', 1, 20));
});

test('a key press after a drag counts as a click again', () => {
  const { onPointerDown, wasDrag, forgetDrag } = canvas();
  onPointerDown(pointer('pointerdown', 1, 0));
  page.dispatchEvent(pointer('pointermove', 1, 30));
  page.dispatchEvent(pointer('pointerup', 1, 30));
  assert.equal(wasDrag(), true);
  forgetDrag();
  assert.equal(wasDrag(), false);
});

test('the view moves to a focused box that is not fully in sight, and only then', () => {
  // the drawing area starts at (100, 50) on the screen and is 400 x 300
  const { view, revealFocus } = canvas(placed(100, 50, 400, 300));
  revealFocus(focusOn(placed(120, 60, 80, 40)));
  assert.deepEqual([view.x, view.y], [0, 0]);

  revealFocus(focusOn(placed(900, 60, 80, 40))); // right of the area: its right edge comes 16 px inside
  assert.deepEqual([view.x, view.y], [-496, 0]);

  Object.assign(view, { x: 0, y: 0 });
  revealFocus(focusOn(placed(120, 30, 80, 40))); // cut off at the top
  assert.deepEqual([view.x, view.y], [0, 36]);

  Object.assign(view, { x: 0, y: 0 });
  revealFocus(focusOn(placed(300, 60, 600, 40))); // wider than the area: its start is shown
  assert.deepEqual([view.x, view.y], [-200, 0]);
});

test('the focus of a click or during a drag leaves the view alone', () => {
  const { view, revealFocus, onPointerDown } = canvas(placed(0, 0, 400, 300));
  const outside = placed(900, 0, 80, 40);
  revealFocus(focusOn(outside, false));
  assert.equal(view.x, 0);
  onPointerDown(pointer('pointerdown', 1, 0));
  revealFocus(focusOn(outside));
  assert.equal(view.x, 0);
  page.dispatchEvent(pointer('pointerup', 1, 0));
});
