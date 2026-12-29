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

test('every choice button reports whether it is chosen, and its group says of what', () => {
  const choices = tagsOf('button').filter(({ tag }) => /'is-(active|locked)'/.test(tag));
  assert.ok(choices.length > 40);
  assert.deepEqual(choices.filter(({ tag }) => !tag.includes(':aria-pressed="')), []);
  const groups = tagsOf('div').filter(({ tag }) => /class="ra-(seg-options|target-vol-pills|lim-reaction-group|eq-quick-chips)/.test(tag));
  // The one button of the model card is no choice.
  assert.deepEqual(groups.filter(({ name, tag }) => name !== 'SpeechGateModelCard.vue' && !/role="group" aria-label="[^"]+"/.test(tag)), []);
});

test('a lock button keeps its name', () => {
  const eq = templates.find(({ name }) => name === 'PanelEq.vue')?.text ?? '';
  assert.match(eq, />\s*Lock frequency\s*</);
  assert.match(eq, />\s*Lock gain\s*</);
  assert.doesNotMatch(eq, /Gain Free|Free Freq/);
});
