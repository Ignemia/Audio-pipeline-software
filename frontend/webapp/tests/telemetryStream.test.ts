// The stream of live values: packets, three failures, the wait before the next try, and a hidden tab.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import './appHarness.ts';
import { FakeEventSource, FakeTimers, fakeStreamDeps, lastSource } from './fakeEventSource.ts';

const page = new EventTarget() as EventTarget & { hidden: boolean };
Object.assign(globalThis, { document: page, EventSource: FakeEventSource });

const { STREAM_EVENT_NAME, TelemetryStreamClient } = await import('../src/workstation/telemetryStreamClient.ts');
const { STREAM_RETRY_MS } = await import('../src/constants/pollingConstants.ts');

let timers = new FakeTimers();
let client = new TelemetryStreamClient(fakeStreamDeps(timers));
let packets: Record<string, unknown>[] = [];
let fallbacks = 0;

/** Hides or shows the tab. */
function setHidden(isHidden: boolean): void {
  page.hidden = isHidden;
  page.dispatchEvent(new Event('visibilitychange'));
}

/** The server sends one packet. */
function sendPacket(data: unknown): void {
  lastSource().send(STREAM_EVENT_NAME, JSON.stringify({ v: 1, seq: 1, t_ns: 1, data }));
}

beforeEach(() => {
  client.stop();
  page.hidden = false;
  FakeEventSource.opened = [];
  timers = new FakeTimers();
  packets = [];
  fallbacks = 0;
  client = new TelemetryStreamClient(fakeStreamDeps(timers));
  assert.equal(client.start((packet) => packets.push(packet), () => { fallbacks += 1; }), true);
});

test('packets are handed on and a broken one is skipped', () => {
  assert.equal(lastSource().url, '/api/telemetry/stream');
  sendPacket({ total_dsp_us: 12 });
  for (const raw of ['{"data":', 'null', '[]', '{"data":null}', '{"v":1}', '7']) lastSource().send(STREAM_EVENT_NAME, raw);
  sendPacket({ total_dsp_us: 13 });
  assert.deepEqual(packets, [{ total_dsp_us: 12 }, { total_dsp_us: 13 }]);
  assert.equal(fallbacks, 0);
});

test('the third failure in a row gives the stream up and it is tried again after ten seconds', () => {
  const first = lastSource();
  first.fail();
  first.fail();
  assert.equal(fallbacks, 0);
  assert.equal(first.isClosed, false, 'the browser itself still tries');
  first.fail();
  assert.equal(fallbacks, 1);
  assert.equal(first.isClosed, true);
  assert.deepEqual(timers.delays(), [STREAM_RETRY_MS]);
  timers.elapse(STREAM_RETRY_MS);
  assert.equal(FakeEventSource.opened.length, 2);
  sendPacket({ total_dsp_us: 14 });
  assert.deepEqual(packets, [{ total_dsp_us: 14 }]);
});

test('a packet between two failures starts the count again', () => {
  lastSource().fail();
  lastSource().fail();
  sendPacket({});
  lastSource().fail();
  lastSource().fail();
  assert.equal(fallbacks, 0);
});

test('a stream the server refused is given up at the first failure', () => {
  lastSource().fail(true);
  assert.equal(fallbacks, 1);
  assert.deepEqual(timers.delays(), [STREAM_RETRY_MS]);
});

test('a hidden tab closes the stream and a visible one opens one new stream', () => {
  setHidden(true);
  assert.equal(lastSource().isClosed, true);
  setHidden(false);
  setHidden(false);
  assert.equal(FakeEventSource.opened.length, 2);
  assert.equal(lastSource().isClosed, false);
});

test('a tab that is hidden when the wait is over opens the stream only when it is shown', () => {
  lastSource().fail(true);
  setHidden(true);
  timers.elapse(STREAM_RETRY_MS);
  assert.equal(FakeEventSource.opened.length, 1);
  setHidden(false);
  assert.equal(FakeEventSource.opened.length, 2);
});

test('a stopped client opens nothing any more and hears no late packet', () => {
  lastSource().fail(true);
  client.stop();
  assert.deepEqual(timers.delays(), []);
  setHidden(true);
  setHidden(false);
  sendPacket({ total_dsp_us: 15 });
  assert.equal(FakeEventSource.opened.length, 1);
  assert.deepEqual(packets, []);
});
