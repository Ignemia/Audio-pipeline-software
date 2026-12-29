// The order of the nodes, worked out from the wires alone.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { signalOrder, wiredChain, type Wire } from '../src/workstation/graphOrder.ts';

/** Wires written as "from>to". */
const wires = (...texts: string[]): Wire[] => texts.map((text) => ({ fromNode: text.split('>')[0], toNode: text.split('>')[1] }));
const chain = (ids: string[], ...texts: string[]): string[] => wiredChain(ids, wires(...texts), 'input', 'output');

test('the wires give the order, and equal nodes keep the one they came in', () => {
  assert.deepEqual(signalOrder(['input', 'gate', 'eq', 'output'], wires('input>eq', 'eq>gate', 'gate>output')), ['input', 'eq', 'gate', 'output']);
  assert.deepEqual(signalOrder(['c', 'a', 'b'], []), ['c', 'a', 'b']);
  assert.deepEqual(signalOrder(['x', 'c', 'a'], wires('x>a', 'x>c')), ['x', 'c', 'a']);
});

test('two ways into the output both belong to the chain, a dead end does not', () => {
  const ids = ['input', 'anc_input', 'anc_filter', 'eq', 'output'];
  assert.deepEqual(chain(ids, 'input>anc_filter', 'anc_input>anc_filter', 'anc_filter>output', 'input>eq'), ['input', 'anc_input', 'anc_filter', 'output']);
});

test('no chain without both ends or a way between them', () => {
  assert.deepEqual(chain(['input', 'gate'], 'input>gate'), []);
  assert.deepEqual(chain(['input', 'gate', 'output'], 'gate>output'), []);
});

test('a wire to a node that is not there, or from a node to itself, counts for nothing', () => {
  assert.deepEqual(chain(['input', 'gate', 'output'], 'input>gate', 'gate>gate', 'gate>output', 'gate>moon'), ['input', 'gate', 'output']);
});

test('a loop does not hang the page', () => {
  assert.deepEqual(signalOrder(['a', 'b', 'c'], wires('a>b', 'b>a')), ['c']);
  assert.deepEqual(chain(['input', 'gate', 'eq', 'output'], 'input>gate', 'gate>eq', 'eq>gate', 'gate>output'), ['input', 'gate', 'eq', 'output']);
});
