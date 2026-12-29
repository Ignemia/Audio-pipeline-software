// AI Denoise: one line per reason of a failed download, and when the NPU install command is shown.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { DenoiseModel, DenoiseStatus } from '../src/workstation/denoiseApi.ts';
import { answers } from './appHarness.ts';

const { failedDownloads } = await import('../src/components/panels/denoiseCopy.ts');
const { denoiseStore, refreshDenoiseStatus } = await import('../src/workstation/denoiseStore.ts');
const { findDevice, needsNpuInstall } = await import('../src/components/panels/denoiseDevices.ts');

const model = (title: string, error: string, state = 'failed'): DenoiseModel => ({ title, error, state }) as DenoiseModel;

/** The state the page builds from a server answer. */
async function statusFrom(data: Record<string, unknown>): Promise<DenoiseStatus> {
  answers['GET /api/denoise/status'] = { data };
  assert.equal(await refreshDenoiseStatus(), true);
  return denoiseStore.status as DenoiseStatus;
}

/** A computer with a processor and an AI processor; suggested is the key of the device the server suggests. */
function computer(suggested: string, npu = { present: true, installed: false }): Promise<DenoiseStatus> {
  const devices = [{ key: 'cpu', kind: 'cpu' }, { key: 'npu', kind: 'npu' }];
  return statusFrom({ devices, recommended_device: suggested, npu });
}

test('failed downloads give one line per reason', () => {
  const sameReason = [model('A', 'No network'), model('B', 'No network'), model('C', '', 'idle')];
  assert.deepEqual(failedDownloads(sameReason), ['A, B: No network']);
  assert.deepEqual(failedDownloads([...sameReason, model('D', 'Disk full')]), ['A, B: No network', 'D: Disk full']);
});

test('a choice that names no device means the one the app says', async () => {
  const devices = [{ key: 'cpu', kind: 'cpu' }, { key: 'apple', kind: 'apple_gpu' }];
  const mac = await statusFrom({ devices, resolved_devices: { auto: 'apple', gpu: 'apple' } });
  assert.deepEqual([findDevice(mac, 'auto')?.key, findDevice(mac, 'gpu')?.key, findDevice(mac, 'cpu')?.key], ['apple', 'apple', 'cpu']);
  assert.equal(findDevice(await statusFrom({ devices, resolved_devices: { gpu: '' } }), 'gpu'), null);
});

test('the install command is needed while the AI processor is chosen or suggested', async () => {
  assert.equal(needsNpuInstall(await computer('cpu'), 'npu'), true);
  assert.equal(needsNpuInstall(await computer('npu'), 'auto'), true);
  assert.equal(needsNpuInstall(await computer('cpu'), 'auto'), false);
  assert.equal(needsNpuInstall(await computer('npu'), 'cpu'), false);
  assert.equal(needsNpuInstall(await computer('npu', { present: true, installed: true }), 'npu'), false);
  assert.equal(needsNpuInstall(await computer('npu', { present: false, installed: false }), 'npu'), false);
  assert.equal(needsNpuInstall(null, 'npu'), false);
});
