// Compare gives its sound device back when it is left, and leaves the keys to an open dialog.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ReviewConstants as RC } from '../src/review/ReviewConstants.ts';
import { getDurationSec, onReviewKeydown, releaseAudio, review, selectTake } from '../src/review/reviewController.ts';

const calls: string[] = [];

/** Just enough of the browser's audio for loading a take. */
class FakeAudioContext {
  state = 'running';
  currentTime = 0;
  destination = {};
  createGain(): object {
    const gain = { value: 0, setValueAtTime: () => {}, setTargetAtTime: () => {} };
    return { gain, connect: () => {} };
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

Object.assign(globalThis, {
  window: { AudioContext: FakeAudioContext },
  fetch: async () => ({ arrayBuffer: async () => new ArrayBuffer(0) }),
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
  const answerOf = (bytes: number): Response => ({ arrayBuffer: async () => new ArrayBuffer(bytes) }) as Response;
  globalThis.fetch = async (url) => {
    if (!String(url).startsWith('/slow')) return answerOf(3);
    return new Promise((done) => held.push(() => done(answerOf(7))));
  };
  const first = selectTake({ recording_id: 'a', raw_audio_url: '/slow-raw', processed_audio_url: '/slow-proc' });
  await selectTake({ recording_id: 'b', raw_audio_url: '/raw', processed_audio_url: '/proc' });
  for (const answer of held) answer();
  assert.equal(await first, false);
  assert.equal(getDurationSec(), 3);
  globalThis.fetch = quick;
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
