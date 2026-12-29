// M14 task 14-002: the preset store, with replies that come late or changes that are not sent.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { answers, holdNext, requests, resetPage, sentTo, settle, writes } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, popup } = await import('../src/workstation/wsState.ts');
const { cancelNodePreview, flushNodePreview } = await import('../src/workstation/nodeParamQueue.ts');
const { choosePitch, choosePreset, deletePreset, eqPresetState, errorPlace, loadEqLibrary, loadVoicePreset, renamePreset, saveAsPreset, setPresetHidden } = await import('../src/workstation/eqPresetStore.ts');

const FREQS = [100, 1000, 8000];
const CURVE = {
  bandCount: 3, frequencies: FREQS, gains: [1, 2, 3], slopes: [0, 0, 0], slopeManual: [0, 0, 0], curveType: 'bezier',
};
/** A library reply with these own presets. */
const libraryWith = (ids: string[]) => ({
  frequencies: FREQS,
  presets: [{ id: 'flat', title: 'Flat', note: '', hidden: false, curves: { general: [0, 0, 0] } }],
  own: ids.map((id) => ({ id, title: id, hidden: false, curve: CURVE })),
});
const LIBRARY = 'GET /api/eq/presets';
const SAVE = 'POST /api/eq/presets';
/** An equalizer with the own preset p-1 loaded. */
const equalizer = () => ({ bypassed: false, ...structuredClone(CURVE), outGain: 0, _activePreset: 'own:p-1' });

/** The live previews of the equalizer, as the preset and the gains each one carried. */
const previews = (): unknown[] => writes()
  .filter((request) => request.method === 'PUT' && request.path === '/api/nodes/eq')
  .map(({ body }) => [body?.preview, body?.active_preset, (body?.params as { gains: number[] }).gains]);

beforeEach(() => { connection.online = true; });

afterEach(async () => {
  cancelNodePreview();
  await settle();
  resetPage();
  eqPresetState.chosenPitch = null;
  popup.nodeType = null;
  popup.tempState = null;
  popup.snapshot = null;
  eqPresetState.library = null;
  eqPresetState.busy = false;
  eqPresetState.error = '';
});

test('a delete that ends after the popup was opened again still forgets the preset', async () => {
  answers[LIBRARY] = { data: libraryWith(['p-1', 'p-2']) };
  connection.online = true;
  /** Open the equalizer popup. */
  const open = (): void => {
    popup.nodeType = 'eq';
    popup.tempState = equalizer();
    popup.snapshot = equalizer();
  };
  nodeStates.eq = equalizer();
  open();
  assert.equal(await loadEqLibrary(), true);
  const finishDelete = holdNext('DELETE /api/eq/presets/p-1');
  const deleting = deletePreset('p-1');
  open();
  await loadEqLibrary();
  answers[LIBRARY] = { data: libraryWith(['p-2']) };
  finishDelete({ data: libraryWith(['p-2']) });
  assert.equal(await deleting, true);
  await settle();
  for (const state of [popup.tempState, popup.snapshot, nodeStates.eq]) assert.equal(state?._activePreset, null);
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-2']);
});

test('a change made while another one runs is reported as not sent', async () => {
  answers[LIBRARY] = { data: libraryWith(['p-1']) };
  const finishRename = holdNext('PUT /api/eq/presets/p-1');
  popup.nodeType = 'eq';
  popup.tempState = equalizer();
  await loadEqLibrary();
  const renaming = renamePreset('p-1', 'New name');
  const saving = await saveAsPreset('Second');
  assert.equal(saving.outcome, 'notSent');
  assert.ok(saving.error, 'the name field stays open and says why');
  assert.equal(await deletePreset('p-1'), false);
  assert.equal(await setPresetHidden('p-1', true), false);
  assert.equal(eqPresetState.error, '');
  finishRename({ data: libraryWith(['p-1']) });
  assert.deepEqual(await renaming, { outcome: 'done' });
  assert.deepEqual(writes(), [{ method: 'PUT', path: '/api/eq/presets/p-1', body: { title: 'New name' } }]);
});

test('saving without an open equalizer is not a success', async () => {
  popup.nodeType = null;
  assert.equal((await saveAsPreset('Lost')).outcome, 'notSent');
});

test('a refused change gives the text of the backend', async () => {
  popup.nodeType = 'eq';
  popup.tempState = equalizer();
  answers[LIBRARY] = { data: libraryWith(['p-1']) };
  for (const key of [SAVE, 'DELETE /api/eq/presets/p-1']) answers[key] = { isRefused: true, message: 'That name is taken.' };
  await loadEqLibrary();
  assert.deepEqual(await saveAsPreset('Flat'), { outcome: 'failed', error: 'That name is taken.' });
  assert.equal(eqPresetState.error, '', 'shown at the name field, not in the bar');
  assert.equal(await deletePreset('p-1'), false);
  assert.equal(eqPresetState.error, 'That name is taken.');
});

test('an all-filter preset loads its voice preset in the pitch in use, or leaves the curve alone', async () => {
  const curves = { low: [1, 1, 1], general: [2, 2, 2], high: [3, 3, 3] };
  const library = libraryWith([]);
  library.presets.push({ id: 'radio', title: 'Radio Host', note: '', hidden: false, curves } as never);
  answers[LIBRARY] = { data: library };
  const state = { ...equalizer(), _activePreset: 'radio:high' } as never as { gains: number[]; _activePreset: string };
  assert.equal(await loadVoicePreset(state as never, 'radio'), true);
  assert.deepEqual([state._activePreset, state.gains], ['radio:high', [3, 3, 3]]);
  assert.equal(await loadVoicePreset(state as never, 'gone'), false);
  answers[LIBRARY] = { isLost: true };
  assert.equal(await loadVoicePreset(state as never, 'flat'), false);
  assert.deepEqual([state._activePreset, state.gains], ['radio:high', [3, 3, 3]]);
  connection.online = false;
  answers[LIBRARY] = { data: library };
  requests.length = 0;
  assert.equal(await loadVoicePreset(state as never, 'radio'), false);
  assert.deepEqual(requests, []);
});

test('reopening the popup during an in-flight mutation preserves the mutation lock and clears it on completion', async () => {
  answers[LIBRARY] = { data: libraryWith(['p-1']) };
  const finishFirst = holdNext('PUT /api/eq/presets/p-1');
  popup.nodeType = 'eq';
  popup.tempState = equalizer();
  assert.equal(await loadEqLibrary(), true);
  const first = renamePreset('p-1', 'First');
  assert.equal(eqPresetState.busy, true);
  popup.tempState = equalizer();
  assert.equal(await loadEqLibrary(), true);
  assert.equal(eqPresetState.busy, true, 'reopening must not release the mutation lock');
  const second = await saveAsPreset('Second');
  assert.equal(second.outcome, 'notSent');
  assert.equal(writes().length, 1);
  finishFirst({ data: libraryWith(['p-1']) });
  assert.deepEqual(await first, { outcome: 'done' });
  assert.equal(eqPresetState.busy, false, 'completing the stale mutation must release the lock');
});

test('saveAsPreset does not overwrite _activePreset if the curve changed while saving', async () => {
  answers[LIBRARY] = { data: libraryWith(['p-1']) };
  const finishSave = holdNext(SAVE);
  popup.nodeType = 'eq';
  const eq = { ...equalizer(), _activePreset: null as string | null };
  popup.tempState = eq;
  await loadEqLibrary();
  const saving = saveAsPreset('New');
  assert.equal(choosePreset('flat'), true);
  finishSave({ data: { ...libraryWith(['p-1', 'p-new']), saved_id: 'p-new' } });
  assert.deepEqual(await saving, { outcome: 'done' });
  assert.equal(popup.tempState?._activePreset, 'flat');
  assert.equal(sentTo(SAVE)[0].title, 'New');
});

test('an earlier loadEqLibrary resolving after a mutation does not overwrite the newer library', async () => {
  const finishLoad = holdNext(LIBRARY);
  answers['PUT /api/eq/presets/p-old'] = { data: libraryWith(['p-old', 'p-new']) };
  popup.nodeType = 'eq';
  popup.tempState = equalizer();
  const loading = loadEqLibrary();
  assert.deepEqual(await renamePreset('p-old', 'Renamed'), { outcome: 'done' });
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-old', 'p-new']);
  finishLoad({ data: libraryWith(['p-old']) });
  assert.equal(await loading, false);
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-old', 'p-new']);
});

test('a chosen preset and a chosen pitch are sent as live previews', async () => {
  const library = libraryWith(['p-1']);
  const curves = { general: [2, 2, 2], high: [3, 3, 3] };
  library.presets.push({ id: 'radio', title: 'Radio Host', note: '', hidden: false, curves } as never);
  answers[LIBRARY] = { data: library };
  connection.online = true;
  popup.nodeType = 'eq';
  popup.tempState = equalizer();
  await loadEqLibrary();
  assert.equal(choosePitch('high'), false, 'an own preset has no pitch');
  assert.equal(choosePreset('radio'), true);
  flushNodePreview();
  await settle();
  assert.equal(choosePitch('high'), true);
  flushNodePreview();
  await settle();
  assert.equal(eqPresetState.chosenPitch, 'high');
  assert.equal(popup.tempState?._activePreset, 'radio:high');
  assert.deepEqual(previews(), [[true, 'radio:general', [2, 2, 2]], [true, 'radio:high', [3, 3, 3]]]);
});

test('an error has a line only where the dialog is not tight', () => {
  assert.equal(errorPlace(false, true), 'line');
  assert.equal(errorPlace(false, false), 'line');
  assert.equal(errorPlace(true, true), 'message'); // a refused change
  assert.equal(errorPlace(true, false), 'tooltip'); // a list that did not load
});
