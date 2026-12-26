// The plot's colours that repeat CSS tokens must stay equal to them.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { EQ_THEME } from '../src/workstation/eqTheme.ts';

const styles = readFileSync(new URL('../src/styles/ws-1-shell-canvas-nodes.styl', import.meta.url), 'utf8');
/** The value of one CSS colour token. */
const token = (name: string): string | undefined => styles.match(new RegExp(`--${name}: (#[0-9a-f]+);`))?.[1];

test('the plot uses the colours of the page', () => {
  assert.equal(EQ_THEME.textMuted, token('text-muted'));
  assert.equal(EQ_THEME.accent, token('accent'));
  assert.equal(EQ_THEME.accentLight, token('accent-light'));
  assert.equal(EQ_THEME.danger, token('danger'));
});
