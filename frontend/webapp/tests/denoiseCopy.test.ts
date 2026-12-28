// AI Denoise: one line per reason of a failed download, and when the NPU install command is shown.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { DenoiseModel, DenoiseStatus } from '../src/workstation/denoiseApi.ts';
import './appHarness.ts';

const { failedDownloads } = await import('../src/components/panels/denoiseCopy.ts');
const { findDevice, needsNpuInstall } = await import('../src/components/panels/denoiseDevices.ts');

const model = (title: string, error: string, state = 'failed'): DenoiseModel => ({ title, error, state }) as DenoiseModel;

/** A computer with a processor and an AI processor; suggested is the key of the device the server suggests. */
function computer(suggested: string, npu = { present: true, installed: false }): DenoiseStatus {
  const devices = [{ key: 'cpu', kind: 'cpu' }, { key: 'npu', kind: 'npu' }];
  return { devices, recommended_device: suggested, npu } as unknown as DenoiseStatus;
}

test('failed downloads give one line per reason', () => {
  const sameReason = [model('A', 'No network'), model('B', 'No network'), model('C', '', 'idle')];
  assert.deepEqual(failedDownloads(sameReason), ['A, B: No network']);
  assert.deepEqual(failedDownloads([...sameReason, model('D', 'Disk full')]), ['A, B: No network', 'D: Disk full']);
});

test('the old key "gpu" means any graphics, a Mac\'s included', () => {
  const mac = { devices: [{ key: 'cpu', kind: 'cpu', memory_mb: 0 }, { key: 'apple', kind: 'apple_gpu', memory_mb: 0 }] };
  assert.equal(findDevice(mac as unknown as DenoiseStatus, 'gpu')?.key, 'apple');
});

test('the install command is needed while the AI processor is chosen or suggested', () => {
  assert.equal(needsNpuInstall(computer('cpu'), 'npu'), true);
  assert.equal(needsNpuInstall(computer('npu'), 'auto'), true);
  assert.equal(needsNpuInstall(computer('cpu'), 'auto'), false);
  assert.equal(needsNpuInstall(computer('npu'), 'cpu'), false);
  assert.equal(needsNpuInstall(computer('npu', { present: true, installed: true }), 'npu'), false);
  assert.equal(needsNpuInstall(computer('npu', { present: false, installed: false }), 'npu'), false);
  assert.equal(needsNpuInstall(null, 'npu'), false);
});
