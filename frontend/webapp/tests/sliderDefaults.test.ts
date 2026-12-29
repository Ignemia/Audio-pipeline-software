// A slider that skips its own default cannot be set back to it once it was moved.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';
import { openPanels } from './nodePanels.ts';

/** The sliders whose default lies between two steps on purpose, as "node name". */
const BETWEEN_STEPS = [
  'aec Adaptation Step Size', // calculated from the strength; the help says "about 0.72"
  'hpf Q Resonance Factor', // the nearest step selects 0.707
];

test('the default of every slider is on one of its steps', async () => {
  const between = new Set<string>();
  let count = 0;
  for (const { type, page } of await openPanels()) {
    for (const slider of page.findAll('[type="range"]')) {
      const [value, min, max, step] = ['value', 'min', 'max', 'step'].map((name) => Number(slider.attr(name)));
      const steps = (value - min) / step;
      count += 1;
      if (value < min || value > max || !(Math.abs(steps - Math.round(steps)) < 1e-6)) between.add(`${type} ${slider.attr('aria-label')}`);
    }
  }
  assert.ok(count > 50, `${count} sliders`);
  assert.deepEqual([...between].sort(), BETWEEN_STEPS);
});
