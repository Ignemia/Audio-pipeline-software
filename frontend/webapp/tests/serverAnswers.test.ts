// What the page takes from the answers of the app: a value of a wrong type counts as missing, never as an error.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { samples } from './appHarness.ts';

const { readServerState } = await import('../src/workstation/serverState.ts');
const { readSettingsDocument } = await import('../src/workstation/settingsDocument.ts');
const { readTelemetryPacket } = await import('../src/workstation/telemetryPacket.ts');

const ODD = ['x', 7, null, [], {}, true];

test('the state of the app is read by its own names', () => {
  const state = readServerState({ ...samples['GET /api/state'].data, voice_delay_ms: 12, engine_config: { monitor_enabled: true, buffer_size: 512, input_device_index: 3 } });
  assert.deepEqual(
    [state.instance, state.engineStatus, state.isRecording, state.isMonitorOn, state.voiceDelayMs, state.bufferSize, state.micIndex],
    [1, 'RUNNING', false, true, 12, 512, 3],
  );
  assert.equal(state.settings?.globals.micName, 'Legacy Headset Mic');
  assert.equal(state.settings?.nodes.aec.params.aecStrength, 75);
});

test('an answer with odd values is read without an error', () => {
  const stateKeys = [...Object.keys(samples['GET /api/state'].data), 'engine_config', 'audition', 'dsp_health', 'settings_status'];
  for (const odd of ODD) {
    const state = readServerState(Object.fromEntries(stateKeys.map((key) => [key, odd])));
    assert.deepEqual([state.isMonitorOn, state.bufferSize, state.audition, state.storagePath], [false, null, null, null]);
    const settings = readSettingsDocument({ global: odd, nodes: { gate: odd }, graph: { edges: odd, active_nodes: odd }, layout: { node_positions: { a: odd } }, ui: odd });
    assert.deepEqual([settings?.globals.gameWarning, settings?.activeNodes, settings?.positions, settings?.windowSize], [null, [], {}, null]);
    assert.deepEqual(readTelemetryPacket({ node_metrics: { gate: odd } }).node_metrics?.gate?.custom_metrics, undefined);
  }
  assert.equal(readSettingsDocument('none'), null);
});

test('a level that is no number was not measured', () => {
  const packet = readTelemetryPacket({ output_peak_dbfs: 'loud', total_dsp_us: 5, node_metrics: { input: { peak_dbfs: -3, rms_dbfs: null } } });
  assert.deepEqual([packet.output_peak_dbfs, packet.total_dsp_us], [undefined, 5]);
  assert.deepEqual([packet.node_metrics?.input?.peak_dbfs, packet.node_metrics?.input?.rms_dbfs], [-3, undefined]);
});
