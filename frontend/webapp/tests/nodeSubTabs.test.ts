// A tab without a slot would be empty, and cards in a slot without a tab would never be shown.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { nextTick } from 'vue';
import { SPLIT_TABS, LIVE_TAB, MAIN_TAB, NODE_SUB_TABS } from '../src/constants/nodeSubTabs.ts';
import type { ConfigMode, NodeId } from '../src/types/pipeline.ts';
import { answers, samples } from './appHarness.ts';
import { openPanel, PANELS } from './nodePanels.ts';

// With its model on the disk the speech gate asks for no download, which would be a tab of its own.
answers['GET /api/models/silero'] = { data: { ...samples['GET /api/models/{silero}'].data, present: true, sha256_ok: true } };

/** The slots a panel fills. They are read from its source, because one without a tab is nowhere on the page. */
function slotsOf(panel: string): string[] {
  const text = readFileSync(new URL(`../src/components/panels/${panel}.vue`, import.meta.url), 'utf8');
  const parts = [...text.matchAll(/<RaSubTabs[\s\S]*?<\/RaSubTabs>/g)];
  return parts.flatMap(([part]) => [...part.matchAll(/^ {6}<template #(\w+)>/gm)].map((match) => match[1])); // deeper ones belong to a card
}

for (const [node, modes] of Object.entries(NODE_SUB_TABS) as [NodeId, Partial<Record<ConfigMode, readonly { id: string; label: string }[]>>][]) {
  test(`${node}: every tab has its cards, and a click shows them alone`, async () => {
    for (const [mode, tabs] of Object.entries(modes)) {
      const { page, unmount } = await openPanel(node, mode === 'adv');
      const row = page.find('[role="tablist"]').findAll('[role="tab"]');
      assert.deepEqual(row.map((tab) => tab.textContent), tabs.map((tab) => tab.label), mode);
      for (const tab of row) {
        tab.fire('click');
        await nextTick();
        const open = page.findAll('[role="tabpanel"]').filter((panel) => panel.isShown);
        assert.deepEqual(open.map((panel) => panel.attr('id')), [tab.attr('aria-controls')]);
        assert.ok(open[0].textContent.length > 0, `${node} ${mode}: ${tab.textContent} is empty`);
      }
      unmount();
    }
  });

  test(`${node}: no card is in a tab that is never shown`, () => {
    const known = Object.values(modes)
      .flatMap((tabs) => (tabs ?? []).map((tab) => tab.id)).concat(LIVE_TAB.id, MAIN_TAB.id, SPLIT_TABS[node]?.tab.id ?? []);
    for (const id of slotsOf(PANELS[node])) assert.ok(known.includes(id), `${node}: ${id}`);
  });
}
