// The sensitivity slider shows the open probability in use, also one set by a preset or in Advanced.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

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

test('the slider takes its value from the open probability', async () => {
  const { default: RaPanelSpeechGate } = await import('../src/components/panels/RaPanelSpeechGate.vue');
  const { page } = mountComponent(RaPanelSpeechGate, { type: 'speech_gate', nodeState: { bypassed: false, sensitivity: 90, onThresh: 0.65 }, adv: false });
  assert.equal(page.find('#ra-slider-sgate-sens').attr('value'), '25');
});
