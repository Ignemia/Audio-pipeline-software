// What the panels learn about model files: their state, a download that cannot start, a server that is gone.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, REFUSAL, requests, resetPage, settle } from './appHarness.ts';
import { body, mountComponent } from './mountComponent.ts';

const { downloadStateOf, fetchModelFile, fetchModelFiles, modelSize, requestModelDownload } = await import('../src/workstation/modelsApi.ts');
const { denoiseStore, refreshDenoiseStatus, startDenoiseDownload } = await import('../src/workstation/denoiseStore.ts');
const { cancelModelDownload, refreshModelStatus, isModelMissing, speechGateModel, startModelDownload } = await import('../src/workstation/speechGateModelStore.ts');

function serverIsGone(): void {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
}

beforeEach(resetPage);

test('a model file is read with safe values', async () => {
  answers['GET /api/models/silero'] = { data: { state: 'failed', present: true, sha256_ok: false, size_bytes: 2097152, download_bytes: 2204103, error: 'No network' } };
  assert.deepEqual(await fetchModelFile('silero'), { state: 'failed', present: true, sha256Ok: false, sizeBytes: 2097152, downloadBytes: 2204103, error: 'No network', loaded: false });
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
  assert.deepEqual(await requestModelDownload('silero'), { ok: false, error: REFUSAL });
  serverIsGone();
  assert.equal(await fetchModelFile('silero'), null);
  assert.equal((await fetchModelFiles()).size, 0);
  const unreachable = 'The download could not start. The app does not answer.';
  assert.deepEqual(await requestModelDownload('silero'), { ok: false, error: unreachable });
});

test('the Silero model counts as missing only after the server has said so', async () => {
  answers['GET /api/models/silero'] = { isRefused: true };
  assert.equal(await refreshModelStatus(), false);
  assert.equal(isModelMissing.value, false);
  answers['GET /api/models/silero'] = { data: { present: true, sha256_ok: false } };
  answers['POST /api/models/silero/download'] = { isRefused: true, message: '' };
  assert.equal(await startModelDownload(), false);
  assert.equal(speechGateModel.message, 'The download could not start');
  assert.equal(isModelMissing.value, true, 'a damaged file is downloaded again');
  delete answers['POST /api/models/silero/download'];
  answers['GET /api/models/silero'] = { data: { present: true, sha256_ok: true } };
  assert.equal(await startModelDownload(), true);
  assert.deepEqual([speechGateModel.message, isModelMissing.value], ['', false]);
});

test('while a download runs its button cancels it', async () => {
  const { default: RaModelDownloadButton } = await import('../src/components/panels/RaModelDownloadButton.vue');
  const pressed: string[] = [];
  const captions = (['idle', 'running', 'cancelling'] as const).map((state) => {
    const { page, unmount } = mountComponent(RaModelDownloadButton, { state, next: '', onStart: () => pressed.push('start'), onCancel: () => pressed.push('cancel') });
    const button = page.find('.ra-segments__btn');
    const caption = button.textContent.trim();
    if (state !== 'cancelling') button.fire('click');
    else assert.equal(Boolean(button.attrs.disabled), true);
    unmount();
    return caption;
  });
  assert.deepEqual(captions, ['Download', 'Cancel Download', 'Cancelling…']);
  assert.deepEqual(pressed, ['start', 'cancel']);

  answers['GET /api/models/silero'] = { data: { state: 'cancelling' } };
  assert.equal(await cancelModelDownload(), true);
  assert.equal(requests[0].path, '/api/models/silero/cancel');
  assert.deepEqual([speechGateModel.message, speechGateModel.status.state], ['', 'cancelling']);
  answers['POST /api/models/silero/cancel'] = { isRefused: true, message: '' };
  assert.equal(await cancelModelDownload(), false);
  assert.equal(speechGateModel.message, 'The download could not be cancelled');
});

test('the denoise models carry the state of their files, and a lost server is marked', async () => {
  answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2' }], node: { health: 'missing_model' } } };
  answers['GET /api/models'] = { data: { models: [{ id: 'dpdfnet2', state: 'failed', error: 'Disk full' }] } };
  assert.equal(await refreshDenoiseStatus(), true);
  assert.deepEqual([denoiseStore.status?.models[0].state, denoiseStore.status?.models[0].error], ['failed', 'Disk full']);
  answers['POST /api/models/dpdfnet2/download'] = { isRefused: true };
  requests.length = 0; // only what the download sends
  assert.equal(await startDenoiseDownload('dpdfnet2'), false);
  assert.equal(denoiseStore.message, REFUSAL);
  assert.equal(requests[0].path, '/api/models/dpdfnet2/download');
  serverIsGone();
  assert.equal(await refreshDenoiseStatus(), false);
  assert.equal(denoiseStore.offline, true);
  assert.equal(denoiseStore.status?.node.health, 'missing_model', 'the last known state stays');
});

test('a noise removal model says that it is being downloaded, and how large it is', async () => {
  const model = { id: 'dpdfnet2', title: 'DPDFNet', license: 'MIT', download_bytes: 2097152 };
  answers['GET /api/denoise/status'] = { data: { models: [model] } };
  const { default: RaDenoiseModelCard } = await import('../src/components/panels/RaDenoiseModelCard.vue');
  const rows: string[] = [];
  for (const state of ['idle', 'running']) {
    answers['GET /api/models'] = { data: { models: [{ id: 'dpdfnet2', state }] } };
    assert.equal(await refreshDenoiseStatus(), true);
    const { page, unmount } = mountComponent(RaDenoiseModelCard, { adv: true, device: 'cpu' });
    rows.push(page.find('.ra-denoise-model').find('.ra-param-card__name').textContent);
    unmount();
  }
  assert.deepEqual(rows, ['DPDFNet · 2.0 MB · MIT', 'DPDFNet · Downloading… (2.0 MB)']);
});

test('both model cards speak the result of a download, not its progress, and keep the keyboard focus', async () => {
  const { default: RaDenoiseModelCard } = await import('../src/components/panels/RaDenoiseModelCard.vue');
  const { default: RaSpeechGateModelCard } = await import('../src/components/panels/RaSpeechGateModelCard.vue');
  const cards = [
    { card: RaDenoiseModelCard, props: { adv: true, device: 'cpu' }, title: 'DPDFNet', news: '#ra-denoise-download-news', button: '#ra-btn-denoise-download-dpdfnet2', installed: 'ra-denoise-model-dpdfnet2', read: refreshDenoiseStatus },
    { card: RaSpeechGateModelCard, props: { adv: false }, title: 'Silero', news: '#ra-sgate-download-news', button: '#ra-btn-sgate-model-download', installed: 'ra-sgate-model-state', read: refreshModelStatus },
  ];
  for (const { card, props, title, news, button, installed, read } of cards) {
    /** The app reports this about the file. */
    const report = async (state: string, isThere = false): Promise<void> => {
      const file = { state, present: isThere, sha256_ok: isThere, error: state === 'failed' ? 'No network.' : '' };
      answers['GET /api/denoise/status'] = { data: { models: [{ id: 'dpdfnet2', title: 'DPDFNet', installed: isThere }] } };
      answers['GET /api/models'] = { data: { models: [{ id: 'dpdfnet2', ...file }] } };
      answers['GET /api/models/silero'] = { data: file };
      assert.equal(await read(), true);
      await nextTick();
    };
    await report('failed');
    const { page, unmount } = mountComponent(card, props);
    await settle();
    Object.assign(document, { getElementById: (id: string) => page.querySelector(`#${id}`) });
    const line = page.find(news);
    assert.deepEqual([line.attr('role'), line.textContent], ['status', ''], 'an old failure is no news');
    for (let round = 0; round < 2; round++) {
      await report('running');
      assert.equal(line.textContent, '');
      await report('failed');
      assert.equal(line.textContent, `${title}: the download failed. No network.`);
    }
    await report('running');
    await report('idle');
    assert.equal(line.textContent, '', 'the user cancelled it');
    await report('running');
    page.find(button).focus();
    await report('done', true);
    await nextTick();
    assert.equal(line.textContent, `${title} is installed.`);
    assert.equal((document.activeElement as unknown as { attr: (name: string) => string }).attr('id'), installed);
    unmount();
    body.focus();
  }
});
