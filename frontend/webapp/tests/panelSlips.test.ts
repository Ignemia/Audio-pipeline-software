// node --test cannot load a component, so these two rules are checked in the sources.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { settingsOf } = await import('../src/workstation/nodeSettings.ts');

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
}

test('only the main mouse button grabs something on the equalizer canvas', () => {
  const onDown = source('../src/components/panels/RaEqCanvas.vue').match(/^function onDown\([\s\S]*?^}/m)?.[0] ?? '';
  assert.match(onDown, /if \(e\.button !== 0\) return;/);
});

test('the manual delay slider without a stored delay shows the default delay', () => {
  const call = source('../src/components/panels/RaPanelAec.vue').match(/^const manualDelaySlider [\s\S]*?\)\);$/m)?.[0] ?? '';
  assert.match(call, /nodeSlider\(\s*settings\.value,[\s\S]*key: 'manualDelayMs',[\s\S]*\},\s*formatMs/);
  assert.equal(settingsOf('aec', { bypassed: false }).manualDelayMs, createDefaultNodeStates().aec.manualDelayMs);
});

test('the gate card draws the stored close threshold in both modes', () => {
  const calc = source('../src/components/panels/RaGateLiveCard.vue').match(/^const closeEffDb [\s\S]*?\)\);$/m)?.[0] ?? '';
  assert.match(calc, /settings\.value\.closeThresh/);
  assert.doesNotMatch(calc, /adv|HYSTERESIS/);
});
