// Compare gives its sound device back when it is left, and leaves the keys to an open dialog.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ReviewConstants as RC } from '../src/review/ReviewConstants.ts';
import {
  deleteTake,
  getDurationSec,
  onReviewKeydown,
  refreshTakes,
  releaseAudio,
  review,
  seekTo,
  selectTake,
  setActiveTrack,
  setVolume,
  toggleLoop,
  togglePlay,
} from '../src/review/reviewController.ts';

const calls: string[] = [];
/** A gain stage that keeps the value it was last set to and where it leads. */
interface FakeGain {
  gain: { value: number; setValueAtTime: (value: number) => void; setTargetAtTime: (value: number) => void };
  next: FakeGain | null;
  connect: (node: FakeGain) => void;
}
interface FakeSource {
  buffer: { duration: number } | null;
  loop: boolean;
  stopped: boolean;
  startOffset: number;
  target: FakeGain | null;
  onended: (() => void) | null;
}
const activeSources: FakeSource[] = [];
let context: { currentTime: number }; // the one the controller made; a test moves its clock
let frame: () => void = () => {}; // the frame the controller asked for last

/** Just enough of the browser's audio for loading a take. */
class FakeAudioContext {
  state = 'running';
  currentTime = 0;
  destination = {};
  constructor() {
    context = this;
  }
  createGain(): FakeGain {
    const gain = {
      value: 0,
      setValueAtTime: (value: number) => { gain.value = value; },
      setTargetAtTime: (value: number) => { gain.value = value; },
    };
    const stage: FakeGain = { gain, next: null, connect: (node) => { stage.next = node; } };
    return stage;
  }
  createBufferSource(): object {
    const src = {
      buffer: null as { duration: number } | null,
      loop: false,
      stopped: false,
      startOffset: 0,
      target: null as FakeGain | null,
      onended: null as (() => void) | null,
      connect: (node: FakeGain) => { src.target = node; },
      start: (_when?: number, offset?: number) => {
        src.startOffset = offset ?? 0;
      },
      stop: () => {
        src.stopped = true;
      },
      disconnect: () => {},
    };
    activeSources.push(src);
    return src;
  }
  async decodeAudioData(data: ArrayBuffer): Promise<{ duration: number }> {
    return { duration: data.byteLength || 2 }; // a test tells takes apart by their size
  }
  async suspend(): Promise<void> {
    this.state = 'suspended';
    calls.push('suspend');
  }
  async resume(): Promise<void> {
    this.state = 'running';
    calls.push('resume');
  }
}

const okResponse = (bytes: number): Response =>
  ({ ok: true, status: 200, arrayBuffer: async () => new ArrayBuffer(bytes) }) as Response;

Object.assign(globalThis, {
  window: { AudioContext: FakeAudioContext },
  fetch: async () => okResponse(0),
  requestAnimationFrame: (callback: () => void) => { frame = callback; return 1; },
  cancelAnimationFrame: () => {},
});
const TAKE = { recording_id: 'one', raw_audio_url: '/raw', processed_audio_url: '/proc' };

test('leaving Compare frees both tracks and suspends the sound device', async () => {
  await selectTake(TAKE);
  assert.equal(getDurationSec(), 2);
  releaseAudio();
  assert.equal(getDurationSec(), 0);
  assert.deepEqual(calls, ['suspend']);
});

test('a take still loading when Compare is left is dropped', async () => {
  const loading = selectTake(TAKE);
  releaseAudio();
  assert.equal(await loading, false);
  assert.equal(getDurationSec(), 0);
});

test('the late answer of a take does not replace the one chosen after it', async () => {
  const quick = globalThis.fetch;
  const held: (() => void)[] = [];
  globalThis.fetch = async (url) => {
    if (!String(url).startsWith('/slow')) return okResponse(3);
    return new Promise((done) => held.push(() => done(okResponse(7))));
  };
  const first = selectTake({ recording_id: 'a', raw_audio_url: '/slow-raw', processed_audio_url: '/slow-proc' });
  await selectTake({ recording_id: 'b', raw_audio_url: '/raw', processed_audio_url: '/proc' });
  for (const answer of held) answer();
  assert.equal(await first, false);
  assert.equal(getDurationSec(), 3);
  globalThis.fetch = quick;
});

test('deleting the last take clears buffers and prevents playing deleted audio', async () => {
  const prevFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => okResponse(5);
    assert.equal(await selectTake(TAKE), true);
    assert.equal(getDurationSec(), 5);

    globalThis.fetch = async (url, init) => {
      if (init && init.method === 'DELETE') return { ok: true, status: 200 } as Response;
      if (String(url) === RC.API_RECORDINGS) {
        return { ok: true, status: 200, json: async () => ({ data: { recordings: [] } }) } as Response;
      }
      return okResponse(5);
    };

    assert.equal(await deleteTake(TAKE.recording_id), true);
    assert.equal(review.selectedTake, null);
    assert.equal(getDurationSec(), 0);
    assert.equal(review.durationSec, 0);
    assert.equal(togglePlay(), false);
  } finally {
    globalThis.fetch = prevFetch;
  }
});

test('switching takes clears prior buffers immediately before new buffers finish loading', async () => {
  const prevFetch = globalThis.fetch;
  const pending: (() => void)[] = [];
  try {
    globalThis.fetch = async () => okResponse(4);
    assert.equal(await selectTake({ recording_id: 'first', raw_audio_url: '/a-raw', processed_audio_url: '/a-proc' }), true);
    assert.equal(getDurationSec(), 4);

    globalThis.fetch = async () => new Promise((resolve) => pending.push(() => resolve(okResponse(6))));
    const switching = selectTake({ recording_id: 'second', raw_audio_url: '/b-raw', processed_audio_url: '/b-proc' });
    assert.equal(getDurationSec(), 0);
    assert.equal(review.durationSec, 0);
    assert.equal(togglePlay(), false);

    for (const resolve of pending) resolve();
    assert.equal(await switching, true);
    assert.equal(getDurationSec(), 6);
  } finally {
    globalThis.fetch = prevFetch;
  }
});

test('rejected stale load from before leaving Compare does not wipe reloaded same take', async () => {
  const prevFetch = globalThis.fetch;
  const rejectFirst: ((reason: Error) => void)[] = [];
  let attempt = 0;
  try {
    globalThis.fetch = async () => {
      if (attempt === 0) {
        return new Promise((_resolve, reject) => rejectFirst.push(reject));
      }
      return okResponse(9);
    };

    const firstLoad = selectTake(TAKE);
    releaseAudio();
    attempt = 1;
    assert.equal(await selectTake(TAKE), true);
    assert.equal(getDurationSec(), 9);

    for (const reject of rejectFirst) reject(new Error('stale network failure'));
    assert.equal(await firstLoad, false);
    assert.equal(getDurationSec(), 9);
    assert.equal(review.durationSec, 9);
  } finally {
    globalThis.fetch = prevFetch;
  }
});

test('non-OK HTTP response fails take load and leaves buffers cleared', async () => {
  const prevFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => okResponse(4);
    assert.equal(await selectTake(TAKE), true);
    assert.equal(getDurationSec(), 4);

    globalThis.fetch = async (url) => {
      if (String(url).includes('/raw')) return { ok: false, status: 404, arrayBuffer: async () => new ArrayBuffer(0) } as Response;
      return okResponse(4);
    };
    assert.equal(await selectTake(TAKE), false);
    assert.equal(getDurationSec(), 0);

    globalThis.fetch = async (url) => {
      if (String(url).includes('/proc')) return { ok: false, status: 500, arrayBuffer: async () => new ArrayBuffer(0) } as Response;
      return okResponse(4);
    };
    assert.equal(await selectTake(TAKE), false);
    assert.equal(getDurationSec(), 0);
  } finally {
    globalThis.fetch = prevFetch;
  }
});

test('under an open dialog the Compare keys do nothing', () => {
  let isKept = false;
  const press = { key: 'a', code: 'KeyA', target: null, preventDefault: () => (isKept = true) } as unknown as KeyboardEvent;
  review.activeTrack = RC.TRACK_B;
  onReviewKeydown(press, true);
  assert.equal(review.activeTrack, RC.TRACK_B);
  onReviewKeydown(press);
  assert.equal(review.activeTrack, RC.TRACK_A);
  assert.equal(isKept, false);
});

test('Tab is not intercepted so focus navigation works freely', () => {
  let isPrevented = false;
  const tabPress = {
    key: 'Tab',
    code: 'Tab',
    shiftKey: false,
    target: null,
    preventDefault: () => (isPrevented = true),
  } as unknown as KeyboardEvent;
  const shiftTabPress = {
    key: 'Tab',
    code: 'Tab',
    shiftKey: true,
    target: null,
    preventDefault: () => (isPrevented = true),
  } as unknown as KeyboardEvent;
  review.activeTrack = RC.TRACK_A;
  onReviewKeydown(tabPress);
  assert.equal(isPrevented, false);
  assert.equal(review.activeTrack, RC.TRACK_A);
  onReviewKeydown(shiftTabPress);
  assert.equal(isPrevented, false);
  assert.equal(review.activeTrack, RC.TRACK_A);
});

test('T toggles between Track A and Track B unless suppressed by a dialog or popover', () => {
  let isPrevented = false;
  const togglePress = {
    key: 't',
    code: 'KeyT',
    target: null,
    preventDefault: () => (isPrevented = true),
  } as unknown as KeyboardEvent;
  review.activeTrack = RC.TRACK_A;
  onReviewKeydown(togglePress);
  assert.equal(review.activeTrack, RC.TRACK_B);
  assert.equal(isPrevented, false);
  onReviewKeydown(togglePress);
  assert.equal(review.activeTrack, RC.TRACK_A);
  onReviewKeydown(togglePress, true);
  assert.equal(review.activeTrack, RC.TRACK_A);
});

test('playback, seeking with clamping, and loop toggling stay synchronized', async () => {
  const prevFetch = globalThis.fetch;
  try {
    activeSources.length = 0;
    review.isLooping = false;
    globalThis.fetch = async () => okResponse(10);
    assert.equal(await selectTake(TAKE), true);
    assert.equal(getDurationSec(), 10);

    assert.equal(seekTo(3.5), true);
    assert.equal(review.positionSec, 3.5);
    assert.equal(seekTo(-2), true);
    assert.equal(review.positionSec, 0);
    assert.equal(seekTo(99), true);
    assert.equal(review.positionSec, 10);

    assert.equal(seekTo(2.5), true);
    assert.equal(togglePlay(), true);
    assert.equal(review.isPlaying, true);
    assert.equal(activeSources.length, 2);
    assert.equal(activeSources[0].startOffset, 2.5);
    assert.equal(activeSources[1].startOffset, 2.5);

    assert.equal(toggleLoop(), true);
    assert.equal(review.isLooping, true);
    assert.equal(activeSources[0].loop, true);
    assert.equal(activeSources[1].loop, true);

    assert.equal(togglePlay(), false);
    assert.equal(review.isPlaying, false);
    assert.equal(activeSources[0].stopped, true);
    assert.equal(activeSources[1].stopped, true);
  } finally {
    review.isLooping = false;
    releaseAudio();
    globalThis.fetch = prevFetch;
  }
});

const RAW_SEC = 10;
const PROC_SEC = 12;
const CLOCK_TOL_SEC = 1e-9;
/** The raw and the processed track have different lengths, so a test can tell them apart. */
const twoTracks = async (url: unknown): Promise<Response> => okResponse(String(url) === '/raw' ? RAW_SEC : PROC_SEC);
/** The two sources of the playback that runs. */
const playing = (): FakeSource[] => activeSources.filter((source) => !source.stopped);
/** The lengths of the tracks that can be heard. */
const audible = (): number[] => playing()
  .filter((source) => source.target?.gain.value === 1)
  .map((source) => source.buffer?.duration ?? 0);
const near = (actual: number, expected: number): void => assert.ok(
  Math.abs(actual - expected) < CLOCK_TOL_SEC, `${actual} s instead of ${expected} s`,
);
/** Press one of the keys of Compare. */
const press = (key: string): void => onReviewKeydown({ key, code: '', target: null } as unknown as KeyboardEvent);
/** Move the sound clock on to `elapsed` seconds after the start of the sound, and draw a frame. */
function playFor(elapsed: number, startedAt: number): void {
  context.currentTime = startedAt + START_DELAY_SEC + elapsed;
  frame();
}
const START_DELAY_SEC = 0.015; // the controller starts both tracks this much later

test('exactly the chosen track of the two is heard', async () => {
  const prevFetch = globalThis.fetch;
  try {
    activeSources.length = 0;
    review.activeTrack = RC.TRACK_B;
    globalThis.fetch = twoTracks;
    assert.equal(await selectTake(TAKE), true);
    assert.equal(togglePlay(), true);
    assert.equal(playing().length, 2);
    assert.deepEqual(audible(), [PROC_SEC]);
    press('a');
    assert.deepEqual(audible(), [RAW_SEC]);
    press('b');
    assert.deepEqual(audible(), [PROC_SEC]);
    press('t');
    assert.deepEqual(audible(), [RAW_SEC]);
    togglePlay();
    setActiveTrack(RC.TRACK_B); // chosen while paused
    togglePlay();
    assert.deepEqual(audible(), [PROC_SEC]);
  } finally {
    releaseAudio();
    globalThis.fetch = prevFetch;
  }
});

test('the position follows the sound clock, goes round with Loop and ends without it', async () => {
  const prevFetch = globalThis.fetch;
  try {
    activeSources.length = 0;
    review.isLooping = false;
    globalThis.fetch = twoTracks;
    assert.equal(await selectTake(TAKE), true);
    assert.equal(getDurationSec(), RAW_SEC, 'the shorter track sets the length');
    seekTo(2);
    let startedAt = context.currentTime;
    togglePlay();
    playFor(3, startedAt);
    near(review.positionSec, 5);
    togglePlay();
    near(review.positionSec, 5);
    startedAt = context.currentTime;
    togglePlay();
    assert.deepEqual(playing().map((source) => source.startOffset.toFixed(3)), ['5.000', '5.000']);
    playFor(20, startedAt);
    near(review.positionSec, RAW_SEC);
    playing()[0].onended?.();
    assert.equal(review.isPlaying, false);
    assert.equal(review.positionSec, 0);

    toggleLoop();
    startedAt = context.currentTime;
    togglePlay();
    playFor(RAW_SEC + 4, startedAt);
    near(review.positionSec, 4);
  } finally {
    review.isLooping = false;
    releaseAudio();
    globalThis.fetch = prevFetch;
  }
});

test('the volume reaches the sound output', async () => {
  const prevFetch = globalThis.fetch;
  try {
    activeSources.length = 0;
    globalThis.fetch = twoTracks;
    await selectTake(TAKE);
    togglePlay();
    const master = playing()[0].target?.next;
    assert.equal(master?.gain.value, 1);
    setVolume('0.25');
    assert.equal(review.volume, '0.25');
    assert.equal(master?.gain.value, 0.25);
  } finally {
    setVolume('1.0');
    releaseAudio();
    globalThis.fetch = prevFetch;
  }
});

test('a refresh that gets no answer says so and keeps the takes', async () => {
  const prevFetch = globalThis.fetch;
  try {
    globalThis.fetch = twoTracks;
    await selectTake(TAKE);
    review.takes = [TAKE] as never;
    globalThis.fetch = async () => { throw new Error('no answer'); };
    assert.equal(await refreshTakes(), false);
    assert.equal(review.loadError, true);
    assert.equal(review.takes.length, 1);
    assert.equal(review.selectedTake?.recording_id, TAKE.recording_id);
    assert.equal(getDurationSec(), RAW_SEC);
  } finally {
    review.takes = [];
    review.loadError = false;
    releaseAudio();
    globalThis.fetch = prevFetch;
  }
});
