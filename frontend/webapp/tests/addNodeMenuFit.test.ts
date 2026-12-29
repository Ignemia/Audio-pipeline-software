// The add node menu stays inside its page: its height is limited by the room above its button.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';

const stylus = createRequire(import.meta.url)('stylus') as { render: (source: string) => string };
const css = stylus.render(readFileSync(new URL('../src/styles/add-node.styl', import.meta.url), 'utf8'));

/** The declarations of the rule with exactly this selector. */
function rule(selector: string): string {
  const escaped = selector.replace(/[.*>]/g, '\\$&');
  return css.match(new RegExp(`^${escaped} \\{([^}]*)\\}`, 'm'))?.[1] ?? '';
}

test('the menu is no taller than the room above its button, in both window sizes', () => {
  for (const selector of ['.ra-add-node__menu', '.is-compact .ra-add-node__menu']) {
    const body = rule(selector);
    const lift = body.match(/\bbottom: (\d+px);/)?.[1];
    assert.ok(lift, selector);
    assert.match(body, new RegExp(`max-height: min\\(\\d+px, calc\\(100% - ${lift}\\)\\);`), selector);
  }
});

test('the button of a node on the canvas turns red under the pointer and has no edge', () => {
  assert.match(rule('.ra-add-node__item.is-in-canvas .ra-add-node__action:hover'), /status-danger/);
  // An edge of its own would make this button larger than "Add".
  assert.doesNotMatch(css, /ra-add-node__action--remove/);
});
