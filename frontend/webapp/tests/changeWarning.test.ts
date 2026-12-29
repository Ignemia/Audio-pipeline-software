// A change that is in use but could not be saved stays on the page, with the app's reason.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { syncGraphEdges } = await import('../src/workstation/graphSave.ts');
const { saveGlobalSettingsAndSay, sendFullSettings } = await import('../src/workstation/settingsSave.ts');
const { syncAudition } = await import('../src/workstation/wsAudition.ts');
const { graphEdges, ui } = await import('../src/workstation/wsState.ts');

const WARNING = 'The change is in use, but it could not be saved: The disk is full.';

beforeEach(() => {
  resetPage();
  connection.online = true;
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

test('wires that are in use but not saved stay as they are', async () => {
  answers['POST /api/graph/edges'] = { data: { warning: WARNING } };
  const drawn = graphEdges.value;
  assert.equal(await syncGraphEdges([]), true);
  assert.equal(graphEdges.value, drawn);
  assert.deepEqual([ui.toast.message, ui.toast.variant], [WARNING, 'error']);
});

test('a choice of what is heard that is not saved stays, with the reason', async () => {
  answers['POST /api/audition'] = { data: { mode: 'solo', selected_node_ids: ['gate'], warning: WARNING } };
  assert.equal(await syncAudition(['gate']), true);
  assert.equal(ui.toast.message, WARNING);
});

test('a setting that is in use but not saved is not called saved', async () => {
  answers['PUT /api/global'] = { data: { engine_config: {}, warning: WARNING } };
  assert.equal(await saveGlobalSettingsAndSay({ app_mode: 'adv' }), true);
  assert.equal(ui.toast.message, WARNING);
});

test('everything saved at once with an output that did not open is not called saved', async () => {
  answers['PUT /api/settings'] = { data: { settings: {}, warning: WARNING } };
  assert.ok(await sendFullSettings());
  assert.equal(ui.toast.message, WARNING);
});
