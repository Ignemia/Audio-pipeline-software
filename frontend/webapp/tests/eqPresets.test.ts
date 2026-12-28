// M14 task 14-002: the preset bar of the equalizer popup (list, pitch, Custom, library replies).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { reactive } from 'vue';
import { createPreset, fetchLibrary, parseLibrary, removePreset, updatePreset } from '../src/workstation/eqPresetApi.ts';
import {
  activePreset, builtinKey, curveFromState, curveOfKey, eqPresetName, guardActivePreset, hiddenPresets, keyForOption, loadPreset, ownKey,
  parsePresetKey, pitchesOf, pitchFor, pitchLabel, presetOptions, settleActivePreset,
} from '../src/workstation/eqPresets.ts';
import type { EqPresetCurve, EqPresetLibrary } from '../src/workstation/eqPresets.ts';
import { bandFrequencies, bandLists } from '../src/workstation/eqMath.ts';
import type { NodeBaseState } from '../src/types/pipeline.ts';

const FREQS = bandFrequencies(15);
/** The same gain in all 15 bands. */
const flat = (db: number): number[] => new Array<number>(15).fill(db);
const ownCurve: EqPresetCurve = {
  bandCount: 3, frequencies: [100, 1000, 8000], gains: [1, -2, 3], slopes: [0, 4, 0], slopeManual: [0, 1, 0],
  curveType: 'handles',
};

/** What the backend answers: four built-in and two own presets. */
const reply = () => ({
  frequencies: FREQS,
  presets: [
    { id: 'flat', title: 'Flat', note: '', hidden: false, curves: { general: flat(0) } },
    { id: 'radio', title: 'Radio Host', note: '', hidden: false, curves: { low: flat(1), general: flat(2), high: flat(3) } },
    { id: 'walkie', title: 'Walkie Talkie', note: '', hidden: true, curves: { general: flat(-18) } },
    { id: 'extreme', title: 'For Extreme Voices', note: 'Keeps them natural', hidden: false, curves: { low: flat(4), high: flat(5) } },
  ],
  own: [
    { id: 'mine', title: 'Mine', hidden: false, curve: ownCurve },
    { id: 'old', title: 'Old', hidden: true, curve: ownCurve },
  ],
});

/** The reply as the page reads it. */
const library = (): EqPresetLibrary => parseLibrary(reply())!;

/** An equalizer whose curve is no preset. */
const state = (): NodeBaseState => ({
  bypassed: false, outGain: 3.5, lockHorizontal: false, lockVertical: true, curveType: 'bezier',
  bandCount: 10, frequencies: bandFrequencies(10), gains: new Array(10).fill(1), slopes: new Array(10).fill(2),
  slopeManual: new Array(10).fill(1),
});

test('the library reply is read, and refused when anything in it is wrong', () => {
  assert.equal(library().presets.length, 4);
  assert.equal(library().own[0].curve.curveType, 'handles');
  assert.equal(parseLibrary(null), null);
  assert.equal(parseLibrary({ ...reply(), own: undefined }), null);
  const short = reply();
  short.presets[0].curves = { general: [0, 0] };
  assert.equal(parseLibrary(short), null);
  const bad = reply();
  bad.own[0].curve = { ...ownCurve, gains: [1] };
  assert.equal(parseLibrary(bad), null);
  const strange = reply();
  strange.own[0].curve = { ...ownCurve, curveType: 'zigzag' as never };
  assert.equal(parseLibrary(strange), null);
  assert.equal(parseLibrary({ ...reply(), frequencies: [] }), null);
  const tiny = reply();
  tiny.own[0].curve = {
    bandCount: 1, frequencies: [1000], gains: [0], slopes: [0], slopeManual: [0], curveType: 'pchip',
  };
  assert.equal(parseLibrary(tiny), null);
});

test('preset keys are read in the three forms of the contract only', () => {
  assert.deepEqual(parsePresetKey('flat'), { own: false, id: 'flat', pitch: null });
  assert.deepEqual(parsePresetKey('radio:high'), { own: false, id: 'radio', pitch: 'high' });
  assert.deepEqual(parsePresetKey('own:a-1'), { own: true, id: 'a-1', pitch: null });
  for (const key of [null, undefined, '', 'own', 'own:', 'radio:loud', 'radio:low:x', 7]) assert.equal(parsePresetKey(key), null);
});

test('a key that names no curve means Custom', () => {
  const lib = library();
  assert.equal(activePreset(lib, 'radio:low')?.pitch, 'low');
  assert.equal(activePreset(lib, 'own:mine')?.title, 'Mine');
  for (const key of ['radio', 'flat:general', 'extreme:general', 'broadcast', 'own:gone', null]) {
    assert.equal(activePreset(lib, key), null, String(key));
  }
});

test('pitch: General first, Very high for the extreme voices, a chosen one is kept where it exists', () => {
  const [plain, radio, , extreme] = library().presets;
  assert.equal(pitchFor(radio, null), 'general');
  assert.equal(pitchFor(extreme, null), 'high');
  assert.equal(pitchFor(extreme, 'general'), 'high');
  assert.equal(pitchFor(extreme, 'low'), 'low');
  assert.equal(pitchFor(radio, 'high'), 'high');
  assert.deepEqual(pitchesOf(extreme), ['low', 'high']);
  assert.equal(builtinKey(plain, 'high'), 'flat');
  assert.equal(builtinKey(radio, 'low'), 'radio:low');
  assert.equal(keyForOption(library(), 'extreme', null), 'extreme:high');
  assert.equal(keyForOption(library(), 'own:mine', 'low'), 'own:mine');
  assert.equal(keyForOption(library(), 'own:gone', null), null);
  assert.equal(keyForOption(library(), '', null), null);
  assert.deepEqual(activePreset(library(), 'flat')?.pitches, []);
});

test('the extreme voices have their own pitch names', () => {
  assert.deepEqual([pitchLabel('radio', 'low'), pitchLabel('radio', 'general'), pitchLabel('radio', 'high')], ['Low', 'General', 'High']);
  assert.deepEqual([pitchLabel('extreme', 'low'), pitchLabel('extreme', 'high')], ['Very deep', 'Very high']);
});

test('the list leaves hidden presets out, except the active one', () => {
  const lib = library();
  /** The keys in the select list, built-in and own, while key is active. */
  const values = (key: string | null) => {
    const options = presetOptions(lib, key);
    return [options.builtins.map((o) => o.value), options.own.map((o) => o.value)];
  };
  assert.deepEqual(values(null), [['flat', 'radio', 'extreme'], ['own:mine']]);
  assert.deepEqual(values('walkie'), [['flat', 'radio', 'walkie', 'extreme'], ['own:mine']]);
  assert.deepEqual(values(ownKey('old')), [['flat', 'radio', 'extreme'], ['own:mine', 'own:old']]);
  assert.deepEqual(hiddenPresets(lib).map((one) => one.id), ['walkie', 'old']);
});

test('loading a built-in sets fifteen bands and pchip, and leaves output gain and locks', () => {
  const eq = state();
  assert.equal(loadPreset(eq, library(), 'radio:high'), true);
  assert.equal(eq._activePreset, 'radio:high');
  assert.deepEqual([eq.bandCount, eq.curveType], [15, 'pchip']);
  assert.deepEqual(eq.frequencies, FREQS);
  assert.deepEqual(eq.gains, flat(3));
  assert.deepEqual(eq.slopes, flat(0));
  assert.deepEqual(eq.slopeManual, flat(0));
  assert.deepEqual([eq.outGain, eq.lockHorizontal, eq.lockVertical], [3.5, false, true]);
  assert.equal(loadPreset(eq, library(), 'own:gone'), false);
  assert.equal(eq._activePreset, 'radio:high');
});

test('loading an own preset brings its bands, handles and curve type', () => {
  const eq = state();
  loadPreset(eq, library(), 'own:mine');
  assert.deepEqual(curveFromState(eq), ownCurve);
  (eq.gains as number[])[0] = 9;
  assert.deepEqual(curveOfKey(library(), 'own:mine')!.gains, ownCurve.gains);
});

test('every change of the curve selects Custom; output gain, locks and rounding do not', () => {
  const lib = library();
  /** The active preset after an edit of a freshly loaded one. */
  const changed = (edit: (eq: NodeBaseState) => void, key = 'radio:general'): unknown => {
    const eq = state();
    loadPreset(eq, lib, key);
    edit(eq);
    settleActivePreset(eq, lib);
    return eq._activePreset;
  };
  assert.equal(changed(() => {}), 'radio:general');
  assert.equal(changed((eq) => { eq.outGain = -6; eq.lockVertical = false; eq.lockHorizontal = true; eq.bypassed = true; }), 'radio:general');
  assert.equal(changed((eq) => { (eq.gains as number[])[3] += 0.01; (eq.frequencies as number[])[3] += 0.01; }), 'radio:general');
  assert.equal(changed((eq) => { (eq.gains as number[])[3] += 0.1; }), null);
  assert.equal(changed((eq) => { (eq.frequencies as number[])[3] += 1; }), null);
  assert.equal(changed((eq) => { eq.curveType = 'bezier'; }), null);
  assert.equal(changed((eq) => { Object.assign(eq, bandLists(FREQS, eq.gains as number[], 10)); }), null);
  assert.equal(changed((eq) => { (eq.slopes as number[])[3] = 5; (eq.slopeManual as number[])[3] = 1; }), null);
  assert.equal(changed((eq) => { (eq.slopes as number[])[1] = 5; }, 'own:mine'), null);
  // A slope that was not set by hand is not used by the curve.
  assert.equal(changed((eq) => { (eq.slopes as number[])[0] = 5; }, 'own:mine'), 'own:mine');
});

test('the guard selects Custom at once and lets presets load over each other', () => {
  const lib = library();
  const eq = reactive(state());
  const stop = guardActivePreset(() => ({ state: eq, library: lib }));
  for (const key of ['radio:low', 'radio:high', 'own:mine', 'walkie', 'extreme:low']) {
    loadPreset(eq, lib, key);
    assert.equal(eq._activePreset, key);
  }
  (eq.gains as number[])[2] = 7;
  assert.equal(eq._activePreset, null, 'synchronously, before the update for this change is sent');
  loadPreset(eq, lib, 'flat');
  assert.equal(eq._activePreset, 'flat');
  eq.curveType = 'bspline';
  assert.equal(eq._activePreset, null);
  eq._activePreset = 'broadcast';
  assert.equal(eq._activePreset, null, 'an old preset name is Custom');
  stop();
});

interface Sent { method: string; path: string; body: unknown }

/** Run a request against one prepared reply; return what was sent and the result. */
async function withServer(status: number, envelope: unknown, run: () => Promise<unknown>): Promise<[Sent, unknown]> {
  const sent: Sent = { method: '', path: '', body: undefined };
  const real = globalThis.fetch;
  globalThis.fetch = (async (path: string, init: RequestInit) => {
    Object.assign(sent, { method: init.method, path, body: init.body ? JSON.parse(String(init.body)) : undefined });
    return new Response(JSON.stringify(envelope), { status });
  }) as typeof fetch;
  try {
    return [sent, await run()];
  } finally {
    globalThis.fetch = real;
  }
}

test('the four requests follow the contract', async () => {
  const ok = { success: true, data: { ...reply(), saved_id: 'new-1' } };
  let [sent, result] = await withServer(200, ok, () => fetchLibrary());
  assert.deepEqual([sent.method, sent.path], ['GET', '/api/eq/presets']);
  assert.equal((result as { ok: boolean }).ok, true);
  [sent, result] = await withServer(200, ok, () => createPreset('Mine 2', ownCurve));
  assert.deepEqual(sent, { method: 'POST', path: '/api/eq/presets', body: { title: 'Mine 2', curve: ownCurve } });
  assert.equal((result as { savedId: string }).savedId, 'new-1');
  [sent] = await withServer(200, ok, () => updatePreset('mine', { hidden: true }));
  assert.deepEqual(sent, { method: 'PUT', path: '/api/eq/presets/mine', body: { hidden: true } });
  [sent] = await withServer(200, ok, () => removePreset('mine'));
  assert.deepEqual([sent.method, sent.path, sent.body], ['DELETE', '/api/eq/presets/mine', undefined]);
});

test('a refused or unreadable reply gives the backend\'s text, never a library', async () => {
  const [, refused] = await withServer(400, { success: false, message: 'That name is taken.' }, () => createPreset('Flat', ownCurve));
  assert.deepEqual(refused, { ok: false, error: 'That name is taken.' });
  const [, unreadable] = await withServer(200, { success: true, data: {} }, () => fetchLibrary());
  assert.equal((unreadable as { ok: boolean }).ok, false);
  const [, silent] = await withServer(200, {}, async () => {
    globalThis.fetch = (async () => { throw new TypeError('offline'); }) as typeof fetch;
    return fetchLibrary();
  });
  assert.equal((silent as { ok: boolean }).ok, false);
});

test('the graph card names the saved preset', () => {
  const library = parseLibrary(reply())!;
  const radio = library.presets.find((one) => one.id === 'radio')!;
  const extreme = library.presets.find((one) => one.id === 'extreme')!;
  assert.equal(eqPresetName(builtinKey(radio, 'low')), 'Radio');
  assert.equal(eqPresetName(builtinKey(radio, null)), 'Radio');
  assert.equal(eqPresetName(builtinKey(extreme, 'high')), 'Extreme');
  assert.equal(eqPresetName(ownKey('mine')), 'My preset');
  assert.equal(eqPresetName(undefined), 'Custom');
});
