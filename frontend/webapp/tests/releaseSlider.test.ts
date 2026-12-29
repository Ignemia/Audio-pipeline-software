// The look-ahead number follows its slider while it is dragged, and is applied on release only.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { reactive } from 'vue';
import { releaseSlider } from '../src/workstation/releaseSlider.ts';

const state = reactive({ lookaheadMs: 120 });
const slider = releaseSlider(() => state.lookaheadMs, (ms) => ms / 10, (place) => place * 10);

test('the number follows the drag, the saved value waits for the release', () => {
  slider.drag(40);
  assert.deepEqual([slider.place, slider.value, state.lookaheadMs], [40, 400, 120]);
  state.lookaheadMs = slider.release(50);
  assert.deepEqual([slider.place, slider.value], [50, 500]);
});

test('a value set elsewhere wins over an old drag', () => {
  slider.drag(20);
  state.lookaheadMs = 60;
  assert.deepEqual([slider.place, slider.value], [6, 60]);
});
