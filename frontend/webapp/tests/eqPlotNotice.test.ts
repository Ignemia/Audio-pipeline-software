// M14, M15: the line on the plot that says why a curve or the spectrum is missing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { PLOT_NOTICE, plotNotice, QuietWatch, SPECTRUM_QUIET_MS } from '../src/workstation/eqPlotNotice.ts';

const fine = { online: true, curveFailed: false, showSpectrum: true, spectrumFailed: false, spectrumQuiet: false };

test('the plot says one thing at a time, a missing curve first', () => {
  const all = { online: false, curveFailed: true, showSpectrum: true, spectrumFailed: true, spectrumQuiet: true };
  assert.equal(plotNotice(all), PLOT_NOTICE.curveOffline);
  assert.equal(plotNotice({ ...all, online: true }), PLOT_NOTICE.curveFailed);
  assert.equal(plotNotice({ ...all, online: true, curveFailed: false }), PLOT_NOTICE.spectrumFailed);
  assert.equal(plotNotice({ ...fine, spectrumQuiet: true }), PLOT_NOTICE.spectrumQuiet);
  assert.equal(plotNotice(fine), '');
});

test('with Spectrum off nothing is said about it', () => {
  assert.equal(plotNotice({ ...fine, showSpectrum: false, spectrumFailed: true, spectrumQuiet: true }), '');
});

function quietHarness() {
  const seen: boolean[] = [];
  let timer: { run: () => void; delayMs: number } | null = null;
  const watch = new QuietWatch(
    (quiet) => seen.push(quiet),
    (run, delayMs) => { timer = { run, delayMs }; return 1; },
    () => { timer = null; }
  );
  const fire = (): number => {
    const due = timer!;
    timer = null;
    due.run();
    return due.delayMs;
  };
  return { watch, seen, fire, armed: () => timer !== null };
}

test('a pause between words is not quiet, a longer one is, and a voice ends it at once', () => {
  const { watch, seen, fire, armed } = quietHarness();
  watch.note(false);
  watch.note(false);
  watch.note(true);
  assert.equal(armed(), false);
  assert.deepEqual(seen, []);
  watch.note(false);
  assert.equal(fire(), SPECTRUM_QUIET_MS);
  assert.equal(watch.note(false), false);
  watch.note(true);
  assert.deepEqual(seen, [true, false]);
});

test('stopping forgets the count', () => {
  const { watch, seen, armed } = quietHarness();
  watch.note(false);
  watch.stop();
  assert.equal(armed(), false);
  assert.deepEqual(seen, []);
});
