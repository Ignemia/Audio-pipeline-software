// A tab without a slot would be empty, and cards in a slot without a tab would never be shown.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { SPLIT_TABS, LIVE_TAB, MAIN_TAB, NODE_SUB_TABS } from '../src/constants/nodeSubTabs.ts';
import type { ConfigMode, NodeId } from '../src/types/pipeline.ts';

const PANELS: Partial<Record<NodeId, string>> = {
  input: 'RaPanelInput', output: 'RaPanelOutput', gate: 'RaPanelGate', aec: 'RaPanelAec', speech_gate: 'RaPanelSpeechGate', denoise: 'RaPanelDenoise',
  comp: 'RaPanelComp', limiter: 'RaPanelLimiter', anc_input: 'RaPanelAncInput', anc_filter: 'RaPanelAncFilter',
};

/** The slots of every RaSubTabs in a panel, one list each; deeper ones belong to a card. */
function slotsOf(panel: string): string[][] {
  const text = readFileSync(new URL(`../src/components/panels/${panel}.vue`, import.meta.url), 'utf8');
  return [...text.matchAll(/<RaSubTabs[\s\S]*?<\/RaSubTabs>/g)].map(([part]) => [...part.matchAll(/^ {6}<template #(\w+)>/gm)].map((m) => m[1]));
}

for (const [node, modes] of Object.entries(NODE_SUB_TABS) as [NodeId, Partial<Record<ConfigMode, readonly { id: string }[]>>][]) {
  test(`${node}: every tab has its cards`, () => {
    const slots = slotsOf(PANELS[node] ?? '');
    for (const tabs of Object.values(modes)) {
      const ids = tabs.map((tab) => tab.id);
      assert.ok(slots.some((list) => ids.every((id) => list.includes(id))), `${node}: ${ids.join(', ')}`);
      assert.equal(new Set(ids).size, ids.length);
    }
  });

  test(`${node}: no card is in a tab that is never shown`, () => {
    const known = Object.values(modes)
      .flatMap((tabs) => (tabs ?? []).map((tab) => tab.id)).concat(LIVE_TAB.id, MAIN_TAB.id, SPLIT_TABS[node]?.tab.id ?? []);
    for (const id of slotsOf(PANELS[node] ?? '').flat()) assert.ok(known.includes(id), `${node}: ${id}`);
  });
}
