// M15: the live spectrum behind the equalizer curve (plan RTA-R10, U1 to U3).
import assert from 'node:assert/strict';
import { API_PATHS } from '../src/constants/apiPaths.ts';
import { test } from 'node:test';
import { EQ_MAX_DB } from '../src/constants/eqLimits.ts';
import { dbToY, PLOT_MARGIN, xOfHz } from '../src/workstation/eqView.ts';
import {
  outputGainInSpectrum, paintSpectrumLayer, seriesToDraw, spectrumPoints, spectrumY, SPECTRUM_BOTTOM_DB,
  SPECTRUM_SILENCE_DB, SPECTRUM_TOP_DB,
} from '../src/workstation/spectrumLayer.ts';
import { readChoice, SHOW_KEY, spectrumPrefs, toggleViewAb, VIEW_AB_KEY, writeChoice } from '../src/workstation/spectrumPrefs.ts';
import {
  fallFrame, isWithoutAudio, parseSpectrumMessage, SpectrumStream, wantsSpectrumStream,
} from '../src/workstation/spectrumStream.ts';
import {
  SPECTRUM_FALL_DB_PER_S, SPECTRUM_FALL_STEP_DB, SPECTRUM_FALL_STEP_MS, SPECTRUM_RETRY_MS, SPECTRUM_STALE_MS,
} from '../src/constants/pollingConstants.ts';
import type { EventStreamSource } from '../src/workstation/reconnectingEventSource.ts';
import type { SpectrumFrame } from '../src/workstation/spectrumStream.ts';

const frame: SpectrumFrame = { seq: 1, active: true, freqs: [100, 1000], before: [-40, -50], after: [-30, -60] };
/** One valid message of the stream, with some fields replaced. */
const message = (over: Record<string, unknown> = {}): string =>
  JSON.stringify({ v: 1, seq: 1, active: true, freqs_hz: [100, 1000], before_db: [-40, -50], after_db: [-30, -60], ...over });

test('the top edge is -8 dBFS and levels outside the plot are cut only when drawn', () => {
  assert.equal(SPECTRUM_TOP_DB, -8);
  assert.equal(spectrumY(SPECTRUM_TOP_DB, 180), 0);
  assert.equal(spectrumY(6, 180), 0);
  assert.ok(Math.abs(spectrumY(SPECTRUM_BOTTOM_DB, 180) - 180) < 1e-9);
  assert.ok(Math.abs(spectrumY(-120, 180) - 180) < 1e-9);
});

test('one dB is as many pixels on the spectrum as on the curve', () => {
  for (const height of [90, 155, 300]) {
    for (const [high, low] of [[-10, -16], [-20, -38], [-30, -31]]) {
      const spectrum = spectrumY(low, height) - spectrumY(high, height);
      const curve = dbToY(low - high, height) - dbToY(0, height);
      assert.ok(Math.abs(spectrum - curve) < 1e-9, `${high} to ${low} at ${height} px`);
    }
  }
});

test('the level after is drawn without the output gain, so a cut lies below before', () => {
  // The curve cuts 6 dB at the first frequency and the output gain adds 10 dB on top.
  const heard: SpectrumFrame = { ...frame, before: [-30, -30], after: [-26, -20] };
  const [after, before] = seriesToDraw(heard, true, 10);
  assert.deepEqual(after.levels, [-36, -30]);
  assert.deepEqual(before.levels, [-30, -30]);
  assert.ok(spectrumY(after.levels[0], 155) > spectrumY(before.levels[0], 155));
  assert.deepEqual(seriesToDraw(heard, true)[0].levels, [-26, -20]);
});

test('a bypassed equalizer has no output gain to take off', () => {
  assert.equal(outputGainInSpectrum({ bypassed: false, outGain: 4.5 }), 4.5);
  assert.equal(outputGainInSpectrum({ bypassed: true, outGain: 4.5 }), 0);
  assert.equal(outputGainInSpectrum({ bypassed: false }), 0);
});

test('a fading picture ends only when no output gain could still show it', () => {
  assert.ok(SPECTRUM_SILENCE_DB + EQ_MAX_DB < SPECTRUM_BOTTOM_DB);
  const quiet: SpectrumFrame = { ...frame, before: [-70, -120], after: [-88, -120] };
  assert.notEqual(fallFrame(quiet, 1), null);
  assert.equal(fallFrame(quiet, 20), null);
});

test('the frequency axis is the curve\'s', () => {
  const points = spectrumPoints([20, 1000, 20000], [-30, -30, -30], 600, 90);
  assert.equal(points[0].x, PLOT_MARGIN);
  assert.equal(points[2].x, 600 - PLOT_MARGIN);
  assert.equal(points[1].x, xOfHz(1000, 600));
  assert.equal(points[1].y, spectrumY(-30, 90));
});

test('View A/B adds the level before; the level after is the same either way', () => {
  const both = seriesToDraw(frame, true);
  const only = seriesToDraw(frame, false);
  assert.deepEqual(both.map((one) => one.side), ['after', 'before']);
  assert.deepEqual(only.map((one) => one.side), ['after']);
  assert.deepEqual(both[0], only[0]);
});

test('nothing is drawn without a frame or with every level under the scale', () => {
  assert.deepEqual(seriesToDraw(null, true), []);
  assert.deepEqual(seriesToDraw({ ...frame, before: [-120, -90], after: [-120, -100] }, true), []);
  assert.deepEqual(seriesToDraw({ ...frame, after: [-120, -120] }, true).map((one) => one.side), ['before']);
});

test('the layer is sized for the screen density and only resized when needed', (run) => {
  Object.assign(globalThis, { devicePixelRatio: 1.5 });
  run.after(() => Object.assign(globalThis, { devicePixelRatio: 1 }));
  let resizes = 0;
  const size = { width: 0, height: 0 };
  const calls: string[] = [];
  const context = new Proxy({} as Record<string, unknown>, {
    get: (target, key: string) => key in target ? target[key] : (...args: unknown[]) => {
      calls.push(`${key} ${args.join(' ')}`);
      return { width: 20 };
    },
  });
  const canvas = {
    clientWidth: 600, clientHeight: 150,
    get width() { return size.width; },
    set width(value: number) { resizes++; size.width = value; },
    get height() { return size.height; },
    set height(value: number) { size.height = value; },
    getContext: () => context,
  } as unknown as HTMLCanvasElement;
  assert.equal(paintSpectrumLayer(canvas, frame, true), true);
  assert.equal(paintSpectrumLayer(canvas, frame, true), true);
  assert.deepEqual([size.width, size.height, resizes], [900, 225, 1]);
  assert.ok(calls.includes('setTransform 1.5 0 0 1.5 0 0'));
  assert.equal(calls.filter((call) => call.startsWith('fillText')).length, 4);
  calls.length = 0;
  paintSpectrumLayer(canvas, null, true);
  assert.deepEqual(calls.map((call) => call.split(' ')[0]), ['setTransform', 'clearRect']);
});

test('a valid message gives a frame', () => {
  assert.deepEqual(parseSpectrumMessage(message()), frame);
});

test('a broken or foreign message is dropped', () => {
  for (const raw of [
    'not json', 'null', '[]', message({ v: 2 }), message({ seq: '1' }), message({ active: 1 }),
    message({ before_db: [-40] }), message({ after_db: [-30, null] }), message({ freqs_hz: [0, 1000] }),
    message({ after_db: undefined }),
  ]) assert.equal(parseSpectrumMessage(raw), null, raw);
});

/** A browser storage that keeps its values here. */
const storage = (values: Record<string, string>) => () => ({
  getItem: (key: string) => values[key] ?? null,
  setItem: (key: string, value: string) => { values[key] = value; },
});
/** A storage that the browser refuses. */
const blocked = (): never => { throw new Error('storage blocked'); };

test('a choice is on until switched off, and is remembered', () => {
  const values: Record<string, string> = {};
  assert.equal(readChoice(SHOW_KEY, storage(values)), true);
  assert.equal(writeChoice(SHOW_KEY, false, storage(values)), true);
  assert.equal(readChoice(SHOW_KEY, storage(values)), false);
  assert.equal(readChoice(VIEW_AB_KEY, storage(values)), true);
  writeChoice(SHOW_KEY, true, storage(values));
  assert.equal(readChoice(SHOW_KEY, storage(values)), true);
});

test('broken or missing storage leaves the choices usable', () => {
  assert.equal(readChoice(SHOW_KEY, storage({ [SHOW_KEY]: '{garbage' })), true);
  assert.equal(readChoice(SHOW_KEY, blocked), true);
  assert.equal(writeChoice(SHOW_KEY, false, blocked), false);
  assert.deepEqual([spectrumPrefs.showSpectrum, spectrumPrefs.viewAb], [true, true]); // no window here
  try {
    assert.equal(toggleViewAb(), false);
    assert.equal(spectrumPrefs.viewAb, false);
  } finally {
    spectrumPrefs.viewAb = true;
  }
});

test('the stream is wanted only for a visible equalizer popup with Spectrum on and a backend', () => {
  const open = { eqPopupOpen: true, graphShown: true, showSpectrum: true, online: true, hidden: false };
  assert.equal(wantsSpectrumStream(open), true);
  const changes = [
    { eqPopupOpen: false }, { graphShown: false }, { showSpectrum: false }, { online: false }, { hidden: true },
  ];
  for (const change of changes) {
    assert.equal(wantsSpectrumStream({ ...open, ...change }), false, JSON.stringify(change));
  }
});

/** An EventSource whose messages and failures the test sends. */
class FakeSource implements EventStreamSource {
  readyState = 1;
  closed = false;
  onopen: ((ev: Event) => unknown) | null = null;
  onerror: ((ev: Event) => unknown) | null = null;
  private listener: ((ev: Event) => void) | null = null;
  /** Remember who gets the messages. */
  addEventListener(_type: string, listener: (ev: Event) => void): void { this.listener = listener; }
  /** Note that the stream closed it. */
  close(): void { this.closed = true; }
  /** Deliver one message. */
  send(data: string): void { this.listener?.({ data } as unknown as Event); }
  /** Report the connection as open. */
  open(): void { this.onopen?.({} as Event); }
  /** Report a failure in this state. */
  fail(readyState: number): void { this.readyState = readyState; this.onerror?.({} as Event); }
}

/** A stream with its opened sources, its waiting timers and every frame it handed out. */
function harness() {
  const sources: FakeSource[] = [];
  const timers = new Map<number, { run: () => void; delayMs: number }>();
  let nextId = 0;
  const stream = new SpectrumStream({
    openSource: (url) => {
      assert.equal(url, API_PATHS.spectrumStream);
      sources.push(new FakeSource());
      return sources[sources.length - 1];
    },
    setTimer: (run, delayMs) => { timers.set(++nextId, { run, delayMs }); return nextId; },
    clearTimer: (id) => { timers.delete(id); },
  });
  const seen: (SpectrumFrame | null)[] = [];
  stream.subscribe((got) => seen.push(got));
  /** Run the oldest timer; return its delay. */
  const fire = (): number => {
    const [id, timer] = [...timers][0];
    timers.delete(id);
    timer.run();
    return timer.delayMs;
  };
  return { stream, sources, timers, seen, fire };
}

test('one connection while wanted, and a late listener gets the latest frame', () => {
  const { stream, sources, seen } = harness();
  assert.equal(sources.length, 0);
  stream.setWanted(true);
  stream.setWanted(true);
  assert.equal(sources.length, 1);
  sources[0].send(message());
  sources[0].send('broken');
  assert.deepEqual(seen.at(-1), frame);
  const late: (SpectrumFrame | null)[] = [];
  const leave = stream.subscribe((got) => late.push(got));
  assert.deepEqual(late, [frame]);
  leave();
  sources[0].send(message({ seq: 2 }));
  assert.equal(late.length, 1);
});

test('the backend tells when no audio reaches the equalizer', () => {
  const { stream, sources, seen, fire } = harness();
  stream.setWanted(true);
  assert.equal(isWithoutAudio(seen.at(-1)!), false, 'unknown before the first picture');
  sources[0].send(message({ active: false }));
  assert.equal(isWithoutAudio(seen.at(-1)!), true);
  sources[0].send(message({ before_db: [-120, -120], after_db: [-120, -120] }));
  assert.equal(isWithoutAudio(seen.at(-1)!), false, 'silent, but live');
  sources[0].send(message({ active: false }));
  fire();
  assert.equal(isWithoutAudio(seen.at(-1)!), true, 'a falling picture keeps the state');
});

test('closing empties the picture, drops the timers and ignores the old source', () => {
  const { stream, sources, timers, seen } = harness();
  stream.setWanted(true);
  sources[0].send(message());
  stream.setWanted(false);
  assert.equal(sources[0].closed, true);
  assert.equal(seen.at(-1), null);
  assert.equal(timers.size, 0);
  sources[0].send(message({ seq: 2 }));
  assert.equal(seen.at(-1), null);
});

test('without messages the picture falls to nothing instead of freezing', () => {
  const { stream, sources, timers, seen, fire } = harness();
  stream.setWanted(true);
  sources[0].send(message());
  assert.equal(fire(), SPECTRUM_STALE_MS);
  assert.ok((seen.at(-1) as SpectrumFrame).after[0] < -30);
  for (let steps = 0; timers.size > 0 && steps < 200; steps++) fire();
  assert.equal(seen.at(-1), null);
  assert.equal(timers.size, 0);
});

test('a fall step lowers both sides and ends once nothing shows', () => {
  const lower = fallFrame(frame, 10) as SpectrumFrame;
  assert.deepEqual([lower.before, lower.after], [[-50, -60], [-40, -70]]);
  assert.equal(fallFrame(frame, 60), null);
});

test('the picture falls about as fast as the backend lets it fall', () => {
  const perSecond = (SPECTRUM_FALL_STEP_DB * 1000) / SPECTRUM_FALL_STEP_MS;
  assert.ok(Math.abs(perSecond / SPECTRUM_FALL_DB_PER_S - 1) < 0.02);
});

test('only a refused source is retried by timer', () => {
  const { stream, sources, timers, fire } = harness();
  stream.setWanted(true);
  sources[0].fail(0); // the browser reconnects by itself
  assert.equal(timers.size, 0);
  sources[0].fail(2);
  assert.equal(sources[0].closed, true);
  assert.equal(fire(), SPECTRUM_RETRY_MS);
  assert.equal(sources.length, 2);
  sources[1].fail(2);
  stream.setWanted(false);
  assert.equal(timers.size, 0);
});

test('a refused or lost connection is told until it works again', () => {
  const { stream, sources, fire } = harness();
  let failed = false;
  stream.subscribe((_frame, now) => { failed = now; });
  stream.setWanted(true);
  assert.equal(failed, false);
  sources[0].fail(2);
  assert.equal(failed, true);
  fire();
  assert.equal(failed, true, 'still failed while the next try is open');
  sources[1].open();
  assert.equal(failed, false);
  sources[1].fail(0);
  assert.equal(failed, true);
  sources[1].send(message());
  assert.equal(failed, false);
  sources[1].fail(2);
  stream.setWanted(false);
  assert.equal(failed, false, 'switched off is not failed');
});

test('a browser without the stream counts as failed', () => {
  const stream = new SpectrumStream({ openSource: () => null, setTimer: () => 0, clearTimer: () => {} });
  let failed = false;
  stream.subscribe((_frame, now) => { failed = now; });
  stream.setWanted(true);
  assert.equal(failed, true);
});
