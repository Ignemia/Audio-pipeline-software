// The Monitor button and the sound agree, also after a failure, a double click or a change of who plays the monitor.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, REFUSAL, resetPage, sentTo, settle } from './appHarness.ts';
import { playerCalls, type BrowserAudioMonitorPlayer } from './fakePlayers.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { outputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { liveMonitor, monitorButton, player, toggleMonitor } = await import('../src/workstation/wsTransport.ts');
const { applyMonitorOutput } = await import('../src/workstation/wsMonitorOutput.ts');
const { recording, toggleRecord } = await import('../src/workstation/abRecording.ts');
const { ui } = await import('../src/workstation/wsState.ts');
const { API_PATHS } = await import('../src/constants/apiPaths.ts');
const { MONITOR_BUTTON_LOOKS } = await import('../src/constants/monitorOutput.ts');

const MONITOR = `POST ${API_PATHS.monitor}`;
const FAILURES = [
  ['refused', { isRefused: true }, REFUSAL],
  ['unanswered', { isLost: true }, 'The app does not answer.'],
] as const;

beforeEach(async () => {
  await player.stop();
  resetPage();
  connection.online = true;
  liveMonitor.monitorEnabled = false;
  liveMonitor.playerPlaying = false;
  outputRouting.monitorTarget = 'browser';
});

for (const [name, answer, reason] of FAILURES) {
  test(`off that is ${name} silences the page and says that the app did not confirm it`, async () => {
    await toggleMonitor();
    answers[MONITOR] = answer;
    assert.equal(await toggleMonitor(), false);
    assert.equal(player.isPlaying(), false);
    assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
    assert.equal(ui.toast.message, `Monitoring is paused in this page, but the app did not confirm it. ${reason}`);
  });

  test(`off that is ${name} leaves a monitor of the app on`, async () => {
    outputRouting.monitorTarget = 'hardware';
    await toggleMonitor();
    answers[MONITOR] = answer;
    assert.equal(await toggleMonitor(), false);
    assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.server);
    assert.equal(ui.toast.message, `Live monitoring could not be stopped. ${reason}`);
  });
}

test('a second click before the answer sends nothing', async () => {
  const release = holdNext(MONITOR);
  const first = toggleMonitor();
  assert.equal(await toggleMonitor(), false);
  release();
  assert.equal(await first, true);
  assert.deepEqual(sentTo(MONITOR), [{ enabled: true }]);
  assert.equal(await toggleMonitor(), true, 'the next click switches it off');
});

test('a stream that ends frees the sound device and is told, also during a recording', async () => {
  await toggleMonitor();
  await toggleRecord();
  playerCalls.length = 0;
  (player as unknown as BrowserAudioMonitorPlayer).endStream('Monitor audio stream closed');
  await settle();
  assert.deepEqual(playerCalls, ['stop']);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
  assert.equal(ui.toast.message, 'Live monitoring stopped. Monitor audio stream closed');
  assert.equal(recording.isRecording, true, 'the recording goes on');
  await toggleRecord();
});

test('once the app plays the monitor itself, the page plays nothing', async () => {
  await toggleMonitor();
  outputRouting.monitorTarget = 'hardware';
  await applyMonitorOutput('Desk speakers');
  assert.equal(player.isPlaying(), false);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.server);
});

test('with a lost microphone the monitor is on and is said to be heard later', async () => {
  answers[MONITOR] = { data: { monitor_enabled: true, engine_status: 'INPUT_LOST' } };
  for (const target of ['browser', 'hardware'] as const) {
    outputRouting.monitorTarget = target;
    liveMonitor.monitorEnabled = false;
    await player.stop();
    assert.equal(await toggleMonitor(), true);
    assert.equal(liveMonitor.monitorEnabled, true);
    assert.equal(ui.toast.message, '🎧 Monitoring is on. You will hear it once the microphone is back.', target);
  }
});
