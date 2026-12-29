// The page shows a change only as far as the app has it.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';

const { forgetOpenChanges, keepWhenSaved } = await import('../src/workstation/savedChange.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { readWiring } = await import('../src/workstation/pageValues.ts');
const { createRequestLine } = await import('../src/workstation/requestLine.ts');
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
