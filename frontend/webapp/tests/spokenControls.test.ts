// With a screen reader every setting of the dialogs has a name, and every choice says whether it is chosen.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import type { NodeId } from '../src/types/pipeline.ts';
import './appHarness.ts';
import { mountComponent, PageNode } from './mountComponent.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

Object.assign(PageNode.prototype, { getContext: () => null }); // nothing is drawn
Object.assign(window, { devicePixelRatio: 1, requestAnimationFrame: () => 1, cancelAnimationFrame: () => {} });
Object.assign(globalThis, { requestAnimationFrame: () => 1, cancelAnimationFrame: () => {} });
const PANELS: Record<NodeId, string> = {
  input: 'PanelInput', output: 'PanelOutput', anc_input: 'PanelAncInput', anc_filter: 'PanelAncFilter', aec: 'PanelAec', gate: 'PanelGate',
  speech_gate: 'PanelSpeechGate', denoise: 'PanelDenoise', hpf: 'PanelHpf', comp: 'PanelComp', eq: 'PanelEq', limiter: 'PanelLimiter',
};

const FOLDER = new URL('../src/components/panels/', import.meta.url);
const templates = readdirSync(FOLDER).filter((name) => name.endsWith('.vue')).map((name) => {
  const source = readFileSync(new URL(name, FOLDER), 'utf8');
  return { name, text: source.slice(source.indexOf('<template>')) };
});

/** The opening tags of one kind of element, with the panel they stand in. */
function tagsOf(element: string): { name: string; tag: string }[] {
  const pattern = new RegExp(`<${element}\\b(?:[^<>"]|"[^"]*")*>`, 'g');
  return templates.flatMap(({ name, text }) => [...text.matchAll(pattern)].map(([tag]) => ({ name, tag })));
}

/** Every node dialog, in Basic and in Advanced. */
async function openPanels(): Promise<PageNode[]> {
  const pages: PageNode[] = [];
  for (const [type, name] of Object.entries(PANELS)) {
    const { default: panel } = await import(`../src/components/panels/${name}.vue`);
    for (const adv of [false, true]) {
      pages.push(mountComponent(panel, { type, nodeState: createDefaultNodeStates()[type as NodeId], adv }).page);
    }
  }
  return pages;
}

test('every slider, list and typed value has a name, and a slider says its value in words', async () => {
  const pages = await openPanels();
  // A tick box stands inside its label.
  const inputs = pages.flatMap((page) => page.querySelectorAll('input, select')
    .filter((input) => input.attr('type') !== 'checkbox').map((input) => ({ page, input })));
  assert.ok(inputs.length > 70);
  const unnamed = inputs.filter(({ page, input }) => !input.attr('aria-label') && !page.findAll(`[for="${input.attr('id')}"]`).length);
  assert.deepEqual(unnamed.map(({ input }) => input.attrs), []);
  const silent = inputs.filter(({ input }) => input.matches('.ra-param-slider') && !input.attr('aria-valuetext'));
  assert.deepEqual(silent.map(({ input }) => input.attr('aria-label')), []);
});

test('every choice button reports whether it is chosen, and its group says of what', async () => {
  const groups = (await openPanels()).flatMap((page) => page.findAll('[role="group"]'));
  assert.ok(groups.length > 25);
  for (const group of groups) {
    const buttons = group.findAll('.ra-seg-opt-btn');
    assert.ok(group.attr('aria-label'), buttons.map((button) => button.textContent).join());
    assert.deepEqual(buttons.filter((button) => button.attr('aria-pressed') === null).map((button) => button.textContent), []);
    assert.ok(buttons.filter((button) => button.attr('aria-pressed') === 'true').length <= 1, group.attr('aria-label') ?? '');
  }
});

test('a press on a choice is taken and shown', async () => {
  const { default: ParamChoice } = await import('../src/components/panels/ParamChoice.vue');
  const chosen: unknown[] = [];
  const { page } = mountComponent(ParamChoice, {
    label: 'Mode', help: 'comp_detect_mode', value: false, onChange: (value: unknown) => chosen.push(value),
    options: [{ value: true, label: 'On' }, { value: false, label: 'Off' }],
  });
  const [on, off] = page.findAll('.ra-seg-opt-btn');
  assert.deepEqual([on.attr('aria-pressed'), off.attr('aria-pressed')], ['false', 'true']);
  on.fire('click');
  assert.deepEqual(chosen, [true]);
});

test('a lock button keeps its name', () => {
  const eq = templates.find(({ name }) => name === 'PanelEq.vue')?.text ?? '';
  assert.match(eq, />\s*Lock frequency\s*</);
  assert.match(eq, />\s*Lock gain\s*</);
  assert.doesNotMatch(eq, /Gain Free|Free Freq/);
});
