// Compare gives its sound device back when it is left, and its keys switch, play and repeat.
import assert from 'node:assert/strict';
import { API_PATHS } from '../src/constants/apiPaths.ts';
import { beforeEach, test } from 'node:test';
import { ReviewConstants as RC } from '../src/review/ReviewConstants.ts';
import { comparePlayer } from '../src/review/comparePlayer.ts';
import { onReviewKeydown } from '../src/review/reviewKeys.ts';
import { review } from '../src/review/reviewState.ts';
import { deleteTake, leaveCompare, missingTakeReason, refreshTakes, selectTake } from '../src/review/takeLibrary.ts';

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
let context: FakeAudioContext | undefined; // the one the controller made; a test moves its clock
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
const emptyTakes = globalThis.fetch;

// Every test starts as the first one does: nothing loaded, a sound device that runs, nothing recorded.
beforeEach(() => {
  leaveCompare();
  if (context) context.state = 'running';
  globalThis.fetch = emptyTakes;
  comparePlayer.setVolume('1.0');
  Object.assign(review, { isLooping: false, activeTrack: RC.TRACK_A, takes: [], loadError: false, isListed: false });
  calls.length = 0;
  activeSources.length = 0;
});

test('leaving Compare frees both tracks and suspends the sound device', async () => {
  await selectTake(TAKE);
  assert.equal(comparePlayer.getDurationSec(), 2);
  leaveCompare();
  assert.equal(comparePlayer.getDurationSec(), 0);
  assert.deepEqual(calls, ['suspend']);
});

test('a take still loading when Compare is left is dropped', async () => {
  const loading = selectTake(TAKE);
  leaveCompare();
  assert.equal(await loading, false);
  assert.equal(comparePlayer.getDurationSec(), 0);
});

test('the late answer of a take does not replace the one chosen after it', async () => {
  const held: (() => void)[] = [];
  globalThis.fetch = async (url) => {
    if (!String(url).startsWith('/slow')) return okResponse(3);
    return new Promise((done) => held.push(() => done(okResponse(7))));
  };
  const first = selectTake({ recording_id: 'a', raw_audio_url: '/slow-raw', processed_audio_url: '/slow-proc' });
  await selectTake({ recording_id: 'b', raw_audio_url: '/raw', processed_audio_url: '/proc' });
  for (const answer of held) answer();
  assert.equal(await first, false);
  assert.equal(comparePlayer.getDurationSec(), 3);
});

test('deleting the last take clears buffers and prevents playing deleted audio', async () => {
  globalThis.fetch = async () => okResponse(5);
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.getDurationSec(), 5);

  globalThis.fetch = async (url, init) => {
    if (init && init.method === 'DELETE') return { ok: true, status: 200, json: async () => ({ success: true, data: {} }) } as Response;
    if (String(url) === API_PATHS.recordings) {
      return { ok: true, status: 200, json: async () => ({ success: true, data: { recordings: [] } }) } as Response;
    }
    return okResponse(5);
  };

  assert.equal(await deleteTake(TAKE.recording_id), true);
  assert.equal(review.selectedTake, null);
  assert.equal(comparePlayer.getDurationSec(), 0);
  assert.equal(review.durationSec, 0);
  assert.equal(comparePlayer.togglePlay(), false);
});

test('deleting another take leaves the open one loaded and playing', async () => {
  globalThis.fetch = async () => okResponse(5);
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.togglePlay(), true);

  const fetched: string[] = [];
  globalThis.fetch = async (url, init) => {
    fetched.push(String(url));
    if (init && init.method === 'DELETE') return { ok: true, status: 200, json: async () => ({ success: true, data: {} }) } as Response;
    return { ok: true, status: 200, json: async () => ({ success: true, data: { recordings: [TAKE] } }) } as Response;
  };

  assert.equal(await deleteTake('another'), true);
  assert.equal(review.isPlaying, true);
  assert.equal(comparePlayer.getDurationSec(), 5);
  assert.deepEqual(fetched, [`${API_PATHS.recordings}/another`, API_PATHS.recordings]);
});

test('switching takes clears prior buffers immediately before new buffers finish loading', async () => {
  const pending: (() => void)[] = [];
  globalThis.fetch = async () => okResponse(4);
  assert.equal(await selectTake({ recording_id: 'first', raw_audio_url: '/a-raw', processed_audio_url: '/a-proc' }), true);
  assert.equal(comparePlayer.getDurationSec(), 4);

  globalThis.fetch = async () => new Promise((resolve) => pending.push(() => resolve(okResponse(6))));
  const switching = selectTake({ recording_id: 'second', raw_audio_url: '/b-raw', processed_audio_url: '/b-proc' });
  assert.equal(comparePlayer.getDurationSec(), 0);
  assert.equal(review.durationSec, 0);
  assert.equal(comparePlayer.togglePlay(), false);

  for (const resolve of pending) resolve();
  assert.equal(await switching, true);
  assert.equal(comparePlayer.getDurationSec(), 6);
});

test('rejected stale load from before leaving Compare does not wipe reloaded same take', async () => {
  const rejectFirst: ((reason: Error) => void)[] = [];
  let attempt = 0;
  globalThis.fetch = async () => {
    if (attempt === 0) {
      return new Promise((_resolve, reject) => rejectFirst.push(reject));
    }
    return okResponse(9);
  };

  const firstLoad = selectTake(TAKE);
  leaveCompare();
  attempt = 1;
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.getDurationSec(), 9);

  for (const reject of rejectFirst) reject(new Error('stale network failure'));
  assert.equal(await firstLoad, false);
  assert.equal(comparePlayer.getDurationSec(), 9);
  assert.equal(review.durationSec, 9);
});

test('non-OK HTTP response fails take load and leaves buffers cleared', async () => {
  globalThis.fetch = async () => okResponse(4);
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.getDurationSec(), 4);

  globalThis.fetch = async (url) => {
    if (String(url).includes('/raw')) return { ok: false, status: 404, arrayBuffer: async () => new ArrayBuffer(0) } as Response;
    return okResponse(4);
  };
  assert.equal(await selectTake(TAKE), false);
  assert.equal(comparePlayer.getDurationSec(), 0);

  globalThis.fetch = async (url) => {
    if (String(url).includes('/proc')) return { ok: false, status: 500, arrayBuffer: async () => new ArrayBuffer(0) } as Response;
    return okResponse(4);
  };
  assert.equal(await selectTake(TAKE), false);
  assert.equal(comparePlayer.getDurationSec(), 0);
});

test('the A key chooses the raw track and is left to the browser', () => {
  let isKept = false;
  const press = { key: 'a', code: 'KeyA', target: null, preventDefault: () => (isKept = true) } as unknown as KeyboardEvent;
  review.activeTrack = RC.TRACK_B;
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

test('T toggles between Track A and Track B', () => {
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
});

test('playback, seeking with clamping, and loop toggling stay synchronized', async () => {
  globalThis.fetch = async () => okResponse(10);
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.getDurationSec(), 10);

  comparePlayer.seekTo(3.5);
  assert.equal(review.positionSec, 3.5);
  comparePlayer.seekTo(-2);
  assert.equal(review.positionSec, 0);
  comparePlayer.seekTo(99);
  assert.equal(review.positionSec, 10);

  comparePlayer.seekTo(2.5);
  assert.equal(comparePlayer.togglePlay(), true);
  assert.equal(review.isPlaying, true);
  assert.equal(activeSources.length, 2);
  assert.equal(activeSources[0].startOffset, 2.5);
  assert.equal(activeSources[1].startOffset, 2.5);

  assert.equal(comparePlayer.toggleLoop(), true);
  assert.equal(review.isLooping, true);
  assert.equal(activeSources[0].loop, true);
  assert.equal(activeSources[1].loop, true);

  assert.equal(comparePlayer.togglePlay(), false);
  assert.equal(review.isPlaying, false);
  assert.equal(activeSources[0].stopped, true);
  assert.equal(activeSources[1].stopped, true);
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
  context!.currentTime = startedAt + START_DELAY_SEC + elapsed;
  frame();
}
const START_DELAY_SEC = 0.015; // the controller starts both tracks this much later

test('exactly the chosen track of the two is heard', async () => {
  review.activeTrack = RC.TRACK_B;
  globalThis.fetch = twoTracks;
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.togglePlay(), true);
  assert.equal(playing().length, 2);
  assert.deepEqual(audible(), [PROC_SEC]);
  press('a');
  assert.deepEqual(audible(), [RAW_SEC]);
  press('b');
  assert.deepEqual(audible(), [PROC_SEC]);
  press('t');
  assert.deepEqual(audible(), [RAW_SEC]);
  comparePlayer.togglePlay();
  comparePlayer.setActiveTrack(RC.TRACK_B); // chosen while paused
  comparePlayer.togglePlay();
  assert.deepEqual(audible(), [PROC_SEC]);
});

test('the position follows the sound clock, goes round with Loop and ends without it', async () => {
  globalThis.fetch = twoTracks;
  assert.equal(await selectTake(TAKE), true);
  assert.equal(comparePlayer.getDurationSec(), RAW_SEC, 'the shorter track sets the length');
  comparePlayer.seekTo(2);
  let startedAt = context!.currentTime;
  comparePlayer.togglePlay();
  playFor(3, startedAt);
  near(review.positionSec, 5);
  comparePlayer.togglePlay();
  near(review.positionSec, 5);
  startedAt = context!.currentTime;
  comparePlayer.togglePlay();
  assert.deepEqual(playing().map((source) => source.startOffset.toFixed(3)), ['5.000', '5.000']);
  playFor(20, startedAt);
  near(review.positionSec, RAW_SEC);
  playing()[0].onended?.();
  assert.equal(review.isPlaying, false);
  assert.equal(review.positionSec, 0);

  comparePlayer.toggleLoop();
  startedAt = context!.currentTime;
  comparePlayer.togglePlay();
  playFor(RAW_SEC + 4, startedAt);
  near(review.positionSec, 4);
});

test('switching Loop off after a round leaves the play line where the sound is', async () => {
  globalThis.fetch = twoTracks;
  assert.equal(await selectTake(TAKE), true);
  comparePlayer.toggleLoop();
  const startedAt = context!.currentTime;
  comparePlayer.togglePlay();
  playFor(RAW_SEC + 4, startedAt);
  near(review.positionSec, 4);
  comparePlayer.toggleLoop();
  playFor(RAW_SEC + 4, startedAt);
  near(review.positionSec, 4);
  playFor(RAW_SEC + 5, startedAt);
  near(review.positionSec, 5);
});

test('the volume reaches the sound output', async () => {
  globalThis.fetch = twoTracks;
  await selectTake(TAKE);
  comparePlayer.togglePlay();
  const master = playing()[0].target?.next;
  assert.equal(master?.gain.value, 1);
  comparePlayer.setVolume('0.25');
  assert.equal(review.volume, '0.25');
  assert.equal(master?.gain.value, 0.25);
});

test('a refresh that gets no answer says so and keeps the takes', async () => {
  globalThis.fetch = twoTracks;
  await selectTake(TAKE);
  review.takes = [TAKE] as never;
  globalThis.fetch = async () => { throw new Error('no answer'); };
  assert.equal(await refreshTakes(), false);
  assert.equal(review.loadError, true);
  assert.equal(review.takes.length, 1);
  assert.equal(review.selectedTake?.recording_id, TAKE.recording_id);
  assert.equal(comparePlayer.getDurationSec(), RAW_SEC);
});

const OTHER = { recording_id: 'two', raw_audio_url: '/raw', processed_audio_url: '/proc' };
/** The answer with these takes. */
const listOf = (...recordings: object[]): Response =>
  ({ ok: true, status: 200, json: async () => ({ success: true, data: { recordings } }) }) as unknown as Response;

test('a refresh leaves the open take loaded and playing while it is still there', async () => {
  const fetched: string[] = [];
  let takes = [OTHER, TAKE];
  globalThis.fetch = async (url) => {
    fetched.push(String(url));
    return String(url) === API_PATHS.recordings ? listOf(...takes) : okResponse(RAW_SEC);
  };
  await selectTake(TAKE);
  comparePlayer.togglePlay();
  fetched.length = 0;
  assert.equal(await refreshTakes(), true);
  assert.deepEqual([review.isPlaying, review.selectedTake?.recording_id, fetched], [true, 'one', [API_PATHS.recordings]]);
  assert.equal(await refreshTakes('two'), true);
  assert.deepEqual([review.isPlaying, review.selectedTake?.recording_id], [false, 'two'], 'a new recording opens');
  takes = [TAKE];
  await refreshTakes();
  assert.equal(review.selectedTake?.recording_id, 'one', 'a take that is gone does not stay open');
});

test('a take whose sound did not load is tried again by a refresh', async () => {
  globalThis.fetch = async () => ({ ok: false, status: 500 }) as Response;
  assert.equal(await selectTake(TAKE), false);
  globalThis.fetch = async (url) => (String(url) === API_PATHS.recordings ? listOf(TAKE) : okResponse(RAW_SEC));
  await refreshTakes();
  assert.equal(comparePlayer.getDurationSec(), RAW_SEC);
});

test('an older list that arrives late neither shows nor opens its takes', async () => {
  const lists: ((answer: Response) => void)[] = [];
  globalThis.fetch = async (url) => (
    String(url) === API_PATHS.recordings ? new Promise((done) => lists.push(done)) : okResponse(RAW_SEC)
  );
  const older = refreshTakes();
  const newer = refreshTakes('two');
  lists[1](listOf(OTHER, TAKE));
  assert.equal(await newer, true);
  lists[0](listOf(TAKE));
  assert.equal(await older, false);
  assert.deepEqual([review.takes.length, review.selectedTake?.recording_id, review.loadError], [2, 'two', false]);
});

test('an empty Compare says whether the list is still read, not reachable or really empty', async () => {
  globalThis.fetch = async () => ({ ok: false, status: 500, json: async () => ({ success: false }) }) as unknown as Response;
  assert.equal(missingTakeReason(), 'loading');
  await refreshTakes();
  assert.equal(missingTakeReason(), 'unreachable');
  globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({ success: true, data: { recordings: [] } }) }) as unknown as Response;
  await refreshTakes();
  assert.equal(missingTakeReason(), 'none');
});
