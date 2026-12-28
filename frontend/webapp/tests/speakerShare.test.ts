// The live monitor waits while a take plays.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createSpeakerShare } from '../src/workstation/speakerShare.ts';

/** A monitor that notes what was done to it. */
function monitor(isPlaying: boolean): { log: string[]; share: (isOtherPlaying: boolean) => Promise<void> } {
  const log: string[] = [];
  const share = createSpeakerShare({
    isMonitorPlaying: () => isPlaying,
    pauseMonitor: async () => void log.push('pause'),
    resumeMonitorIfAllowed: async () => void log.push('resume'),
  });
  return { log, share };
}

test('a playing monitor pauses and comes back', async () => {
  const { log, share } = monitor(true);
  await share(true);
  await share(false);
  await share(false);
  assert.deepEqual(log, ['pause', 'resume']);
});

test('a silent monitor is left alone', async () => {
  const { log, share } = monitor(false);
  await share(true);
  await share(false);
  assert.deepEqual(log, []);
});

test('resume waits for an in-flight pause to finish before starting', async () => {
  const log: string[] = [];
  let finishPause = (): void => {};
  const share = createSpeakerShare({
    isMonitorPlaying: () => true,
    pauseMonitor: async () => {
      log.push('pause:start');
      await new Promise<void>((resolve) => { finishPause = resolve; });
      log.push('pause:end');
    },
    resumeMonitorIfAllowed: async () => {
      log.push('resume:start');
      log.push('resume:end');
    },
  });
  const pausing = share(true);
  const resuming = share(false);
  await Promise.resolve();
  assert.deepEqual(log, ['pause:start']);
  finishPause();
  await Promise.all([pausing, resuming]);
  assert.deepEqual(log, ['pause:start', 'pause:end', 'resume:start', 'resume:end']);
});
