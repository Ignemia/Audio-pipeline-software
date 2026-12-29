// The wires after a card is added, removed or connected, and what the app is told about them.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { holdNext, resetPage, sentTo, settle } from './appHarness.ts';
import type { NodeId } from '../src/types/pipeline.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { readSettingsDocument } = await import('../src/workstation/settingsDocument.ts');
const { applyHydratedSettings } = await import('../src/workstation/settingsHydration.ts');
const { activeNodes, CANONICAL_MAIN_CHAIN, graphEdges } = await import('../src/workstation/wsState.ts');
const { addNode, connectNodes, disconnectNode, removeEdge, removeNode, resetDefaultWiring } = await import('../src/workstation/wsGraph.ts');

const EDGES = 'POST /api/graph/edges';

/** The wires as "from to pin", sorted. */
const wires = (): string[] => graphEdges.value.map(({ fromNode, toNode, toPin }) => `${fromNode} ${toNode} ${toPin}`).sort();

/** Puts these nodes on the canvas, wired one after the other. */
function chain(...nodes: NodeId[]): void {
  activeNodes.clear();
  for (const id of nodes) activeNodes.add(id);
  graphEdges.value = nodes.slice(1).map((id, at) => ({ id: `w${at}`, fromNode: nodes[at], fromPin: 'pin-out', toNode: id, toPin: 'pin-in' }));
}

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
  chain('input', 'gate', 'comp', 'output');
});

test('a new card lands between its neighbours of the usual order', () => {
  addNode('hpf');
  const order = CANONICAL_MAIN_CHAIN.filter((id) => activeNodes.has(id));
  assert.deepEqual(wires(), order.slice(1).map((id, at) => `${order[at]} ${id} pin-in`).sort());
});

test('a new card goes into the sound path, past a card that is not wired', () => {
  connectNodes('input', 'pin-out', 'comp', 'pin-in');
  graphEdges.value = graphEdges.value.filter((wire) => wire.toNode !== 'gate' && wire.fromNode !== 'gate');
  addNode('aec');
  assert.deepEqual(wires(), ['aec comp pin-in', 'comp output pin-in', 'input aec pin-in']);
});

test('a card that leads out of the sound path does not take the new one with it', () => {
  connectNodes('input', 'pin-out', 'comp', 'pin-in'); // the gate still hears the microphone
  addNode('aec');
  assert.deepEqual(wires(), ['aec comp pin-in', 'comp output pin-in', 'input aec pin-in', 'input gate pin-in']);
});

test('without a wired path a new card gets no wires', () => {
  graphEdges.value = graphEdges.value.filter(({ toNode }) => toNode !== 'output');
  const before = wires();
  addNode('aec');
  assert.equal(activeNodes.has('aec'), true);
  assert.deepEqual(wires(), before);
});

test('removing a card closes the gap, and adding it again gives the same wires', () => {
  const before = wires();
  removeNode('gate');
  assert.deepEqual(wires(), ['comp output pin-in', 'input comp pin-in']);
  addNode('gate');
  assert.deepEqual(wires(), before);
});

test('a card without a way in or out leaves no wire behind', () => {
  graphEdges.value = graphEdges.value.filter(({ toNode }) => toNode !== 'gate');
  removeNode('gate');
  assert.deepEqual(wires(), ['comp output pin-in']);
});

test('the microphone and the output cannot be removed', async () => {
  const before = wires();
  removeNode('input');
  removeNode('output');
  await settle();
  assert.deepEqual(wires(), before);
  assert.equal(activeNodes.has('input') && activeNodes.has('output'), true);
  assert.equal(sentTo(EDGES).length, 0);
});

test('an input takes one wire: a new one replaces the old', () => {
  assert.equal(connectNodes('input', 'pin-out', 'comp', 'pin-in'), true);
  assert.deepEqual(wires(), ['comp output pin-in', 'input comp pin-in', 'input gate pin-in']);
  assert.equal(connectNodes('comp', 'pin-out', 'comp', 'pin-in'), false, 'a node cannot feed itself');
  assert.equal(graphEdges.value.length, 3);
});

test('the noise cancelling pair is wired together and leaves together', () => {
  addNode('anc_input');
  assert.equal(graphEdges.value.length, 3, 'the second microphone alone changes no wire');
  addNode('anc_filter');
  const pair = ['anc_filter gate pin-in', 'anc_input anc_filter pin-in-anc', 'comp output pin-in', 'gate comp pin-in', 'input anc_filter pin-in-main'];
  assert.deepEqual(wires(), pair);
  resetDefaultWiring();
  assert.deepEqual(wires(), pair);
  removeNode('anc_input');
  assert.equal(activeNodes.has('anc_filter'), false);
  assert.deepEqual(wires(), ['comp output pin-in', 'gate comp pin-in', 'input gate pin-in']);
});

test('without gate and echo canceller the noise cancelling feeds the first filter that is there', () => {
  chain('input', 'hpf', 'comp', 'output');
  const before = wires();
  addNode('anc_input');
  addNode('anc_filter');
  assert.deepEqual(wires(), [
    'anc_filter hpf pin-in', 'anc_input anc_filter pin-in-anc', 'comp output pin-in', 'hpf comp pin-in', 'input anc_filter pin-in-main',
  ]);
  removeNode('anc_input');
  assert.deepEqual(wires(), before);
});

test('the noise cancelling filter goes into the sound path, past a card that is not wired', () => {
  disconnectNode('gate');
  connectNodes('input', 'pin-out', 'comp', 'pin-in');
  addNode('anc_input');
  addNode('anc_filter');
  assert.deepEqual(wires(), ['anc_filter comp pin-in', 'anc_input anc_filter pin-in-anc', 'comp output pin-in', 'input anc_filter pin-in-main']);
});

test('the noise cancelling pair leaves the voice on its way, past a card that is not wired', () => {
  addNode('anc_input');
  addNode('anc_filter');
  disconnectNode('gate');
  connectNodes('anc_filter', 'pin-out', 'comp', 'pin-in');
  removeNode('anc_input');
  assert.deepEqual(wires(), ['comp output pin-in', 'input comp pin-in']);
});

test('removing only the noise cancelling filter leaves the voice on its way to the output', () => {
  const before = wires();
  addNode('anc_input');
  addNode('anc_filter');
  removeNode('anc_filter');
  assert.equal(activeNodes.has('anc_input'), true);
  assert.deepEqual(wires(), before);
});

test('the noise cancelling filter needs its microphone first', () => {
  const before = wires();
  addNode('anc_filter');
  assert.equal(activeNodes.has('anc_filter'), false);
  assert.deepEqual(wires(), before);
});

test('the main input and the noise input of the filter are two inputs', () => {
  addNode('anc_input');
  addNode('anc_filter');
  connectNodes('gate', 'pin-out', 'anc_filter', 'pin-in-anc');
  assert.ok(wires().includes('input anc_filter pin-in-main'));
  assert.ok(wires().includes('gate anc_filter pin-in-anc'));
  assert.equal(wires().includes('anc_input anc_filter pin-in-anc'), false);
});

test('the app is told all wires and all cards', async () => {
  addNode('anc_input');
  addNode('anc_filter');
  await settle();
  const body = sentTo(EDGES).at(-1) as { edges: Record<string, unknown>[]; active_nodes: string[] };
  assert.deepEqual(body.active_nodes, ['input', 'gate', 'comp', 'output', 'anc_input', 'anc_filter']);
  assert.equal(body.edges.length, 5);
  const reference = body.edges.find((wire) => wire.isAnc);
  assert.deepEqual({ ...reference, id: '' }, {
    id: '', fromNode: 'node-anc-input', fromPin: 'pin-out', toNode: 'node-anc-filter', toPin: 'pin-in-anc', isAnc: true,
  });
  assert.equal(body.edges.filter((wire) => 'isAnc' in wire).length, 1);
});

test('two quick changes send the wires of both', async () => {
  removeEdge('w0');
  removeEdge('w1');
  await settle();
  assert.deepEqual(sentTo(EDGES).map(({ edges }) => (edges as unknown[]).length), [2, 1]);
  assert.deepEqual(wires(), ['comp output pin-in']);
});

test('a refused second change goes back to the wires of the first', async () => {
  removeEdge('w0');
  await settle();
  const saved = wires();
  const release = holdNext(EDGES);
  removeEdge('w1');
  assert.equal(graphEdges.value.length, 1, 'the change shows at once');
  release({ isRefused: true });
  await settle();
  assert.deepEqual(wires(), saved);
});

test('a second quick change waits for the first answer, and both refused leave the wires of the app', async () => {
  const saved = wires();
  const answerFirst = holdNext(EDGES);
  const answerSecond = holdNext(EDGES);
  removeEdge('w0');
  removeNode('comp');
  await settle();
  assert.equal(sentTo(EDGES).length, 1, 'the second change waits');
  answerFirst({ isRefused: true });
  await settle();
  assert.equal(sentTo(EDGES).length, 2);
  assert.equal(activeNodes.has('comp'), false, 'the newer change still waits for its own answer');
  answerSecond({ isLost: true });
  await settle();
  assert.deepEqual(wires(), saved);
  assert.equal(activeNodes.has('comp'), true);
});

test('settings that replace the page stay when an older change is refused afterwards', async () => {
  const answer = holdNext(EDGES);
  removeEdge('w0');
  await settle();
  const saved = { schema_version: 1, graph: { active_nodes: ['input', 'output'], edges: [{ source_id: 'input', target_id: 'output' }] } };
  assert.equal(applyHydratedSettings(readSettingsDocument(saved)), true);
  answer({ isRefused: true });
  await settle();
  assert.deepEqual(wires(), ['input output pin-in']);
});
