// The model card names the detector that runs and an action the user can take.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { missingModelText, modelStateText, runningDetectorName } = await import('../src/workstation/speechDetectorTexts.ts');
const { SPEECH_GATE_TELEMETRY } = await import('../src/constants/telemetryKeys.ts');

const status = {
  state: 'idle' as const, present: false, sha256Ok: false, sizeBytes: 2202009, downloadBytes: 2202009, error: '', loaded: false,
};

test('the running detector comes from the telemetry', () => {
  const packet = (id: string): Record<string, unknown> => ({ node_metrics: { speech_gate: { custom_metrics: { [SPEECH_GATE_TELEMETRY.backend]: id } } } });
  assert.equal(runningDetectorName(packet('resonant_cnn')), 'ResonantVAD');
  assert.equal(runningDetectorName(packet('heuristic')), 'Heuristic');
  assert.equal(runningDetectorName(null), '');
  assert.match(missingModelText(status, 'ResonantVAD'), /^In use now: ResonantVAD\. The neural Silero model \(MIT licence, about 2\.1 MB\)/);
  assert.match(missingModelText(status, ''), /^The neural Silero model/);
});

test('a damaged file says what to do', () => {
  const damaged = { ...status, present: true };
  assert.equal(modelStateText(damaged, false), 'Damaged');
  assert.match(missingModelText(damaged, ''), /^The model file is damaged\. Download it again\./);
});

test('the other states of the file', () => {
  assert.deepEqual([modelStateText(null, false), modelStateText(null, true)], ['Checking…', 'The app does not answer']);
  assert.equal(modelStateText({ ...status, state: 'running' }, false), 'Downloading…');
  assert.equal(modelStateText(status, false), 'Not installed');
  assert.equal(modelStateText({ ...status, present: true, sha256Ok: true }, false), 'Installed (2.1 MB)');
});

// node --test cannot load a component, so its texts are checked in the sources.
test('the cards name detectors, not ids, and only actions the app has', () => {
  const read = (name: string): string => readFileSync(new URL(`../src/components/panels/${name}.vue`, import.meta.url), 'utf8');
  assert.match(read('SpeechGateLiveCard'), /detector = computed\(\(\) => runningDetectorName\(liveTelemetry\.value\)\)/);
  for (const name of ['SpeechGateLiveCard', 'SpeechGateModelCard']) assert.doesNotMatch(read(name), /restart(ing)? audio|Hash mismatch|heuristic detector is in use/);
});
