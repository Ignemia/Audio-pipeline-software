// In a small or low window the name and the value of a setting share one line (finding UI-06): they must not touch.
// The pixel widths were measured in the running dialog, which has the same width in every compact window.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { PARAM_CLARIFICATIONS } from '../src/constants/clarifications.ts';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');

const ROW_PX = 626; // the three sidechain cards together, without the gaps between them
const CARD_PADDING_PX = 24;
const LEAST_SPACE_PX = 4;
// [setting, width of its name, width of its longest value]
const SIDECHAIN_CARDS: [string, number, number][] = [
  ['RMS Integration Window, 50.0 ms', 150.7, 41.7],
  ['Sidechain High-Pass, 500 Hz', 130.2, 35.7],
  ['Sidechain Low-Pass, 20000 Hz', 123.3, 47.7],
];

test('small window: every sidechain card has room for its name beside its longest value', () => {
  const rule = /^\.is-compact \.ra-gate-sidechain-row \{[^}]*grid-template-columns: ([^\n]+)/m.exec(read('../src/styles/sv-9-node-dialogs-compact.styl'));
  assert.ok(rule, 'the small window gives the three cards their own widths');
  const shares = rule[1].trim().split(/\s+/).map((part) => Number.parseFloat(part));
  const total = shares.reduce((sum, share) => sum + share, 0);
  SIDECHAIN_CARDS.forEach(([setting, name, value], at) => {
    const space = (ROW_PX * shares[at]) / total - CARD_PADDING_PX - name - value;
    assert.ok(space >= LEAST_SPACE_PX, `${setting}: ${space.toFixed(1)} px between name and value`);
  });
});

test('Auto Floor Guard: the value is one short word, its margins are in the help', () => {
  const panel = read('../src/components/panels/PanelGate.vue');
  assert.match(panel, /s\.autoFloorMargin !== false \? 'On' : 'Off' \}\}/);
  assert.match(panel, /<HelpBtn k="gate_auto_floor" \/>/);
  const constants = read('../../../src/dsp_nodes/gate/gate_constants/gate_constants.py');
  for (const key of ['FLOOR_OPEN_MARGIN_DB', 'FLOOR_CLOSE_MARGIN_DB']) {
    const margin = new RegExp(`${key}: float = ([\\d.]+)`).exec(constants)?.[1];
    assert.ok(margin && PARAM_CLARIFICATIONS.gate_auto_floor.desc.includes(`${margin} dB`), key);
  }
});
