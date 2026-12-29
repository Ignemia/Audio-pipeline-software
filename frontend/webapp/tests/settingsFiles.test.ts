// What is saved at once and what counts as a settings file, without asking the app.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { requests, resetPage } from './appHarness.ts';

const { readSettingsDocument } = await import('../src/workstation/settingsDocument.ts');
const { fullSettingsDocument } = await import('../src/workstation/settingsSave.ts');
const { activeNodes, globalState, graphEdges, nodeStates } = await import('../src/workstation/wsState.ts');
const { readSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

beforeEach(resetPage);

test('the full document reads back as what the page shows', () => {
  Object.assign(nodeStates.gate, { bypassed: true, mode: 'adv', thresh: -33 });
  const read = readSettingsDocument(fullSettingsDocument());
  assert.equal(read?.globals.bufferSize, parseInt(globalState.buffer, 10));
  assert.deepEqual(read?.activeNodes, [...activeNodes]);
  assert.equal(read?.edges?.length, graphEdges.value.length);
  const { params, ...gate } = read!.nodes.gate;
  assert.deepEqual(gate, { mode: 'adv', isBypassed: true, activePreset: nodeStates.gate._activePreset ?? null });
  assert.equal(params.thresh, -33);
  assert.equal('bypassed' in params || 'mode' in params, false);
});

test('a settings file is a file with one JSON object', async () => {
  const file = (content: string): File => ({ size: content.length, text: async () => content }) as unknown as File;
  assert.deepEqual(await readSettingsFile(file('{"nodes":{}}')), { nodes: {} });
  for (const content of ['', '[1]', 'null', '"text"']) assert.equal(await readSettingsFile(file(content)), null, content);
  assert.deepEqual(requests, []);
});
