// What the panels learn about model files: their state, a download that cannot start, a server that is gone.
import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import { answers, requests } from './appHarness.ts';

const { downloadStateOf, fetchModelFile, fetchModelFiles, modelSize, requestModelDownload } = await import('../src/workstation/modelsApi.ts');
const { denoiseStore, fetchDenoiseStatus, startDenoiseDownload } = await import('../src/workstation/denoiseApi.ts');
const { fetchModelStatus, isModelMissing, speechGateModel, startModelDownload } = await import('../src/workstation/speechGateModelApi.ts');
const realFetch = globalThis.fetch;

function serverIsGone(): void {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
}

afterEach(() => {
  globalThis.fetch = realFetch;
  for (const key of Object.keys(answers)) delete answers[key];
});

test('a model file is read with safe values', async () => {
  answers['GET /api/models/silero'] = { data: { state: 'failed', present: true, sha256_ok: false, size_bytes: 2097152, error: 'No network' } };
  assert.deepEqual(await fetchModelFile('silero'), { state: 'failed', present: true, sha256Ok: false, sizeBytes: 2097152, error: 'No network', loaded: false });
  assert.deepEqual([downloadStateOf('paused'), downloadStateOf(3), modelSize(2097152)], ['idle', 'idle', '2.0 MB']);
  answers['GET /api/models'] = { data: { models: [{ id: 'silero', state: 'running' }, 'broken'] } };
  assert.equal((await fetchModelFiles()).get('silero')?.state, 'running');
});

test('a refused or unanswered request gives no state and says why a download did not start', async () => {
  answers['GET /api/models/silero'] = { isRefused: true };
  answers['GET /api/models'] = { isRefused: true };
  answers['POST /api/models/silero/download'] = { isRefused: true };
  assert.equal(await fetchModelFile('silero'), null);
  assert.equal((await fetchModelFiles()).size, 0);
  assert.equal(await requestModelDownload('silero'), 'The download could not start');
  serverIsGone();
  assert.equal(await fetchModelFile('silero'), null);
  assert.equal((await fetchModelFiles()).size, 0);
  assert.equal(await requestModelDownload('silero'), 'The download could not start (server unreachable)');
});

test('the Silero model counts as missing only after the server has said so', async () => {
  answers['GET /api/models/silero'] = { isRefused: true };
  assert.equal(await fetchModelStatus(), false);
  assert.equal(isModelMissing.value, false);
  answers['GET /api/models/silero'] = { data: { present: true, sha256_ok: false } };
  answers['POST /api/models/silero/download'] = { isRefused: true };
  assert.equal(await startModelDownload(), false);
  assert.equal(speechGateModel.message, 'The download could not start');
  assert.equal(isModelMissing.value, true, 'a damaged file is downloaded again');
  delete answers['POST /api/models/silero/download'];
  answers['GET /api/models/silero'] = { data: { present: true, sha256_ok: true } };
  assert.equal(await startModelDownload(), true);
  assert.deepEqual([speechGateModel.message, isModelMissing.value], ['', false]);
});

test('the denoise models carry the state of their files, and a lost server is marked', async () => {
  answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2', state: 'idle' }], node: { health: 'missing_model' } } };
  answers['GET /api/models'] = { data: { models: [{ id: 'dpdfnet2', state: 'failed', error: 'Disk full' }] } };
  assert.equal(await fetchDenoiseStatus(), true);
  assert.deepEqual([denoiseStore.status?.models[0].state, denoiseStore.status?.models[0].error], ['failed', 'Disk full']);
  answers['POST /api/models/dpdfnet2/download'] = { isRefused: true };
  requests.length = 0;
  assert.equal(await startDenoiseDownload('dpdfnet2'), false);
  assert.equal(denoiseStore.message, 'The download could not start');
  assert.equal(requests[0].path, '/api/models/dpdfnet2/download');
  serverIsGone();
  assert.equal(await fetchDenoiseStatus(), false);
  assert.equal(denoiseStore.offline, true);
  assert.equal(denoiseStore.status?.node.health, 'missing_model', 'the last known state stays');
});
