// The page shows a change only as far as the app has it.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { SaveAnswer } from '../src/workstation/savedChange.ts';
import { answers, holdNext, resetPage, settle } from './appHarness.ts';

const { forgetOpenChanges, keepWhenSaved, saveChange } = await import('../src/workstation/savedChange.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { readWiring } = await import('../src/workstation/pageValues.ts');
const { createRequestLine } = await import('../src/workstation/requestLine.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');
const { selectGlobalMode } = await import('../src/workstation/settingsEdit.ts');
const { enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');
const { setNodeBypassed } = await import('../src/workstation/wsGraph.ts');
const { globalState, graphEdges, nodeStates } = await import('../src/workstation/wsState.ts');

test('a node keeps a change that was taken, or that no app could take, and drops a refused one', async () => {
  for (const [isRefused, isOnline, isKept] of [[false, true, true], [true, true, false], [true, false, true]]) {
    resetPage();
    connection.online = isOnline;
    answers['PUT /api/nodes/gate'] = { isRefused };
    Object.assign(globalState, { activeOverarching: 'close_balanced' });
    nodeStates.gate.bypassed = false;
    await setNodeBypassed('gate', true);
    assert.deepEqual([nodeStates.gate.bypassed, globalState.activeOverarching], isKept ? [true, 'custom'] : [false, 'close_balanced']);
  }
});

/** Change the wires now; the result ends the request with the app's answer. */
function changeWires(id: string): { answer: (isTaken: boolean) => void; done: Promise<boolean> } {
  const before = readWiring();
  graphEdges.value = [{ id, fromNode: 'input', fromPin: 'pin-out', toNode: 'output', toPin: 'pin-in' }];
  let answer: (isTaken: boolean) => void = () => {};
  const answered = new Promise<boolean>((done) => (answer = done));
  return { answer, done: keepWhenSaved({ wiring: readWiring() }, { wiring: before }, () => answered) };
}
const shownWire = (): string => graphEdges.value[0].id;

test('a refused change goes back to what the app took last, and never over a newer one', async () => {
  connection.online = true;
  const cases: Array<[boolean, boolean, string]> = [[true, true, 'second'], [true, false, 'first'], [false, true, 'second'], [false, false, 'start']];
  for (const [isFirstTaken, isSecondTaken, expected] of cases) {
    graphEdges.value = [{ ...graphEdges.value[0], id: 'start' }];
    const first = changeWires('first');
    const second = changeWires('second');
    first.answer(isFirstTaken);
    assert.equal(await first.done, isFirstTaken);
    assert.equal(shownWire(), 'second', 'the newer change still waits');
    second.answer(isSecondTaken);
    assert.equal(await second.done, isSecondTaken);
    assert.equal(shownWire(), expected);
  }
});

test('nothing is taken back without an app, or after other settings replaced the page', async () => {
  for (const isReplaced of [false, true]) {
    connection.online = isReplaced;
    const change = changeWires('mine');
    if (isReplaced) forgetOpenChanges();
    change.answer(false);
    assert.equal(await change.done, false);
    assert.equal(shownWire(), 'mine');
  }
});

test('a line sends the next request only after the answer to the one before, also a failed one', async () => {
  const line = createRequestLine();
  const sent: string[] = [];
  let fail: (reason: Error) => void = () => {};
  const first = line(() => {
    sent.push('first');
    return new Promise((_, reject) => (fail = reject));
  });
  const second = line(async () => sent.push('second'));
  await settle();
  assert.deepEqual(sent, ['first']);
  fail(new Error('gone'));
  await assert.rejects(first);
  assert.equal(await second, 2);
});

test('a change taken after other settings replaced the page is shown again, a value the app names first', async () => {
  connection.online = true;
  for (const [answer, expected] of [[true, '64'], [{ buffer: '512' }, '512'], [false, '256']] as const) {
    globalState.buffer = '128';
    let release: (answer: SaveAnswer) => void = () => {};
    const done = saveChange({ buffer: '64' }, () => new Promise((give) => (release = give)));
    globalState.buffer = '256';
    forgetOpenChanges();
    release(answer);
    await done;
    assert.equal(globalState.buffer, expected);
  }
});

test('a change taken late never covers one made on the new page, which goes back to it when refused', async () => {
  connection.online = true;
  for (const isNewerTaken of [true, false]) {
    const releases: Array<(isTaken: boolean) => void> = [];
    const save = (): Promise<boolean> => new Promise((give) => releases.push(give));
    const older = saveChange({ buffer: '64' }, save);
    globalState.buffer = '256';
    forgetOpenChanges();
    const newer = saveChange({ buffer: '1024' }, save);
    releases[0](true);
    await older;
    assert.equal(globalState.buffer, '1024');
    releases[1](isNewerTaken);
    await newer;
    assert.equal(globalState.buffer, isNewerTaken ? '1024' : '64');
  }
});

/** Start an import that brings other gate values, make a change while it waits, and let the app answer. */
async function changeDuringImport(change: () => unknown): Promise<void> {
  resetPage();
  connection.online = true;
  Object.assign(nodeStates.gate, { bypassed: false, thresh: -40, mode: 'basic' });
  const releaseImport = holdNext('POST /api/settings/import');
  const releaseGate = holdNext('PUT /api/nodes/gate');
  const imported = importSettingsFile({ size: 2, text: async () => '{}' } as unknown as File);
  await settle();
  change();
  await settle();
  releaseImport({ data: { settings: { nodes: { gate: { params: { thresh: -55 }, mode: 'basic' } } }, report: {}, hydration: {} } });
  await imported;
  releaseGate();
  await settle();
}

test('a filter switched off during an import is shown off, with the values it was sent with', async () => {
  await changeDuringImport(() => setNodeBypassed('gate', true));
  assert.deepEqual([nodeStates.gate.bypassed, nodeStates.gate.thresh], [true, -40]);
  assert.equal(globalState.activeOverarching, 'custom');
});

test('a detail level saved during an import leaves the imported values of the filters', async () => {
  await changeDuringImport(() => {
    enterSettings();
    selectGlobalMode('adv');
    saveSettings();
  });
  assert.deepEqual([globalState.appMode, nodeStates.gate.mode, nodeStates.gate.thresh], ['adv', 'adv', -55]);
});
