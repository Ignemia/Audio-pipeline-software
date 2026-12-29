// The sensitivity slider shows the open probability in use, also one set by a preset or in Advanced.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');
const { sensitivityOf, sensitivityThresholds } = await import('../src/workstation/speechGateParams.ts');

test('every place of the slider reads back as itself', () => {
  for (let place = 0; place <= 100; place++) {
    assert.equal(sensitivityOf(sensitivityThresholds(place).onThresh), place);
  }
});

test('a preset and a probability outside the slider have their own place', () => {
  const places = Object.values(NODE_PRESETS.speech_gate ?? {}).map(({ values }) => sensitivityOf(Number(values.onThresh)));
  assert.deepEqual(places, [50, 25, 75, 50]);
  assert.deepEqual([sensitivityOf(0.95), sensitivityOf(0.06)], [0, 100]);
});

// node --test cannot load a component, so the wiring of the slider is checked in its source.
test('the slider takes its value from the open probability', () => {
  const panel = readFileSync(new URL('../src/components/panels/PanelSpeechGate.vue', import.meta.url), 'utf8');
  assert.match(panel, /const sensitivity = computed\(\(\) => sensitivityOf\(numberOr\(props\.nodeState\.onThresh, 0\.5\)\)\);/);
  assert.match(panel, /id="slider-sgate-sens"[^>]*:value="sensitivity"/);
});
