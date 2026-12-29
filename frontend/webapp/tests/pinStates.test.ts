// A pin stays centred on the card edge in every state: the dock style centres it with `translate`, and the
// states grow it with `scale`, never with a `transform` of their own.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { computePinDocks, pinTitle, wiredInputPins } from '../src/workstation/wireGeometry.ts';

const STYLES = new URL('../src/styles/', import.meta.url);

/** The declarations of every style rule whose selector names a pin element. */
function pinRules(): Array<{ selector: string; body: string }> {
  return readdirSync(STYLES)
    .filter((name) => name.endsWith('.styl'))
    .flatMap((name) => {
      const text = readFileSync(new URL(name, STYLES), 'utf8').replaceAll('\r\n', '\n').replace(/\/\*[\s\S]*?\*\//g, '');
      return [...text.matchAll(/^([^\s{}][^{}]*)\{([^{}]*)\}/gm)].map(([, selector, body]) => ({ selector: selector.trim(), body }));
    })
    .filter(({ selector }) => /\.ra-pin(?![\w])(?!-)|\.ra-pin-(in|out|dock|active|target)/.test(selector) && !selector.includes('::'));
}

test('the dock style centres a pin on each edge without transform', () => {
  const box = (left: number, top: number): DOMRect => ({ left, top, width: 240, height: 150 }) as DOMRect;
  const places = { input: box(0, 0), gate: box(600, 0), aec: box(0, 600), hpf: box(600, 600) };
  const wire = (fromNode: string, toNode: string) => ({ id: `${fromNode}-${toNode}`, fromNode, fromPin: 'pin-out', toNode, toPin: 'pin-in' });
  const pins = { input: ['pin-out'], gate: ['pin-in', 'pin-out'], aec: ['pin-in', 'pin-out'], hpf: ['pin-in'] };
  const edges = [wire('input', 'gate'), wire('gate', 'hpf'), wire('aec', 'input')];
  const docks = computePinDocks(pins as never, edges as never, (id) => places[id as keyof typeof places]);
  const all = Object.values(docks).flatMap((node) => Object.values(node ?? {}));
  assert.deepEqual([...new Set(all.map((dock) => dock.side))].sort(), ['bottom', 'left', 'right', 'top']);
  for (const { side, style } of all) {
    assert.equal(style.transform, undefined, side);
    const expected = { left: '-50% -50%', right: '50% -50%', top: '-50% -50%', bottom: '-50% 50%' }[side];
    assert.equal(style.translate, expected, side);
  }
});

test('no pin state moves the pin', () => {
  const rules = pinRules();
  assert.ok(rules.some(({ selector }) => selector.includes(':hover')));
  for (const { selector, body } of rules) assert.doesNotMatch(body, /^\s*(transform|translate)\s*:/m, selector);
});

test('nothing holds the shadow of a picked pin still, so that its pulse shows', () => {
  // The pulse animates `box-shadow`, and an `!important` declaration beats an animation.
  const pulsing = pinRules().filter(({ body }) => body.includes('pinPulse'));
  assert.ok(pulsing.length > 0);
  for (const { selector, body } of pulsing) assert.doesNotMatch(body, /box-shadow:[^;]*!important/, selector);
});

test('the pins say how to connect and disconnect', () => {
  const wired = wiredInputPins({ hpf: ['pin-in', 'pin-out'] }, [{ id: 'w', fromNode: 'gate', fromPin: 'pin-out', toNode: 'hpf', toPin: 'pin-in' }]);
  assert.deepEqual(wired, { hpf: ['pin-in'] });
  assert.equal(pinTitle('hpf', 'pin-in', true), 'Click to disconnect');
  assert.equal(pinTitle('hpf', 'pin-out', false), 'Drag or click to connect');
  assert.equal(pinTitle('anc_input', 'pin-out', false), 'Ambient Reference Audio Stream');
});

test('a wire names itself with a title element, which browsers show on SVG', () => {
  const canvas = readFileSync(new URL('../src/components/RaPipelineCanvas.vue', import.meta.url), 'utf8');
  assert.match(canvas, /<g v-for="w in wires"[^>]*>\s*<title>\{\{ WIRE_TITLE \}\}<\/title>/);
});
