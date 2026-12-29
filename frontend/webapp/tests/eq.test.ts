// M14 T10: popup rules (GUI_SPECIFICATION section 4, EQ-U1, U2, U3).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { gainTag, gainTagTitle, snapGain } from '../src/workstation/eqGeometry.ts';
import { bandFrequencies } from '../src/workstation/eqMath.ts';
import { createThrottle, type ThrottleClock } from '../src/workstation/eqThrottle.ts';

/** Manual clock: timers run when time is advanced past them. */
function fakeClock(): ThrottleClock & { advance(ms: number): void } {
  let time = 1000;
  let timers: { at: number; run: () => void }[] = [];
  return {
    now: (): number => time,
    schedule: (run: () => void, delayMs: number): void => {
      timers.push({ at: time + delayMs, run });
    },
    advance: (ms: number): void => {
      const end = time + ms;
      for (;;) {
        const next = timers.filter((timer) => timer.at <= end).sort((first, second) => first.at - second.at)[0];
        if (!next) break;
        timers = timers.filter((timer) => timer !== next);
        time = next.at;
        next.run();
      }
      time = end;
    },
  };
}

test('EQ-U1: gain is limited to 18 dB in 0.1 dB steps', () => {
  assert.equal(snapGain(25), 18);
  assert.equal(snapGain(-25), -18);
  assert.equal(snapGain(3.14159), 3.1);
});

test('EQ-U1: a point at -18 is tagged HP, LP or CUT', () => {
  const gains = [-18, 0, -18, 0, -18];
  assert.deepEqual(gains.map((_, i) => gainTag(gains, i)), ['HP', null, 'CUT', null, 'LP']);
});

test('EQ-U1: a tag explains itself', () => {
  const gains = [-18, 0, -18, 0, -18];
  const titles = gains.map((_, i) => gainTagTitle(gains, i));
  assert.deepEqual(titles.map(Boolean), [true, false, true, false, true]);
  assert.equal(new Set(titles).size, 4);
});

test('EQ-U1: no tag at the top or just above the bottom', () => {
  const gains = [18, -17.9, 18];
  assert.deepEqual(gains.map((_, i) => gainTag(gains, i)), [null, null, null]);
  assert.equal(gainTag([], 0), null);
  assert.equal(gainTag([NaN], 0), null);
});

test('EQ-U2: named band lists', () => {
  assert.deepEqual(bandFrequencies(7), [60, 150, 400, 1000, 2400, 6000, 15000]);
  assert.deepEqual(bandFrequencies(10), [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]);
  assert.deepEqual(
    bandFrequencies(15),
    [25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000],
  );
});

test('EQ-U2: other counts are log-spaced from 20 Hz to 20 kHz', () => {
  for (const count of [3, 12, 32]) {
    const bands = bandFrequencies(count);
    assert.equal(bands.length, count);
    bands.forEach((frequency, i) => assert.ok(Math.abs(frequency / (20 * 1000 ** (i / (count - 1))) - 1) < 0.001));
  }
});

test('EQ-U3: at most one update per 40 ms and the final position is sent', () => {
  const clock = fakeClock();
  const sent: { at: number; value: number }[] = [];
  const throttle = createThrottle<number>((value) => sent.push({ at: clock.now(), value }), 40, clock);
  for (let step = 0; step < 50; step++) {
    throttle.push(step);
    clock.advance(5);
  }
  clock.advance(200);
  assert.ok(sent.length >= 2);
  sent.slice(1).forEach((sending, i) => assert.ok(sending.at - sent[i].at >= 40));
  assert.equal(sent[sent.length - 1].value, 49);
});

test('EQ-U3: release sends the last position at once', () => {
  const clock = fakeClock();
  const sent: number[] = [];
  const throttle = createThrottle<number>((value) => sent.push(value), 40, clock);
  throttle.push(1);
  clock.advance(5);
  throttle.push(2);
  throttle.flush();
  assert.equal(sent[sent.length - 1], 2);
  clock.advance(200);
  assert.equal(sent.filter((value) => value === 2).length, 1);
});

test('a cancelled update is not sent, and the next one is', () => {
  const clock = fakeClock();
  const sent: number[] = [];
  const throttle = createThrottle<number>((value) => sent.push(value), 40, clock);
  throttle.push(1);
  throttle.push(2);
  throttle.cancel();
  clock.advance(200);
  throttle.flush();
  assert.deepEqual(sent, [1]);
  throttle.push(3);
  assert.deepEqual(sent, [1, 3]);
});
