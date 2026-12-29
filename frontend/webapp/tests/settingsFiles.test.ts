// What counts as a settings file, without asking the app.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { requests, resetPage } from './appHarness.ts';

const { readSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

beforeEach(resetPage);

test('a settings file is a file with one JSON object', async () => {
  const file = (content: string): File => ({ size: content.length, text: async () => content }) as unknown as File;
  assert.deepEqual(await readSettingsFile(file('{"nodes":{}}')), { nodes: {} });
  for (const content of ['', '[1]', 'null', '"text"']) assert.equal(await readSettingsFile(file(content)), null, content);
  assert.deepEqual(requests, []);
});
