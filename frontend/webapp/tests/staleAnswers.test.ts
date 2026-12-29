// A read sent before a change must not put the old state back when it answers after the change.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, resetPage, settle } from './appHarness.ts';

const { denoiseStore, refreshDenoiseStatus, startDenoiseDownload } = await import('../src/workstation/denoiseStore.ts');
const { loadOutputRouting, outputRouting, putOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');

beforeEach(resetPage);

test('an old routing read does not undo a newer choice', async () => {
  const old = { data: { master_output_device: 'Old cable', user_virtual_outputs: [] } };
  answers['GET /api/output-routing'] = old;
  answers['PUT /api/output-routing'] = { data: { master_output_device: 'New cable', user_virtual_outputs: ['New cable'] } };
  const deliver = holdNext('GET /api/output-routing');
  const read = loadOutputRouting();
  await settle();
  assert.equal(await putOutputRouting({ master_output_device: 'New cable' }), true);
  deliver(old);
  assert.equal(await read, true);
  assert.deepEqual([outputRouting.masterDevice, [...outputRouting.userFlags]], ['New cable', ['New cable']]);
  assert.equal(await loadOutputRouting(), true);
  assert.equal(outputRouting.masterDevice, 'Old cable', 'a read sent after the change is taken over');
});

test('an old status read does not undo a started download', async () => {
  // The state of a file comes with the list of models, which is read after the status.
  answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2' }] } };
  const deliver = holdNext('GET /api/models');
  const read = refreshDenoiseStatus();
  await settle();
  answers['GET /api/models'] = { data: { models: [{ id: 'dpdfnet2', state: 'running' }] } };
  assert.equal(await startDenoiseDownload('dpdfnet2'), true);
  assert.equal(denoiseStore.status?.models[0].state, 'running');
  deliver({ data: { models: [{ id: 'dpdfnet2', state: 'idle' }] } });
  assert.equal(await read, true);
  assert.equal(denoiseStore.status?.models[0].state, 'running');
});
