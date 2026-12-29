// A read sent before a change must not put the old state back when it answers after the change.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';

const { denoiseStore, refreshDenoiseStatus, startDenoiseDownload } = await import('../src/workstation/denoiseStore.ts');
const { loadOutputRouting, outputRouting, putOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');

/** Keeps the next read of a path back, with the answer of the moment it was sent; call the result to deliver it. */
function holdBack(path: string): () => void {
  const server = globalThis.fetch;
  let deliver = (): void => {};
  globalThis.fetch = (async (input: string, init: RequestInit) => {
    const answer = await server(input, init);
    if (input !== path || init.method !== 'GET') return answer;
    globalThis.fetch = server;
    await new Promise<void>((done) => (deliver = done));
    return answer;
  }) as typeof fetch;
  return () => deliver();
}

beforeEach(resetPage);

test('an old routing read does not undo a newer choice', async () => {
  answers['GET /api/output-routing'] = { data: { master_output_device: 'Old cable', user_virtual_outputs: [] } };
  answers['PUT /api/output-routing'] = { data: { master_output_device: 'New cable', user_virtual_outputs: ['New cable'] } };
  const deliver = holdBack('/api/output-routing');
  const read = loadOutputRouting();
  await settle();
  assert.equal(await putOutputRouting({ master_output_device: 'New cable' }), true);
  deliver();
  assert.equal(await read, true);
  assert.deepEqual([outputRouting.masterDevice, [...outputRouting.userFlags]], ['New cable', ['New cable']]);
  assert.equal(await loadOutputRouting(), true);
  assert.equal(outputRouting.masterDevice, 'Old cable', 'a read sent after the change is taken over');
});

test('an old status read does not undo a started download', async () => {
  answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2', state: 'idle' }] } };
  const deliver = holdBack('/api/denoise/status');
  const read = refreshDenoiseStatus();
  await settle();
  answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2', state: 'running' }] } };
  assert.equal(await startDenoiseDownload('dpdfnet2'), true);
  deliver();
  assert.equal(await read, true);
  assert.equal(denoiseStore.status?.models[0].state, 'running');
});
