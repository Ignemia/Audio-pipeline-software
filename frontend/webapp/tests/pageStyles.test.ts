// What the compiled styles of the page do to a text or a control.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const stylus = createRequire(import.meta.url)('stylus');
const file = new URL('../src/styles/workstation.styl', import.meta.url);
const css: string = stylus(readFileSync(file, 'utf8')).set('filename', fileURLToPath(file)).render();
const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selectors, body]) => ({
  selectors: selectors.replace(/\/\*[\s\S]*?\*\//g, '').split(',').map((selector) => selector.trim()),
  body,
}));

/** The last value one selector gets for a property. */
function valueOf(selector: string, property: string): string | undefined {
  const values = rules
    .filter((rule) => rule.selectors.includes(selector))
    .flatMap((rule) => [...rule.body.matchAll(new RegExp(`(?:^|[;\\s])${property}:\\s*([^;]+);`, 'g'))])
    .map(([, value]) => value.trim());
  return values.at(-1);
}

test('the install commands and the path of the settings can be selected', () => {
  assert.equal(valueOf('*', 'user-select'), 'none');
  for (const selector of ['.ra-command', '.ra-storage-card__path']) {
    assert.equal(valueOf(selector, 'user-select'), 'text', selector);
  }
});

test('the focus ring of the waveform lies inside the box that would cut it off', () => {
  assert.equal(valueOf('.ra-track__wave canvas:focus-visible', 'outline-offset'), '-2px');
});

test('the focus ring of a row in a scrolling list lies inside the row', () => {
  for (const selector of ['.ra-take__select:focus-visible', '.ra-vout__item:focus-visible']) {
    assert.equal(valueOf(selector, 'outline-offset'), '-3px', selector);
  }
});

test('a button that cannot be used fades and does not answer the pointer', () => {
  // The exception weighs nothing, so that the calibration button keeps its waiting cursor.
  assert.equal(valueOf('button:disabled:where(:not(.ra-add-node__action))', 'cursor'), 'default');
  assert.equal(valueOf('.ra-gate-meter__calibrate:disabled', 'cursor'), 'wait');
  assert.equal(valueOf('.ra-vout__item.is-recording:not(:disabled)', 'opacity'), '0.7');
  // The buttons that the page switches off while they stay visible.
  for (const name of ['ra-btn--primary', 'ra-btn--secondary', 'ra-eq__chip', 'ra-mode-switch__btn']) {
    const hovers = rules.flatMap((rule) => rule.selectors).filter((selector) => selector.startsWith(`.${name}:hover`));
    assert.deepEqual(hovers, [`.${name}:hover:where(:not(:disabled))`]);
  }
});

test('between the cards the mouse reaches the wires below them', () => {
  assert.equal(valueOf('.ra-graph__nodes', 'pointer-events'), 'none');
  assert.equal(valueOf('.ra-node', 'pointer-events'), 'auto');
  assert.equal(valueOf('.ra-wires__hitbox', 'pointer-events'), 'stroke');
});

test('a message lies over the title bar, where nothing is operated', () => {
  assert.equal(valueOf('.ra-toast', 'top'), '2px');
  assert.equal(valueOf('.ra-toast', 'bottom'), undefined);
  // The frame below the title bar cuts off what leaves it, so the message stands before it.
  const app = readFileSync(new URL('../src/RaAppWorkstation.vue', import.meta.url), 'utf8');
  const toastAt = app.indexOf('<RaAppToast');
  const frameAt = app.indexOf('id="ra-app-inner-frame"');
  assert.ok(toastAt >= 0, 'the page shows no message');
  assert.ok(toastAt < frameAt, 'the message stands inside or after the frame');
});

test('the link of a message that is gone cannot be reached', () => {
  assert.equal(valueOf('.ra-toast', 'visibility'), 'hidden');
  assert.equal(valueOf('.ra-toast.is-visible', 'visibility'), 'visible');
});
