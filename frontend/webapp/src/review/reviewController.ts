// Synchronized dual-track Web Audio playback of two takes with click-free A/B gain
// switching. The reactive `review` state drives the Vue templates.
import { openAudioContext, resumeAudioContext } from '../audio/openAudioContext.ts';
import { API_PATHS } from '../constants/apiPaths.ts';
import { reactive } from 'vue';
import { clampNumber } from '../../../shared/src/types/common.ts';
import type { RecordingTake, ReviewTrack } from '../types/review';
import { apiCall, fetchData } from '../workstation/wsHttp.ts';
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
  isListed: false, // the app has answered with the list at least once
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
let heldId: string | null = null; // the take whose sound is loaded or on its way
let listSerial = 0; // the newest reading of the list; an older answer is dropped

/** The audio context of the page, made on first use and resumed; null when there is no sound. */
function ensureAudioContext(): AudioContext | null {
  if (!audioCtx) {
    audioCtx = openAudioContext();
    if (!audioCtx) return null;
    gainA = audioCtx.createGain();
    gainB = audioCtx.createGain();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = parseFloat(review.volume || '1.0');
    gainA.connect(masterGain);
    gainB.connect(masterGain);
    masterGain.connect(audioCtx.destination);
    applyTrackGains(true);
  }
  void resumeAudioContext(audioCtx);
  return audioCtx;
}

/** Set the listening volume. */
export function setVolume(value: string): void {
  review.volume = value;
  if (masterGain && audioCtx) masterGain.gain.setTargetAtTime(parseFloat(value), audioCtx.currentTime, 0.01);
}

/**
 * Read the list of takes; false when the server does not answer or the list is read again meanwhile.
 * With an empty list no take stays open.
 */
async function loadTakeList(): Promise<boolean> {
  const serial = ++listSerial;
  const data = await fetchData(API_PATHS.recordings);
  if (serial !== listSerial) return false;
  review.loadError = !data;
  if (!data) return false;
  review.isListed = true;
  review.takes = Array.isArray(data.recordings) ? (data.recordings as RecordingTake[]) : [];
  if (review.takes.length === 0) {
    review.selectedTake = null;
    stopPlayback(true);
    clearLoadedAudio();
  }
  return true;
}

/** Why no take is open: the list is still read, the app does not answer, or there is none. */
export function missingTakeReason(): 'loading' | 'unreachable' | 'none' {
  if (review.loadError) return 'unreachable';
  return review.isListed ? 'none' : 'loading';
}

/** Open the preferred take if it is in the list, else the open one, else the first. One that is held stays as it is. */
async function chooseTake(preferredId: string | null): Promise<boolean> {
  const targetId = preferredId || review.selectedTake?.recording_id;
  const found = review.takes.find((take) => take.recording_id === targetId) || review.takes[0];
  if (!found) return false;
  if (found.recording_id !== heldId) return selectTake(found);
  review.selectedTake = found;
  return true;
}

/** Read the list of takes and open one of them, the preferred one if it is there. */
export async function refreshTakes(preferredId: string | null = null): Promise<boolean> {
  const visit = releaseCount;
  try {
    if (!(await loadTakeList()) || visit !== releaseCount) return false;
    await chooseTake(preferredId);
    return true;
  } catch {
    review.loadError = true;
    return false;
  }
}

/** Delete a take and show the list without it; an open take that stays is not touched. */
export async function deleteTake(recId: string): Promise<boolean> {
  const visit = releaseCount;
  try {
    const res = await apiCall('DELETE', `${API_PATHS.recordings}/${encodeURIComponent(recId)}`);
    if (res.ok) {
      if (review.selectedTake && review.selectedTake.recording_id === recId) {
        stopPlayback(true);
        clearLoadedAudio();
        review.selectedTake = null;
      }
      const isListed = await loadTakeList();
      if (isListed && !review.selectedTake && visit === releaseCount) await chooseTake(null);
    }
    return res.ok;
  } catch {
    return false;
  }
}

/** Drop the loaded sound; a load that is still running no longer counts. */
function clearLoadedAudio(): void {
  loadSerial += 1;
  heldId = null;
  rawBuffer = null;
  procBuffer = null;
  offsetSec = 0;
  refreshView();
}

/** Select a take and load both of its tracks. */
export async function selectTake(take: RecordingTake): Promise<boolean> {
  stopPlayback(true);
  clearLoadedAudio();
  review.selectedTake = take;
  const serial = loadSerial; // leaving, deleting and choosing all raise it
  const ctx = ensureAudioContext();
  if (!ctx) {
    review.loadError = true;
    return false;
  }
  heldId = take.recording_id;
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
    if (serial !== loadSerial) return false;
    rawBuffer = rawBuf;
    procBuffer = procBuf;
    offsetSec = 0;
    refreshView();
    setActiveTrack(review.activeTrack);
    return true;
  } catch {
    if (serial === loadSerial) heldId = null; // the next refresh tries again
    return false; // nothing was taken over, and the old sound is already dropped
  }
}

/** Length of the shorter track; zero while nothing is loaded. */
export function getDurationSec(): number {
  if (!rawBuffer || !procBuffer) return 0;
  return Math.min(rawBuffer.duration, procBuffer.duration);
}

/** Where the playback is now, in seconds. */
function getCurrentPositionSec(): number {
  const duration = getDurationSec();
  if (duration <= 0) return 0;
  if (!review.isPlaying || !audioCtx) return Math.min(offsetSec, duration);
  const pos = offsetSec + Math.max(0, audioCtx.currentTime - startCtxTime); // the sound starts a moment later
  if (review.isLooping) return pos % duration;
  return Math.min(pos, duration);
}

/** Choose which of the two tracks is heard. */
export function setActiveTrack(track: ReviewTrack): boolean {
  review.activeTrack = track;
  applyTrackGains(false);
  return true;
}

/** Turn the heard track up and the other down, at once or with a short ramp. */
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

/** Play, or pause where the sound is. */
export function togglePlay(): boolean {
  if (review.isPlaying) {
    offsetSec = getCurrentPositionSec();
    stopPlayback(false);
  } else {
    startPlayback();
  }
  return review.isPlaying;
}

/** Start both tracks together at the kept position. */
function startPlayback(): boolean {
  const duration = getDurationSec();
  if (!rawBuffer || !procBuffer || duration <= 0 || !gainA || !gainB) return false;
  const ctx = ensureAudioContext();
  if (!ctx) return false;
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
      refreshView();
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

/** Stop both tracks, and go back to the start if asked. */
export function stopPlayback(resetToZero: boolean): boolean {
  teardownSources();
  review.isPlaying = false;
  if (resetToZero) offsetSec = 0;
  cancelRaf();
  refreshView();
  return true;
}

/** Leaving Compare: stop, free both decoded tracks and let the sound device rest until the next take. */
export function releaseAudio(): void {
  releaseCount += 1;
  stopPlayback(true);
  clearLoadedAudio();
  if (audioCtx && audioCtx.state === 'running') void audioCtx.suspend();
}

/** Jump to a position in seconds. */
export function seekTo(targetSec: number): boolean {
  offsetSec = clampNumber(targetSec, 0, getDurationSec());
  if (review.isPlaying) startPlayback();
  else refreshView();
  return true;
}

/** Switch repeating on or off. */
export function toggleLoop(): boolean {
  if (review.isPlaying && audioCtx) {
    // Count from here on, so that rounds already played are not taken for time past the end.
    offsetSec = getCurrentPositionSec();
    startCtxTime = Math.max(startCtxTime, audioCtx.currentTime);
  }
  review.isLooping = !review.isLooping;
  if (rawSource) rawSource.loop = review.isLooping;
  if (procSource) procSource.loop = review.isLooping;
  return review.isLooping;
}

/** Stop and drop the two sound sources. */
function teardownSources(): void {
  for (const src of [rawSource, procSource]) {
    if (!src) continue;
    try {
      src.onended = null;
      src.stop();
      src.disconnect();
    } catch {
      // Source may already be stopped.
    }
  }
  rawSource = null;
  procSource = null;
}

/** Draw the position on every frame while the sound plays. */
function scheduleRaf(): void {
  cancelRaf();
  /** Draw one frame and ask for the next. */
  const tick = (): void => {
    refreshView();
    if (review.isPlaying) rafId = requestAnimationFrame(tick);
  };
  rafId = requestAnimationFrame(tick);
}

/** Stop drawing frames. */
function cancelRaf(): void {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

/** Show the position and length, and draw the waveforms. */
function refreshView(): void {
  updateTimeReadout();
  renderWaveforms();
}

/** Take position and length over into the page. */
function updateTimeReadout(): void {
  review.positionSec = getCurrentPositionSec();
  review.durationSec = getDurationSec();
}

/** Draw both waveforms with the playback position. */
export function renderWaveforms(): void {
  const dur = getDurationSec();
  const ratio = dur > 0 ? getCurrentPositionSec() / dur : 0;
  WaveformRenderer.draw(reviewCanvases.raw, rawBuffer, ratio, ReviewConstants.TRACKS.raw.color);
  WaveformRenderer.draw(reviewCanvases.proc, procBuffer, ratio, ReviewConstants.TRACKS.proc.color);
}

/** The keys of Compare. */
export function onReviewKeydown(e: KeyboardEvent): void {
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
