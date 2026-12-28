// The plots' colours that repeat CSS tokens must stay equal to them.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { EQ_THEME, HPF_THEME, WAVE_THEME } from '../src/workstation/eqTheme.ts';

const styles = readFileSync(new URL('../src/styles/sv-0-tokens.styl', import.meta.url), 'utf8');
/** The value of one CSS colour token. */
const token = (name: string): string | undefined => styles.match(new RegExp(`--${name}: (#[0-9a-f]+);`))?.[1];
/** A hex colour, or the colour of an rgba() without its opacity, written as hex. */
const hexOf = (colour: string): string => {
  const parts = colour.match(/^rgba\((\d+), (\d+), (\d+),/);
  return parts ? `#${parts.slice(1).map((part) => Number(part).toString(16).padStart(2, '0')).join('')}` : colour;
};

/** Which token each canvas colour copies. */
const COPIES = [
  [EQ_THEME, {
    textMuted: 'text-secondary', accent: 'accent', accentLight: 'accent-light', danger: 'status-danger', pointLabel: 'text-primary',
    gridZero: 'border-strong', gridDb: 'bg-surface', gridHz: 'bg-bar', removedFill: 'status-danger', actualLine: 'status-success',
    handleLine: 'text-secondary', afterFill: 'accent-sky', afterLine: 'accent-sky', afterLabel: 'accent-sky', beforeLine: 'text-muted-soft',
  }],
  [HPF_THEME, { background: 'bg-inset', curve: 'status-success', cutoffLine: 'status-success' }],
  [WAVE_THEME, { trackA: 'accent-sky', trackB: 'status-success', grid: 'border-default', playhead: 'accent' }],
] as const;

test('the plots use the colours of the page', () => {
  for (const [theme, names] of COPIES) {
    assert.deepEqual(Object.keys(names).sort(), Object.keys(theme).sort());
    for (const [key, colour] of Object.entries(theme)) assert.equal(hexOf(colour), token((names as Record<string, string>)[key]), key);
  }
});
