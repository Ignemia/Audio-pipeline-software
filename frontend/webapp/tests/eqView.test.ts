// M14: popup state and plot rules (GUI_SPECIFICATION section 4, EQ-U2, U4; DSP_SPECIFICATION 8.1, R13).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bandFrequencies, bandLists, clampBandFrequency, spokenHz, typedBandCount, typedFrequency } from '../src/workstation/eqMath.ts';
import { dbToY, gainLabelY, handleEnd, hzToRatio, nearestItem, parseResponse, plotCursor, ratioToHz, slopeAt, slopeFromPointer, withSlope, yToDb } from '../src/workstation/eqView.ts';

test('a new band count gives lists of one length on the spec frequencies', () => {
  const lists = bandLists(bandFrequencies(10), [6, 6, 6, 6, 6, 6, 6, 6, 6, 6], 15);
  assert.equal(lists.bandCount, 15);
  assert.deepEqual(lists.frequencies, bandFrequencies(15));
  assert.deepEqual(lists.gains, new Array(15).fill(6));
  assert.deepEqual(lists.slopes, new Array(15).fill(0));
  assert.deepEqual(lists.slopeManual, new Array(15).fill(0));
});

test('an empty, unreadable or zero band count asks for no change', () => {
  for (const slip of ['', 'ten', '0']) assert.equal(typedBandCount(slip), null, slip);
  assert.equal(typedBandCount('15'), 15);
  assert.equal(typedBandCount(7), 7);
});

test('a band count outside 3 to 32 is clamped', () => {
  assert.equal(bandLists(bandFrequencies(10), new Array(10).fill(0), 99).bandCount, 32);
  assert.equal(bandLists(bandFrequencies(10), new Array(10).fill(0), 1).bandCount, 3);
});

test('a typed or dragged frequency stays at least 4.9 Hz from its neighbours', () => {
  const freqs = [100, 200, 300];
  assert.ok(clampBandFrequency(freqs, 1, 0) - 100 >= 4.9);
  assert.ok(300 - clampBandFrequency(freqs, 1, 9999) >= 4.9);
  assert.equal(clampBandFrequency(freqs, 1, 250), 250);
  assert.equal(clampBandFrequency(freqs, 0, 1), 20);
  assert.equal(clampBandFrequency(freqs, 2, 90000), 20000);
});

test('the plot maps 20 Hz to 20 kHz on a log axis and plus or minus 18 dB inside the canvas', () => {
  assert.equal(hzToRatio(20), 0);
  assert.ok(Math.abs(hzToRatio(20000) - 1) < 1e-9);
  assert.ok(Math.abs(ratioToHz(hzToRatio(1000)) - 1000) < 1e-6);
  assert.equal(dbToY(0, 200), 100);
  assert.ok(dbToY(18, 200) > 0 && dbToY(-18, 200) < 200);
  assert.ok(Math.abs(yToDb(dbToY(-7.5, 200), 200) + 7.5) < 1e-9);
});

test('the top gain label stays inside a low plot', () => {
  assert.equal(gainLabelY(18, 60, 10), 10);
  assert.equal(gainLabelY(0, 200, 10), 98);
});

test('a response is accepted only when its lists match', () => {
  const data = { freqs_hz: [20, 200], target_db: [0, 1], response_db: [0, 0.9], removed: [{ low_hz: 20, high_hz: 40 }] };
  assert.deepEqual(parseResponse(data), {
    freqs: [20, 200], target: [0, 1], actual: [0, 0.9], removed: [{ lowHz: 20, highHz: 40 }],
  });
  assert.equal(parseResponse({ ...data, target_db: [0] }), null);
  assert.equal(parseResponse({ ...data, freqs_hz: [0, 200] }), null);
  assert.equal(parseResponse({ ...data, target_db: [NaN, 1] }), null);
  assert.equal(parseResponse({ ...data, removed: [null] }), null);
  assert.equal(parseResponse(undefined), null);
});

test('the handle slope comes from the backend line and from the dragged handle', () => {
  const response = { freqs: [500, 1000, 2000], target: [-3, 0, 3], actual: [], removed: [] };
  assert.ok(Math.abs(slopeAt(response, 1000) - 3) < 1e-9);
  assert.equal(slopeAt(null, 1000), 0);
  assert.ok(Math.abs(slopeFromPointer(1000, 0, 2000, 6) - 6) < 1e-9);
  assert.ok(Math.abs(slopeFromPointer(1000, 0, 500, -6) - 6) < 1e-9);
  assert.equal(Math.abs(slopeFromPointer(1000, 0, 1000.001, 18)), 96);
});

test('setting one slope marks only that point as manual', () => {
  const next = withSlope(3, [], [], 1, 5);
  assert.deepEqual(next.slopes, [0, 5, 0]);
  assert.deepEqual(next.slopeManual, [0, 1, 0]);
});

test('an untouched frequency box keeps the exact frequency', () => {
  assert.equal(typedFrequency(1250, '1.3k'), 1250);
  assert.equal(typedFrequency(31.25, '31'), 31.25);
  assert.equal(typedFrequency(1250, '1.4k'), 1400);
});

test('a comma in a frequency box is a decimal point, or groups the thousands', () => {
  assert.equal(typedFrequency(80, '1,5k'), 1500);
  assert.equal(typedFrequency(80, '1,5 kHz'), 1500);
  assert.equal(typedFrequency(1000, '62,5'), 63);
  assert.equal(typedFrequency(80, '12,500 Hz'), 12500);
});

test('a frequency box without a readable number keeps what the band has', () => {
  for (const text of ['', 'abc', 'k', '0', ',']) assert.equal(typedFrequency(62.5, text), 62.5, text);
});

test('at 32 bands every point and every handle can be grabbed', () => {
  const freqs = bandFrequencies(32);
  const width = 776;
  /** Position on the plot. */
  const place = (hz: number, db: number) => ({ x: hzToRatio(hz) * width, y: dbToY(db, 155) });
  const points = freqs.map((hz, index) => ({ ...place(hz, 0), index, side: 0 }));
  const handles = freqs.flatMap((_, index) => [-1, 1].map((side) => {
    const end = handleEnd(freqs, index, 0, 0, side, 155);
    return { ...place(end.hz, end.db), index, side };
  }));
  for (const item of [...points, ...handles]) {
    assert.equal(nearestItem([...points, ...handles], item.x, item.y), item);
    const others = [...points, ...handles].filter((other) => other !== item);
    assert.ok(others.every((other) => Math.hypot(other.x - item.x, other.y - item.y) > 4));
  }
});

test('nothing out of reach is grabbed', () => {
  assert.equal(nearestItem([{ x: 0, y: 0 }], 20, 0), null);
});

test('a steep handle stays inside the plot and keeps its slope', () => {
  const freqs = bandFrequencies(10);
  for (const db of [-18, -9, 0, 9, 18]) {
    for (const slope of [-96, -71, 71, 96]) {
      for (const side of [-1, 1]) {
        const end = handleEnd(freqs, 5, db, slope, side, 155);
        const y = dbToY(end.db, 155);
        assert.ok(y >= 5 - 1e-6 && y <= 150 + 1e-6);
        assert.ok(Math.abs((end.db - db) / Math.log2(end.hz / freqs[5]) - slope) < 1e-6);
      }
    }
  }
});

test('a gentle handle keeps its usual length', () => {
  const end = handleEnd(bandFrequencies(10), 5, 0, 6, 1, 155);
  assert.ok(Math.abs(Math.log2(end.hz / 1000) - 0.3) < 1e-9);
  assert.deepEqual(handleEnd(bandFrequencies(10), 5, 0, 6, 1, 0), { hz: 1000, db: 0 });
});

test('the mouse pointer shows what a drag can move', () => {
  assert.equal(plotCursor({ gain: true, frequency: true }, false), 'grab');
  assert.equal(plotCursor({ gain: true, frequency: true }, true), 'grabbing');
  assert.equal(plotCursor({ gain: true, frequency: false }, false), 'ns-resize');
  assert.equal(plotCursor({ gain: false, frequency: true }, true), 'ew-resize');
  assert.equal(plotCursor({ gain: false, frequency: false }, false), 'not-allowed');
});

test('a frequency is spoken with its unit', () => {
  assert.deepEqual([31.25, 400, 1000, 1600].map(spokenHz), ['31 Hz', '400 Hz', '1 kHz', '1.6 kHz']);
});
