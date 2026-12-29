// A wire changed while the app replaces the settings: page and app end with the same wiring.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { type Answer, answers, holdNext, resetPage, sentTo, settle } from './appHarness.ts';
import type { NodeId } from '../src/types/pipeline.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { applyProfile } = await import('../src/workstation/profilesStore.ts');
const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { addNode, connectNodes, disconnectNode, removeNode } = await import('../src/workstation/wsGraph.ts');
const { activeNodes, graphEdges } = await import('../src/workstation/wsState.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

const EDGES = 'POST /api/graph/edges';
const settingsFile = { size: 2, text: async () => '{}' } as unknown as File;
const REPLACEMENTS: Record<string, () => Promise<boolean>> = {
  'POST /api/settings/import': () => importSettingsFile(settingsFile),
  'POST /api/settings/reset': () => resetAllSettings(),
  'POST /api/profiles/apply': () => applyProfile('streaming', false),
};

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
});

/** The answer that brings these nodes, wired one after the other. */
function chainAnswer(...nodes: NodeId[]): Answer {
  const edges = nodes.slice(1).map((id, at) => ({ source_id: nodes[at], target_id: id }));
  return { data: { settings: { graph: { active_nodes: nodes, edges } }, report: {}, hydration: {} } };
}

/** The wires on the page as "from to". */
const shown = (): string[] => graphEdges.value.map(({ fromNode, toNode }) => `${fromNode} ${toNode}`).sort();

/** The wires last sent to the app as "from to". */
function sent(): string[] {
  const edges = sentTo(EDGES).at(-1)?.edges as Array<Record<string, string>>;
  return edges.map(({ fromNode, toNode }) => `${fromNode} ${toNode}`.replaceAll('node-', '').replaceAll('-', '_')).sort();
}

/** Start a replacement, change wires while it waits, then let the app answer. */
async function changeDuring(address: string, change: () => void, answer: Answer): Promise<void> {
  const release = holdNext(address);
  const replaced = REPLACEMENTS[address]();
  await settle();
  change();
  await settle();
  assert.equal(sentTo(EDGES).length, 0, 'the wires wait');
  release(answer);
  await replaced;
  await settle();
}

for (const address of Object.keys(REPLACEMENTS)) {
  test(`${address}: a waiting change is made on the new wiring`, async () => {
    await changeDuring(address, () => removeNode('gate'), chainAnswer('input', 'gate', 'aec', 'output'));
    assert.deepEqual(shown(), ['aec output', 'input aec']);
    assert.deepEqual(sent(), shown());
    assert.equal(activeNodes.has('gate'), false);
  });

  test(`${address}: a change that makes no sense on the new wiring is dropped`, async () => {
    await changeDuring(address, () => removeNode('gate'), chainAnswer('input', 'comp', 'output'));
    assert.deepEqual(shown(), ['comp output', 'input comp']);
    assert.equal(sentTo(EDGES).length, 0);
  });
}

const IMPORT = 'POST /api/settings/import';

test('a refused import leaves the waiting change as it was made', async () => {
  await changeDuring(IMPORT, () => removeNode('gate'), { isRefused: true });
  assert.equal(activeNodes.has('gate'), false);
  assert.deepEqual(sent(), shown());
});

test('two waiting changes both reach the new wiring', async () => {
  const change = (): void => {
    disconnectNode('gate');
    connectNodes('input', 'pin-out', 'aec', 'pin-in');
  };
  await changeDuring(IMPORT, change, chainAnswer('input', 'gate', 'aec', 'output'));
  assert.deepEqual(shown(), ['aec output', 'input aec']);
  assert.deepEqual(sent(), shown());
});

test('a change the app refuses on the new wiring goes back to the new wiring', async () => {
  answers[EDGES] = { isRefused: true };
  await changeDuring(IMPORT, () => removeNode('gate'), chainAnswer('input', 'gate', 'aec', 'output'));
  assert.deepEqual(shown(), ['aec output', 'gate aec', 'input gate']);
  assert.equal(activeNodes.has('gate'), true);
});

test('a card that the new settings bring too is not added twice', async () => {
  removeNode('hpf');
  await settle();
  resetPage();
  await changeDuring(IMPORT, () => addNode('hpf'), chainAnswer('input', 'hpf', 'output'));
  assert.deepEqual(shown(), ['hpf output', 'input hpf']);
  assert.equal(sentTo(EDGES).length, 0);
});

test('a change made on the new wiring while an older one waits is kept with it', async () => {
  const release = holdNext(IMPORT);
  const releaseRouting = holdNext('GET /api/output-routing');
  const replaced = importSettingsFile(settingsFile);
  await settle();
  removeNode('gate');
  release(chainAnswer('input', 'gate', 'aec', 'comp', 'output'));
  await settle();
  removeNode('comp');
  releaseRouting();
  await replaced;
  await settle();
  assert.deepEqual(shown(), ['aec output', 'input aec']);
  assert.deepEqual(sent(), shown());
});
