// The add dialog says "every device is listed" only after the devices were read.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { loadServerDevices, noPlaybackText } = await import('../src/workstation/wsOutputRouting.ts');

test('an empty device list says whether it is still read, failed or really empty', async () => {
  resetPage();
  assert.match(noPlaybackText(), /^Looking/);
  answers['GET /api/devices'] = { isRefused: true };
  await loadServerDevices();
  assert.match(noPlaybackText(), /could not be read/);
  answers['GET /api/devices'] = { data: { inputs: [], outputs: [] } };
  await loadServerDevices();
  assert.match(noPlaybackText(), /already listed/);
});
