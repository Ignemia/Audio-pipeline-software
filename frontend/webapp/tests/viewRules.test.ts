// What another view hides, and what one press of Escape discards.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { APP_TABS } from '../src/constants/appTabs.ts';
import { escapeTarget, showsGraph, type EscapeFacts } from '../src/workstation/viewRules.ts';

const FACTS: EscapeFacts = { tab: 'graph', hasHelp: false, hasDelayList: false, hasHealth: false, hasProfiles: false, hasAddVirtualInput: false, hasImportReport: false };

test('node dialogs and the menu show on the graph only', () => {
  assert.deepEqual(APP_TABS.filter((tab) => showsGraph(tab.id)).map((tab) => tab.id), ['graph']);
});

test('Escape on Settings discards the settings and not the dialog that waits', () => {
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings' }), 'settings');
});

test('Escape takes what is on top first', () => {
  assert.equal(escapeTarget({ ...FACTS, hasHelp: true, hasProfiles: true }), 'help');
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings', hasDelayList: true }), 'delayList');
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings', hasHealth: true }), 'health');
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings', hasProfiles: true, hasImportReport: true }), 'profiles');
  assert.equal(escapeTarget({ ...FACTS, hasProfiles: true, hasAddVirtualInput: true }), 'profiles');
  assert.equal(escapeTarget({ ...FACTS, hasAddVirtualInput: true }), 'addVirtualInput');
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings', hasImportReport: true }), 'importReport');
  assert.equal(escapeTarget(FACTS), 'graph');
});

test('Escape closes RaAddVirtualInputDialog only on the graph tab', () => {
  assert.equal(escapeTarget({ ...FACTS, tab: 'graph', hasAddVirtualInput: true }), 'addVirtualInput');
  assert.equal(escapeTarget({ ...FACTS, tab: 'settings', hasAddVirtualInput: true }), 'settings');
  assert.equal(escapeTarget({ ...FACTS, tab: 'stats', hasAddVirtualInput: true }), 'nothing');
  assert.equal(escapeTarget({ ...FACTS, tab: 'compare', hasAddVirtualInput: true }), 'nothing');
});

test('Escape discards nothing behind Stats or Compare', () => {
  assert.equal(escapeTarget({ ...FACTS, tab: 'stats' }), 'nothing');
  assert.equal(escapeTarget({ ...FACTS, tab: 'compare' }), 'nothing');
});
