// Dragging the canvas ends when the system takes the pointer away, and follows one pointer only.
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

function canvas() {
  const warn = console.warn;
  console.warn = () => {}; // Vue says that there is no component to unmount
  try {
    return effectScope().run(() => useCanvasPanZoom(ref(null)))!;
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
