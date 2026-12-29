// The model card names the detector that runs and an action the user can take.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';
import { panelPart } from './nodePanels.ts';

const { missingModelText, modelStateText, runningDetectorName } = await import('../src/workstation/speechDetectorTexts.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { speechGateModel } = await import('../src/workstation/speechGateModelStore.ts');
const { liveValues } = await import('../src/workstation/telemetryFeed.ts');
const { SPEECH_GATE_TELEMETRY } = await import('../src/constants/telemetryKeys.ts');

const status = {
  state: 'idle' as const, present: false, sha256Ok: false, sizeBytes: 2202009, downloadBytes: 2202009, error: '', loaded: false,
};

const packet = (id: string): Record<string, unknown> => ({ node_metrics: { speech_gate: { custom_metrics: { [SPEECH_GATE_TELEMETRY.backend]: id } } } });

test('the running detector comes from the telemetry', () => {
  assert.equal(runningDetectorName(packet('silero_onnx')), 'Silero');
  assert.equal(runningDetectorName(packet('heuristic')), 'Heuristic');
  assert.equal(runningDetectorName(null), '');
  assert.match(missingModelText(status, 'Heuristic'), /^In use now: Heuristic\. The neural Silero model \(MIT licence, about 2\.1 MB\)/);
  assert.match(missingModelText(status, ''), /^The neural Silero model/);
});

test('a damaged file says what to do', () => {
  const damaged = { ...status, present: true };
  assert.equal(modelStateText(damaged, false), 'Damaged');
  assert.match(missingModelText(damaged, ''), /^The model file is damaged\. Download it again\./);
});

test('the other states of the file', () => {
  assert.deepEqual([modelStateText(null, false), modelStateText(null, true)], ['Checking…', 'The app does not answer']);
  assert.equal(modelStateText({ ...status, state: 'running' }, false), 'Downloading… (2.1 MB)');
  assert.equal(modelStateText({ ...status, state: 'running', downloadBytes: 0 }, false), 'Downloading…');
  assert.equal(modelStateText(status, false), 'Not installed');
  assert.equal(modelStateText({ ...status, present: true, sha256Ok: true }, false), 'Installed (2.1 MB)');
});

test('the cards name detectors, not ids, and only actions the app has', async () => {
  Object.assign(connection, { online: true, isOffline: false });
  Object.assign(liveValues, { latestTelemetry: packet('heuristic'), telemetryAtMs: performance.now() });
  const states = [status, { ...status, present: true }, { ...status, state: 'failed' as const, error: 'No space left.' }];
  for (const [index, file] of states.entries()) {
    Object.assign(speechGateModel, { status: file, known: true });
    const live = mountComponent(await panelPart('RaSpeechGateLiveCard'), { nodeState: { bypassed: false }, adv: true }).page;
    const model = mountComponent(await panelPart('RaSpeechGateModelCard'), { adv: true }).page;
    assert.equal(live.find('#ra-sgate-live-backend').textContent, 'Heuristic');
    assert.match(model.find('.ra-warning').textContent, /In use now: Heuristic\./, String(index));
    assert.doesNotMatch(live.textContent + model.textContent, /heuristic|silero_onnx|restart(ing)? audio|Hash mismatch/, String(index));
  }
});
