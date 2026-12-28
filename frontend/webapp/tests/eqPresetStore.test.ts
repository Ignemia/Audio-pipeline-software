// M14 task 14-002: the preset store, with replies that come late or changes that are not sent.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { afterEach, test } from 'node:test';

// The store imports without file endings, as Vite allows; Node needs them. The live preview is left out.
const NO_PREVIEW = 'data:text/javascript,export const scheduleNodePreview = () => {};';
registerHooks({
  /** Adds the missing .ts and swaps the live preview for a stub. */
  resolve(specifier, context, next) {
    const ours = context.parentURL?.includes('/webapp/src/') ?? false;
    const bare = ours && specifier.startsWith('.') && !/\.\w+$/.test(specifier);
    if (ours && specifier === './wsSync') return { url: NO_PREVIEW, shortCircuit: true };
    return next(bare ? `${specifier}.ts` : specifier, context);
  },
});

const { bridge, nodeStates, popup } = await import('../src/workstation/wsState.ts');
const { choosePreset, deletePreset, eqPresetState, errorPlace, loadEqLibrary, loadVoicePreset, renamePreset, saveAsPreset, setPresetHidden } = await import('../src/workstation/eqPresetStore.ts');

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
/** A successful backend reply. */
const envelope = (data: unknown) => new Response(
  JSON.stringify({ success: true, data }), { status: 200, headers: { 'Content-Type': 'application/json' } },
);
/** An equalizer with the own preset p-1 loaded. */
const equalizer = () => ({ bypassed: false, ...structuredClone(CURVE), outGain: 0, _activePreset: 'own:p-1' });
const realFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = realFetch;
  bridge.online = true;
  popup.nodeType = null;
  popup.tempState = null;
  popup.snapshot = null;
  eqPresetState.library = null;
  eqPresetState.busy = false;
  eqPresetState.error = '';
});

test('a delete that ends after the popup was opened again still forgets the preset', async () => {
  let saved = ['p-1', 'p-2'];
  let finishDelete = (): void => {};
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => {
    if (init?.method !== 'DELETE') return envelope(libraryWith(saved));
    await new Promise<void>((resolve) => { finishDelete = resolve; });
    saved = ['p-2'];
    return envelope(libraryWith(saved));
  }) as typeof fetch;
  bridge.online = true;
  /** Open the equalizer popup. */
  const open = (): void => {
    popup.nodeType = 'eq';
    popup.tempState = equalizer() as never;
    popup.snapshot = equalizer() as never;
  };
  nodeStates.eq = equalizer() as never;
  open();
  assert.equal(await loadEqLibrary(), true);
  const deleting = deletePreset('p-1');
  open();
  await loadEqLibrary();
  finishDelete();
  assert.equal(await deleting, true);
  await new Promise((resolve) => setTimeout(resolve, 20));
  for (const state of [popup.tempState, popup.snapshot, nodeStates.eq]) assert.equal(state?._activePreset, null);
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-2']);
});

test('a change made while another one runs is reported as not sent', async () => {
  let finishRename = (): void => {};
  let requests = 0;
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => {
    if (init?.method === 'GET') return envelope(libraryWith(['p-1']));
    requests += 1;
    await new Promise<void>((resolve) => { finishRename = resolve; });
    return envelope(libraryWith(['p-1']));
  }) as typeof fetch;
  popup.nodeType = 'eq';
  popup.tempState = equalizer() as never;
  await loadEqLibrary();
  const renaming = renamePreset('p-1', 'New name');
  const saving = await saveAsPreset('Second');
  assert.equal(saving.outcome, 'notSent');
  assert.ok(saving.outcome !== 'done' && saving.error, 'the name field stays open and says why');
  assert.equal(await deletePreset('p-1'), false);
  assert.equal(await setPresetHidden('p-1', true), false);
  assert.equal(eqPresetState.error, '');
  finishRename();
  assert.deepEqual(await renaming, { outcome: 'done' });
  assert.equal(requests, 1);
});

test('saving without an open equalizer is not a success', async () => {
  popup.nodeType = null;
  assert.equal((await saveAsPreset('Lost')).outcome, 'notSent');
});

test('a refused change gives the text of the backend', async () => {
  popup.nodeType = 'eq';
  popup.tempState = equalizer() as never;
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => (init?.method === 'GET'
    ? envelope(libraryWith(['p-1']))
    : new Response(JSON.stringify({ success: false, message: 'That name is taken.' }), { status: 400 }))) as typeof fetch;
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
  globalThis.fetch = (async () => envelope(library)) as typeof fetch;
  const state = { ...equalizer(), _activePreset: 'radio:high' } as never as { gains: number[]; _activePreset: string };
  assert.equal(await loadVoicePreset(state as never, 'radio'), true);
  assert.deepEqual([state._activePreset, state.gains], ['radio:high', [3, 3, 3]]);
  assert.equal(await loadVoicePreset(state as never, 'gone'), false);
  globalThis.fetch = (async () => { throw new Error('down'); }) as typeof fetch;
  assert.equal(await loadVoicePreset(state as never, 'flat'), false);
  assert.deepEqual([state._activePreset, state.gains], ['radio:high', [3, 3, 3]]);
  bridge.online = false;
  let calledOffline = false;
  globalThis.fetch = (async () => { calledOffline = true; return envelope(library); }) as typeof fetch;
  assert.equal(await loadVoicePreset(state as never, 'radio'), false);
  assert.equal(calledOffline, false);
});

test('reopening the popup during an in-flight mutation preserves the mutation lock and clears it on completion', async () => {
  let finishFirst = (): void => {};
  let writes = 0;
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => {
    if (init?.method === 'GET') return envelope(libraryWith(['p-1']));
    writes += 1;
    await new Promise<void>((resolve) => { finishFirst = resolve; });
    return envelope(libraryWith(['p-1']));
  }) as typeof fetch;
  popup.nodeType = 'eq';
  popup.tempState = equalizer() as never;
  assert.equal(await loadEqLibrary(), true);
  const first = renamePreset('p-1', 'First');
  assert.equal(eqPresetState.busy, true);
  popup.tempState = equalizer() as never;
  assert.equal(await loadEqLibrary(), true);
  assert.equal(eqPresetState.busy, true, 'reopening must not release the mutation lock');
  const second = await saveAsPreset('Second');
  assert.equal(second.outcome, 'notSent');
  assert.equal(writes, 1);
  finishFirst();
  assert.deepEqual(await first, { outcome: 'done' });
  assert.equal(eqPresetState.busy, false, 'completing the stale mutation must release the lock');
});

test('saveAsPreset does not overwrite _activePreset if the curve changed while saving', async () => {
  let finishSave = (): void => {};
  const savedLibrary = { ...libraryWith(['p-1', 'p-new']), saved_id: 'p-new' };
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => {
    if (init?.method === 'GET') return envelope(libraryWith(['p-1']));
    await new Promise<void>((resolve) => { finishSave = resolve; });
    return envelope(savedLibrary);
  }) as typeof fetch;
  popup.nodeType = 'eq';
  const eq = { ...equalizer(), _activePreset: null as string | null };
  popup.tempState = eq as never;
  await loadEqLibrary();
  const saving = saveAsPreset('New');
  assert.equal(choosePreset('flat'), true);
  finishSave();
  assert.deepEqual(await saving, { outcome: 'done' });
  assert.equal(popup.tempState?._activePreset, 'flat');
});

test('an earlier loadEqLibrary resolving after a mutation does not overwrite the newer library', async () => {
  let finishLoad = (): void => {};
  globalThis.fetch = (async (_url: unknown, init?: RequestInit) => {
    if (init?.method === 'GET') {
      await new Promise<void>((resolve) => { finishLoad = resolve; });
      return envelope(libraryWith(['p-old']));
    }
    return envelope(libraryWith(['p-old', 'p-new']));
  }) as typeof fetch;
  popup.nodeType = 'eq';
  popup.tempState = equalizer() as never;
  const loading = loadEqLibrary();
  assert.deepEqual(await renamePreset('p-old', 'Renamed'), { outcome: 'done' });
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-old', 'p-new']);
  finishLoad();
  assert.equal(await loading, false);
  assert.deepEqual(eqPresetState.library?.own.map((own) => own.id), ['p-old', 'p-new']);
});

test('an error has a line only where the dialog is not tight', () => {
  assert.equal(errorPlace(false, true), 'line');
  assert.equal(errorPlace(false, false), 'line');
  assert.equal(errorPlace(true, true), 'message'); // a refused change
  assert.equal(errorPlace(true, false), 'tooltip'); // a list that did not load
});
