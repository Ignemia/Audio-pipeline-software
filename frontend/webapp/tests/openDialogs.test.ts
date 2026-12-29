// Compare asks this before it takes a key: under a dialog the key belongs to the dialog.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { isDialogOpen } = await import('../src/workstation/openDialogs.ts');
const { profileStore } = await import('../src/workstation/profileList.ts');
const { ui } = await import('../src/workstation/wsState.ts');

test('each dialog and the help popover count as open', () => {
  assert.equal(isDialogOpen(), false);
  profileStore.open = true;
  assert.equal(isDialogOpen(), true);
  profileStore.open = false;
  ui.importReportOpen = true;
  assert.equal(isDialogOpen(), true);
  ui.importReportOpen = false;
  ui.healthOpen = true;
  assert.equal(isDialogOpen(), true);
  ui.healthOpen = false;
  ui.help = { key: 'comp_ratio', anchor: { left: 0, top: 0, bottom: 0 } };
  assert.equal(isDialogOpen(), true);
  ui.help = null;
  assert.equal(isDialogOpen(), false);
});
