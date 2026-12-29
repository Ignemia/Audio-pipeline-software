// The Stats page shows measured values only.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { SinkStatus } from '../src/types/outputRouting.ts';
import { sinkDropouts } from '../src/workstation/sinkDropouts.ts';
import { buildStatsTiles, NO_VALUE, type StatsInput, type StatsTile } from '../src/workstation/statsView.ts';

const STREAM: SinkStatus = {
  device: 'Cable', state: 'streaming', message: '', drift_ppm: -40.2, fill_ms: 19.8, underruns: 12, overruns: 0, retryable: false,
};
const TELEMETRY = {
  node_metrics: {
    input: { peak_dbfs: -40, rms_dbfs: -47.44, custom_metrics: { dc_offset_est: 0.000102 } },
    gate: { custom_metrics: { ambient_floor_dbfs: -54 } },
    aec: { custom_metrics: { loopback_dbfs: -30, loopback_active: true, erle_db: 12.34, howl_bins_suppressed: 2, dereverb_reduction_db: 1.5 } },
    comp: { custom_metrics: { whisper_boost_db: 3, gain_reduction_db: 1, momentary_lufs: -90 } },
  },
};
const tilesOf = (input: Partial<StatsInput>): Map<string, StatsTile> =>
  new Map(buildStatsTiles({ telemetry: TELEMETRY, stream: STREAM, isRunning: () => true, ...input }).map((tile) => [tile.id, tile]));

test('live values appear with their units', () => {
  const tiles = tilesOf({});
  assert.equal(tiles.get('input')?.value, '−40.0');
  assert.deepEqual(tiles.get('input')?.rows.map((row) => row.value), ['−47.4 dBFS', '0.000102', '−54.0 dBFS']);
  assert.equal(tiles.get('stream')?.value, '12');
  assert.equal(tiles.get('aec')?.value, '12.3');
  assert.equal(tiles.get('aec')?.rows[1].value, 'Notching (2)');
  assert.equal(tiles.get('comp')?.value, '+3.0');
  assert.equal(tiles.get('comp')?.rows[1].value, 'Silence');
});

test('every name on the page is explained', () => {
  for (const tile of tilesOf({}).values()) {
    for (const { help } of [tile, ...tile.rows]) assert.match(help, /\.$/);
  }
});

test('without telemetry and stream every value is a dash', () => {
  for (const tile of tilesOf({ telemetry: null, stream: null }).values()) {
    assert.equal(tile.value, NO_VALUE);
    assert.equal(tile.unit, '');
    for (const row of tile.rows) assert.equal(row.value, NO_VALUE);
  }
});

test('a filter that is off or removed shows dashes', () => {
  const tiles = tilesOf({ isRunning: (id) => id !== 'comp' && id !== 'gate' });
  assert.equal(tiles.get('comp')?.value, NO_VALUE);
  assert.equal(tiles.get('input')?.rows[2].value, NO_VALUE);
});

test('the microphone and the output show dashes when off, not the level of the packet', () => {
  const telemetry = { ...TELEMETRY, input_peak_dbfs: -20, input_rms_dbfs: -30, output_peak_dbfs: -40.5, output_rms_dbfs: -50 };
  const tiles = tilesOf({ telemetry, isRunning: (id) => id !== 'input' && id !== 'output' });
  assert.equal(tiles.get('input')?.value, NO_VALUE);
  assert.equal(tiles.get('input')?.rows[0].value, NO_VALUE);
  assert.deepEqual(tiles.get('output')?.rows.map((row) => row.value), [NO_VALUE, NO_VALUE]);
});

test('echo cancellation without speaker sound is idle', () => {
  const telemetry = { node_metrics: { aec: { custom_metrics: { loopback_dbfs: -120, loopback_active: false } } } };
  assert.equal(tilesOf({ telemetry }).get('aec')?.value, 'Idle');
  assert.equal(tilesOf({ telemetry }).get('aec')?.label, 'No sound from your speakers');
  assert.equal(tilesOf({ telemetry, isCancellingEcho: false }).get('aec')?.label, 'Echo cancelling is off');
});

test('dropouts are every loss on the way into the virtual input', () => {
  const stream = { ...STREAM, underruns: 1, overruns: 2, hard_skips: 4, dropped_blocks: 8, failed_blocks: 16, failed_callbacks: 32, device_holes: 64 };
  assert.equal(sinkDropouts(stream), 127);
  assert.equal(tilesOf({ stream }).get('stream')?.value, '127');
});

test('sound lost at the microphone shows also without a virtual input', () => {
  const lost = (input: Partial<StatsInput>): string | undefined => tilesOf(input).get('stream')?.rows[2].value;
  assert.equal(lost({ stream: null, microphoneLosses: 3 }), '3');
  assert.equal(lost({ microphoneLosses: null }), NO_VALUE);
});

test('a stream that is not running shows no old numbers', () => {
  assert.equal(tilesOf({ stream: { ...STREAM, state: 'missing' } }).get('stream')?.value, NO_VALUE);
});

test('a tile without a number says why', () => {
  const label = (input: Partial<StatsInput>, id: string): string | undefined => tilesOf(input).get(id)?.label;
  assert.equal(label({ isRunning: (id) => id !== 'comp' }, 'comp'), 'Not in use');
  assert.equal(label({ stream: null }, 'stream'), 'No virtual input chosen');
  assert.equal(label({ telemetry: null, stream: null, isAnswering: false }, 'input'), 'App not answering');
  assert.equal(label({}, 'comp'), 'Whisper lift');
});
