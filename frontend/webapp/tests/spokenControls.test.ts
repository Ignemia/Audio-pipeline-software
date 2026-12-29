// With a screen reader every setting of the dialogs has a name, and every choice says whether it is chosen.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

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

const isLabelled = (name: string, tag: string): boolean => {
  const id = tag.match(/ id="([^"]+)"/)?.[1];
  return tag.includes('aria-label="') || Boolean(id && templates.find((panel) => panel.name === name)?.text.includes(`for="${id}"`));
};

test('every slider, list and typed value has a name', () => {
  // A tick box stands inside its label.
  const inputs = [...tagsOf('input').filter(({ tag }) => !tag.includes('type="checkbox"')), ...tagsOf('select')];
  assert.ok(inputs.length > 60);
  assert.deepEqual(inputs.filter(({ name, tag }) => !isLabelled(name, tag)), []);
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
