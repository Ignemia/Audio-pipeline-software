// The player of Compare on its own: every test has a new one, with a browser made of plain values.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { ReviewTrack } from '../src/types/review';
import { TakePlayer, type TakePlayerDeps } from '../src/review/TakePlayer.ts';

const TAKE = { recording_id: 'one', raw_audio_url: '/4', processed_audio_url: '/6' };
const nothing = (): void => {};

/** A source or gain that only notes how it is started. */
function fakeNode(starts: number[]): object {
  const gain = { value: 0, setValueAtTime: nothing, setTargetAtTime: nothing };
  return { gain, connect: nothing, disconnect: nothing, stop: nothing, start: (_when: number, offset: number) => starts.push(offset) };
}

/** A new player; a track is as many seconds long as its address says. */
function newPlayer(changes: Partial<TakePlayerDeps> = {}) {
  const starts: number[] = [];
  const drawn: [number, number, number][] = [];
  const clock = {
    state: 'running', currentTime: 0, destination: {},
    createGain: () => fakeNode(starts),
    createBufferSource: () => fakeNode(starts),
    decodeAudioData: async (file: ArrayBuffer) => ({ duration: file.byteLength }),
  };
  const view = { activeTrack: 'raw' as ReviewTrack, isPlaying: false, isLooping: false, positionSec: 0, durationSec: 0, volume: '1.0', soundProblem: '' };
  const player = new TakePlayer(view, {
    openContext: () => clock as unknown as AudioContext,
    readSound: async (url) => new Response(new Uint8Array(Number(url.slice(1)))),
    draw: (raw, processed, ratio) => drawn.push([raw?.duration ?? 0, processed?.duration ?? 0, ratio]),
    requestFrame: () => 1,
    cancelFrame: nothing,
    ...changes,
  });
  return { player, view, clock, starts, drawn };
}

test('each player keeps its own take, position and settings', async () => {
  const [one, two] = [newPlayer(), newPlayer()];
  assert.equal(one.player.wake(), true);
  assert.equal(await one.player.load(TAKE), true);
  one.player.seekTo(3);
  assert.equal(one.player.togglePlay(), true);
  assert.deepEqual(one.starts, [3, 3]);
  assert.deepEqual(one.drawn.at(-1), [4, 6, 0.75]);
  assert.deepEqual([two.view.durationSec, two.player.isHolding(TAKE), two.player.togglePlay()], [0, false, false]);
});

test('Play at the end starts from the beginning', async () => {
  const { player, starts } = newPlayer();
  player.wake();
  await player.load(TAKE);
  player.seekTo(4);
  player.togglePlay();
  assert.deepEqual(starts, [0, 0]);
});

test('a seek to the end stops a playing take there, unless it repeats', async () => {
  const { player, view, starts } = newPlayer();
  player.wake();
  await player.load(TAKE);
  player.togglePlay();
  player.seekTo(4);
  assert.deepEqual([view.isPlaying, view.positionSec, starts], [false, 4, [0, 0]]);
  player.togglePlay();
  player.toggleLoop();
  player.seekTo(4);
  assert.deepEqual([view.isPlaying, starts], [true, [0, 0, 0, 0, 0, 0]]);
});

test('a browser without sound loads nothing', async () => {
  const { player } = newPlayer({ openContext: () => null });
  assert.equal(player.wake(), false);
  assert.equal(await player.load(TAKE), false);
  assert.equal(player.isHolding(TAKE), false);
});

test('a take is held from the click on, and no longer once its sound is missing', async () => {
  let status = 404;
  const { player, view } = newPlayer({ readSound: async () => (status === 200 ? new Response(new Uint8Array(4)) : new Response(null, { status })) });
  player.wake();
  const loading = player.load(TAKE);
  assert.equal(player.isHolding(TAKE), true);
  assert.equal(await loading, false);
  assert.equal(player.isHolding(TAKE), false);
  assert.match(view.soundProblem, /could not be loaded/);
  status = 200;
  assert.equal(await player.load(TAKE), true);
  assert.equal(view.soundProblem, '');
});
