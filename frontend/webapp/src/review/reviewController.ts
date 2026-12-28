// Port of legacy review.js SideBySideReviewController: synchronized dual-track Web Audio playback
// with click-free A/B gain switching. Reactive `review` state drives the Vue templates.
import { reactive } from 'vue';
import type { RecordingTake, ReviewTrack } from '../types/review';
import { ReviewConstants } from './ReviewConstants.ts';
import { WaveformRenderer } from './WaveformRenderer.ts';

export const review = reactive({
  takes: [] as RecordingTake[],
  selectedTake: null as RecordingTake | null,
  activeTrack: ReviewConstants.TRACK_B,
  isPlaying: false,
  isLooping: false,
  positionSec: 0,
  durationSec: 0,
  loadError: false,
  volume: '1.0',
});

// Canvases registered by the track cards once mounted.
export const reviewCanvases: Record<ReviewTrack, HTMLCanvasElement | null> = { raw: null, proc: null };

let audioCtx: AudioContext | null = null;
let gainA: GainNode | null = null;
let gainB: GainNode | null = null;
let masterGain: GainNode | null = null;
let rawBuffer: AudioBuffer | null = null;
let procBuffer: AudioBuffer | null = null;
let rawSource: AudioBufferSourceNode | null = null;
let procSource: AudioBufferSourceNode | null = null;
let offsetSec = 0;
let startCtxTime = 0;
let rafId: number | null = null;
let releaseCount = 0; // a take that is still loading when Compare is left is dropped
let loadSerial = 0; // monotonic id invalidating stale take loads even for the same recording_id

function ensureAudioContext(): AudioContext {
  if (!audioCtx) {
    const w = window as unknown as { webkitAudioContext?: typeof AudioContext };
    const Ctor = window.AudioContext || w.webkitAudioContext;
    audioCtx = new Ctor();
    gainA = audioCtx.createGain();
    gainB = audioCtx.createGain();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = parseFloat(review.volume || '1.0');
    gainA.connect(masterGain);
    gainB.connect(masterGain);
    masterGain.connect(audioCtx.destination);
    applyTrackGains(true);
  }
  if (audioCtx.state === 'suspended') void audioCtx.resume();
  return audioCtx;
}

export function setVolume(value: string): void {
  review.volume = value;
  if (masterGain && audioCtx) masterGain.gain.setTargetAtTime(parseFloat(value), audioCtx.currentTime, 0.01);
}

export async function refreshTakes(preferredId: string | null = null): Promise<boolean> {
  const visit = releaseCount;
  try {
    const res = await fetch(ReviewConstants.API_RECORDINGS, { cache: 'no-store' });
    const json = await res.json();
    const list: RecordingTake[] = json && json.data && Array.isArray(json.data.recordings) ? json.data.recordings : [];
    review.takes = list;
    review.loadError = false;
    if (list.length === 0) {
      review.selectedTake = null;
      stopPlayback(true);
      clearLoadedAudio();
      return true;
    }
    const targetId = preferredId || (review.selectedTake && review.selectedTake.recording_id);
    const found = list.find((t) => t.recording_id === targetId) || list[0];
    if (visit !== releaseCount) return false;
    await selectTake(found);
    return true;
  } catch {
    review.loadError = true;
    return false;
  }
}

export async function deleteTake(recId: string): Promise<boolean> {
  try {
    const res = await fetch(`${ReviewConstants.API_RECORDINGS}/${encodeURIComponent(recId)}`, { method: 'DELETE' });
    if (res.ok) {
      if (review.selectedTake && review.selectedTake.recording_id === recId) {
        stopPlayback(true);
        clearLoadedAudio();
        review.selectedTake = null;
      }
      await refreshTakes();
    }
    return res.ok;
  } catch {
    return false;
  }
}

const isChosen = (take: RecordingTake): boolean => review.selectedTake?.recording_id === take.recording_id;

function clearLoadedAudio(): void {
  loadSerial += 1;
  rawBuffer = null;
  procBuffer = null;
  offsetSec = 0;
  updateTimeReadout();
  renderWaveforms();
}

export async function selectTake(take: RecordingTake): Promise<boolean> {
  stopPlayback(true);
  clearLoadedAudio();
  review.selectedTake = take;
  const serial = loadSerial;
  const visit = releaseCount;
  const ctx = ensureAudioContext();
  try {
    const [rawResp, procResp] = await Promise.all([
      fetch(String(take.raw_audio_url), { cache: 'no-store' }),
      fetch(String(take.processed_audio_url), { cache: 'no-store' }),
    ]);
    if (!rawResp.ok || !procResp.ok) {
      throw new Error(`Failed to fetch take audio (${rawResp.status}/${procResp.status})`);
    }
    const [rawArr, procArr] = await Promise.all([rawResp.arrayBuffer(), procResp.arrayBuffer()]);
    const [rawBuf, procBuf] = await Promise.all([ctx.decodeAudioData(rawArr), ctx.decodeAudioData(procArr)]);
    if (serial !== loadSerial || visit !== releaseCount || !isChosen(take)) return false;
    rawBuffer = rawBuf;
    procBuffer = procBuf;
    offsetSec = 0;
    updateTimeReadout();
    renderWaveforms();
    setActiveTrack(review.activeTrack);
    return true;
  } catch {
    if (serial !== loadSerial || visit !== releaseCount || !isChosen(take)) return false;
    rawBuffer = null;
    procBuffer = null;
    offsetSec = 0;
    updateTimeReadout();
    renderWaveforms();
    return false;
  }
}

export function getDurationSec(): number {
  if (!rawBuffer || !procBuffer) return 0;
  return Math.min(rawBuffer.duration, procBuffer.duration);
}

function getCurrentPositionSec(): number {
  const duration = getDurationSec();
  if (duration <= 0) return 0;
  if (!review.isPlaying || !audioCtx) return Math.min(offsetSec, duration);
  const pos = offsetSec + Math.max(0, audioCtx.currentTime - startCtxTime); // the sound starts a moment later
  if (review.isLooping) return pos % duration;
  return Math.min(pos, duration);
}

export function setActiveTrack(track: ReviewTrack): boolean {
  review.activeTrack = track;
  applyTrackGains(false);
  return true;
}

function applyTrackGains(immediate: boolean): boolean {
  if (!audioCtx || !gainA || !gainB) return false;
  const targetA = review.activeTrack === ReviewConstants.TRACK_A ? 1.0 : 0.0;
  const targetB = review.activeTrack === ReviewConstants.TRACK_B ? 1.0 : 0.0;
  const now = audioCtx.currentTime;
  if (immediate) {
    gainA.gain.setValueAtTime(targetA, now);
    gainB.gain.setValueAtTime(targetB, now);
  } else {
    gainA.gain.setTargetAtTime(targetA, now, ReviewConstants.SWITCH_RAMP_SEC);
    gainB.gain.setTargetAtTime(targetB, now, ReviewConstants.SWITCH_RAMP_SEC);
  }
  return true;
}

export function togglePlay(): boolean {
  if (review.isPlaying) {
    offsetSec = getCurrentPositionSec();
    stopPlayback(false);
  } else {
    startPlayback();
  }
  return review.isPlaying;
}

function startPlayback(): boolean {
  const duration = getDurationSec();
  if (!rawBuffer || !procBuffer || duration <= 0 || !gainA || !gainB) return false;
  const ctx = ensureAudioContext();
  teardownSources();
  if (offsetSec >= duration - 0.01) offsetSec = 0;
  const srcA = ctx.createBufferSource();
  const srcB = ctx.createBufferSource();
  srcA.buffer = rawBuffer;
  srcB.buffer = procBuffer;
  srcA.loop = review.isLooping;
  srcB.loop = review.isLooping;
  srcA.connect(gainA);
  srcB.connect(gainB);
  const startAt = ctx.currentTime + 0.015;
  srcA.start(startAt, offsetSec);
  srcB.start(startAt, offsetSec);
  srcA.onended = () => {
    if (rawSource === srcA && !review.isLooping) {
      review.isPlaying = false;
      offsetSec = 0;
      cancelRaf();
      updateTimeReadout();
      renderWaveforms();
    }
  };
  rawSource = srcA;
  procSource = srcB;
  startCtxTime = startAt;
  review.isPlaying = true;
  applyTrackGains(true);
  scheduleRaf();
  return true;
}

export function stopPlayback(resetToZero: boolean): boolean {
  teardownSources();
  review.isPlaying = false;
  if (resetToZero) offsetSec = 0;
  cancelRaf();
  updateTimeReadout();
  renderWaveforms();
  return true;
}

/** Leaving Compare: stop, free both decoded tracks and let the sound device rest until the next take. */
export function releaseAudio(): void {
  releaseCount += 1;
  stopPlayback(true);
  clearLoadedAudio();
  if (audioCtx && audioCtx.state === 'running') void audioCtx.suspend();
}

export function seekTo(targetSec: number): boolean {
  offsetSec = Math.max(0, Math.min(getDurationSec(), targetSec));
  if (review.isPlaying) startPlayback();
  else {
    updateTimeReadout();
    renderWaveforms();
  }
  return true;
}

export function toggleLoop(): boolean {
  review.isLooping = !review.isLooping;
  if (rawSource) rawSource.loop = review.isLooping;
  if (procSource) procSource.loop = review.isLooping;
  return review.isLooping;
}

function teardownSources(): void {
  for (const src of [rawSource, procSource]) {
    if (!src) continue;
    try {
      src.onended = null;
      src.stop();
      src.disconnect();
    } catch {
      // Source may already be stopped; legacy ignored this too.
    }
  }
  rawSource = null;
  procSource = null;
}

function scheduleRaf(): void {
  cancelRaf();
  const tick = (): void => {
    updateTimeReadout();
    renderWaveforms();
    if (review.isPlaying) rafId = requestAnimationFrame(tick);
  };
  rafId = requestAnimationFrame(tick);
}

function cancelRaf(): void {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function updateTimeReadout(): void {
  review.positionSec = getCurrentPositionSec();
  review.durationSec = getDurationSec();
}

export function renderWaveforms(): void {
  const dur = getDurationSec();
  const ratio = dur > 0 ? getCurrentPositionSec() / dur : 0;
  WaveformRenderer.draw(reviewCanvases.raw, rawBuffer, ratio, ReviewConstants.TRACKS.raw.color);
  WaveformRenderer.draw(reviewCanvases.proc, procBuffer, ratio, ReviewConstants.TRACKS.proc.color);
}

/** The keys of Compare; under an open dialog they belong to the dialog. */
export function onReviewKeydown(e: KeyboardEvent, isUnderDialog = false): void {
  if (isUnderDialog) return;
  if (e.ctrlKey || e.altKey || e.metaKey) return; // a shortcut of the browser
  const target = e.target as HTMLElement | null;
  if (target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return;
  if (e.code === 'Space') {
    e.preventDefault();
    togglePlay();
  } else if (e.key === 'a' || e.key === 'A') setActiveTrack(ReviewConstants.TRACK_A);
  else if (e.key === 'b' || e.key === 'B') setActiveTrack(ReviewConstants.TRACK_B);
  else if (e.key === 't' || e.key === 'T') {
    setActiveTrack(review.activeTrack === ReviewConstants.TRACK_A ? ReviewConstants.TRACK_B : ReviewConstants.TRACK_A);
  } else if (e.key === 'l' || e.key === 'L') toggleLoop();
}
