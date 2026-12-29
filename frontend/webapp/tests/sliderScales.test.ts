// The words under a slider stand where their value is, and fit beside each other.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { whisperWord, yellWord } from '../src/workstation/compressorWords.ts';
import * as scales from '../src/workstation/sliderScales.ts';
import { LOG_SLIDER_STEPS, placeToLookahead, placeToOnset } from '../src/workstation/speechGateParams.ts';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';
import { openPanels, panelPart } from './nodePanels.ts';

const style = (name: string): string => readFileSync(new URL(`../src/styles/${name}.styl`, import.meta.url), 'utf8');

/** A character of the mono font is this part of its size wide. */
const ADVANCE = 0.6001;
const scaleRule = style('param-card').match(/^\.ra-param-scale \{([^}]*)\}/m)?.[1] ?? '';
const markSize = scaleRule.match(/font-size: var\((--[\w-]+)\)/)?.[1];
const MARK_SPACING_PX = Number(scaleRule.match(/letter-spacing: (-?[\d.]+)px/)?.[1] ?? 0);
const CHARACTER_PX = ADVANCE * Number(style('tokens').match(new RegExp(`^ +${markSize}: ([\\d.]+)px`, 'm'))?.[1]) + MARK_SPACING_PX;
// The narrowest scales are in the large window: there the cards have more padding than in a small one.
const HALF_CARD_PX = 268;
const COMP_CARD_PX = 282;
const WIDE_CARD_PX = 580;
const COMP = new Set<readonly scales.SliderMark[]>([scales.WHISPER_MARKS, scales.YELL_MARKS]);
const WIDE = new Set<readonly scales.SliderMark[]>([scales.LOOKAHEAD_MARKS, scales.GATE_THRESH_MARKS, scales.ANC_DEPTH_MARKS]);
const ALL = Object.entries(scales) as [string, readonly scales.SliderMark[]][];

/** The width of the scale that shows these marks. */
function roomOf(marks: readonly scales.SliderMark[]): number {
  if (WIDE.has(marks)) return WIDE_CARD_PX;
  return COMP.has(marks) ? COMP_CARD_PX : HALF_CARD_PX;
}

const placeOf = (marks: readonly scales.SliderMark[], text: string): number | undefined => marks.find((mark) => mark.text === text)?.place;

test('a mark stands at the place of its value', () => {
  assert.equal(placeToOnset((placeOf(scales.MIN_SPEECH_MARKS, 'Ignore Clicks (80 ms)') ?? 1) * LOG_SLIDER_STEPS), 80);
  for (const marks of [scales.LOOKAHEAD_MARKS, scales.LOOKAHEAD_SHORT_MARKS]) {
    assert.equal(placeToLookahead((placeOf(marks, 'Safe Onsets (120 ms)') ?? 1) * LOG_SLIDER_STEPS), 120);
  }
  assert.equal(placeOf(scales.GATE_THRESH_MARKS, 'Normal (-48 dB)'), 6 / 24);
  assert.equal(placeOf(scales.MIN_LEVEL_MARKS, 'Far Voices (-50)'), 30 / 70);
  assert.equal(placeOf(scales.ANC_DEPTH_MARKS, 'Balanced (-18 dB)'), 52 / 80);
  assert.deepEqual(scales.WHISPER_MARKS, [
    { place: 0, text: 'Off (0)' }, { place: 4 / 12, text: 'Moderate (+4)' }, { place: 1, text: 'Heavy (+12)' },
  ]);
  assert.deepEqual(scales.YELL_MARKS, [
    { place: 0, text: 'Balanced (2:1)' }, { place: 0.5, text: 'Heavy (4:1)' }, { place: 1, text: 'Iron Clamp (8:1)' },
  ]);
});

test('the words of the compressor change at their limits', () => {
  assert.deepEqual([0, 0.5, 3.5, 4, 7.5, 8, 12].map(whisperWord), ['Off', 'Gentle', 'Gentle', 'Moderate', 'Moderate', 'Heavy', 'Heavy']);
  assert.deepEqual([0, 40, 45, 70, 75, 100].map(yellWord), ['Balanced', 'Balanced', 'Heavy', 'Heavy', 'Iron Clamp', 'Iron Clamp']);
});

test('no mark runs into the next one', () => {
  assert.equal(ALL.length, 10);
  for (const [name, marks] of ALL) {
    const room = roomOf(marks);
    let end = -CHARACTER_PX;
    for (const { place, text } of marks) {
      const width = text.length * CHARACTER_PX;
      const start = place * (room - width);
      assert.ok(start >= end + CHARACTER_PX, `${name}: ${text}`);
      end = start + width;
    }
  }
});

test('each mark is moved to its share of the slider and back by the same share of itself', async () => {
  const marks = [{ place: 0, text: 'Left' }, { place: 0.25, text: 'Quarter' }, { place: 1, text: 'Right' }];
  const { page } = mountComponent(await panelPart('RaSliderScale'), { marks });
  assert.deepEqual(page.findAll('span').map((mark) => [mark.textContent, mark.attrs.style]), [
    ['Left', { left: '0.0%', transform: 'translateX(-0.0%)' }],
    ['Quarter', { left: '25.0%', transform: 'translateX(-25.0%)' }],
    ['Right', { left: '100.0%', transform: 'translateX(-100.0%)' }],
  ]);
});

test('no dialog has words under a slider that are not placed', async () => {
  const drawn = (await openPanels()).flatMap(({ type, page }) => page.findAll('.ra-param-scale').map((scale) => ({ type, scale })));
  assert.deepEqual([...new Set(drawn.map(({ type }) => type))].sort(), ['anc_filter', 'comp', 'gate', 'speech_gate']);
  assert.deepEqual(drawn.filter(({ scale }) => !scale.matches('.ra-param-scale--placed')).map(({ type }) => type), []);
});

test('the cell of the marks is as wide as the slider, so their shares count from there', () => {
  assert.match(style('param-card'), /\.ra-param-scale--placed \{\s+display: grid;\s+grid-template-columns: minmax\(0, 1fr\);/);
});
