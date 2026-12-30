// Synchronized dual-track playback of one take with click-free A/B gain switching.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { resumeAudioContext } from '../audio/openAudioContext.ts';
import type { RecordingTake, ReviewTrack } from '../types/review';
import { ReviewConstants, SOUND_NOT_LOADED } from './ReviewConstants.ts';

const START_DELAY_SEC = 0.015; // both tracks are started this far ahead, so that they start together
const END_TOLERANCE_SEC = 0.01; // this close to the end, Play starts from the beginning
const VOLUME_RAMP_SEC = 0.01;

/** What the page shows of the playback; the player keeps it up to date. */
export interface TakePlayerView {
  activeTrack: ReviewTrack;
  isPlaying: boolean;
  isLooping: boolean;
  positionSec: number;
  durationSec: number;
  volume: string;
  /** Why the take makes no sound; empty while nothing is wrong. */
  soundProblem: string;
}

/** What the player needs from the browser, so that a test can replace it. */
export interface TakePlayerDeps {
  openContext: () => AudioContext | null;
  readSound: (url: string) => Promise<Response>;
  draw: (raw: AudioBuffer | null, processed: AudioBuffer | null, ratio: number) => void;
  requestFrame: (run: () => void) => number;
  cancelFrame: (id: number) => void;
}

/** The sound device and the way both tracks take to it. */
interface SoundGraph {
  ctx: AudioContext;
  gainA: GainNode;
  gainB: GainNode;
  master: GainNode;
}

/** The two decoded tracks of a take. */
interface TrackPair<T> {
  raw: T;
  processed: T;
}

/** Plays the raw and the processed track of a take together and lets one of them be heard. */
export class TakePlayer {
  private readonly view: TakePlayerView;
  private readonly deps: TakePlayerDeps;
  private graph: SoundGraph | null = null;
  private buffers: TrackPair<AudioBuffer> | null = null;
  private sources: TrackPair<AudioBufferSourceNode> | null = null;
  private heldId: string | null = null; // the take whose sound is loaded or on its way
  private loadSerial = 0; // a load that is no longer the newest is dropped, even for the same take
  private offsetSec = 0;
  private startCtxTime = 0;
  private frameId: number | null = null;

  /** The view is the page's; the browser's parts come from outside, so that tests can replace them. */
  public constructor(view: TakePlayerView, deps: TakePlayerDeps) {
    this.view = view;
    this.deps = deps;
  }

  /** Open the sound device on first use and wake it; false when there is no sound. */
  public wake(): boolean {
    this.graph ??= this.buildGraph();
    if (!this.graph) return false;
    void resumeAudioContext(this.graph.ctx);
    return true;
  }

  /** True while the sound of this take is loaded or on its way. */
  public isHolding(take: RecordingTake): boolean {
    return this.heldId === take.recording_id;
  }

  /** Load both tracks of a take; false when that fails or something else was wanted meanwhile. */
  public async load(take: RecordingTake): Promise<boolean> {
    this.unload();
    const ctx = this.graph?.ctx;
    if (!ctx) return false;
    const serial = this.loadSerial; // leaving, deleting and choosing all raise it
    this.heldId = take.recording_id;
    try {
      const [raw, processed] = await this.readTracks(ctx, take);
      if (serial !== this.loadSerial) return false;
      this.buffers = { raw, processed };
      this.refreshView();
      this.applyTrackGains(false);
      return true;
    } catch {
      if (serial === this.loadSerial) {
        this.heldId = null; // the next refresh tries again
        this.view.soundProblem = SOUND_NOT_LOADED;
      }
      return false; // nothing was taken over, and the old sound is already dropped
    }
  }

  /** Stop and drop the loaded sound; a load that is still running no longer counts. */
  public unload(): void {
    this.loadSerial += 1;
    this.heldId = null;
    this.buffers = null;
    this.view.soundProblem = '';
    this.stop(true);
  }

  /** Free both decoded tracks and let the sound device rest until the next take. */
  public release(): void {
    this.unload();
    if (this.graph?.ctx.state === 'running') void this.graph.ctx.suspend();
  }

  /** Length of the shorter track; zero while nothing is loaded. */
  public getDurationSec(): number {
    return this.buffers ? Math.min(this.buffers.raw.duration, this.buffers.processed.duration) : 0;
  }

  /** Set the listening volume. */
  public setVolume(value: string): void {
    this.view.volume = value;
    if (this.graph) this.graph.master.gain.setTargetAtTime(parseFloat(value), this.graph.ctx.currentTime, VOLUME_RAMP_SEC);
  }

  /** Choose which of the two tracks is heard. */
  public setActiveTrack(track: ReviewTrack): void {
    this.view.activeTrack = track;
    this.applyTrackGains(false);
  }

  /** Play, or pause where the sound is; true when it plays now. */
  public togglePlay(): boolean {
    if (this.view.isPlaying) {
      this.offsetSec = this.getPositionSec();
      this.stop(false);
    } else {
      this.start();
    }
    return this.view.isPlaying;
  }

  /** Stop both tracks, and go back to the start if asked. */
  public stop(resetToZero: boolean): void {
    this.dropSources();
    this.view.isPlaying = false;
    if (resetToZero) this.offsetSec = 0;
    this.cancelFrame();
    this.refreshView();
  }

  /** Jump to a position in seconds; at the end the playback stops there, unless it repeats. */
  public seekTo(targetSec: number): void {
    this.offsetSec = clampNumber(targetSec, 0, this.getDurationSec());
    if (!this.view.isPlaying) this.refreshView();
    else if (this.isAtEnd() && !this.view.isLooping) this.stop(false);
    else this.start();
  }

  /** Switch repeating on or off; true when it is on now. */
  public toggleLoop(): boolean {
    if (this.view.isPlaying && this.graph) {
      // Count from here on, so that rounds already played are not taken for time past the end.
      this.offsetSec = this.getPositionSec();
      this.startCtxTime = Math.max(this.startCtxTime, this.graph.ctx.currentTime);
    }
    this.view.isLooping = !this.view.isLooping;
    if (this.sources) for (const source of Object.values(this.sources)) source.loop = this.view.isLooping;
    return this.view.isLooping;
  }

  /** Draw both waveforms with the playback position. */
  public drawWaveforms(): void {
    const duration = this.getDurationSec();
    const ratio = duration > 0 ? this.getPositionSec() / duration : 0;
    this.deps.draw(this.buffers?.raw ?? null, this.buffers?.processed ?? null, ratio);
  }

  /** Open the sound device with one gain for each track and one for both. */
  private buildGraph(): SoundGraph | null {
    const ctx = this.deps.openContext();
    if (!ctx) return null;
    const graph = { ctx, gainA: ctx.createGain(), gainB: ctx.createGain(), master: ctx.createGain() };
    graph.master.gain.value = parseFloat(this.view.volume || '1.0');
    graph.gainA.connect(graph.master);
    graph.gainB.connect(graph.master);
    graph.master.connect(ctx.destination);
    return graph;
  }

  /** Read and decode the raw and the processed track. */
  private async readTracks(ctx: AudioContext, take: RecordingTake): Promise<AudioBuffer[]> {
    const urls = [String(take.raw_audio_url), String(take.processed_audio_url)];
    const answers = await Promise.all(urls.map((url) => this.deps.readSound(url)));
    if (answers.some((answer) => !answer.ok)) {
      throw new Error(`Failed to fetch take audio (${answers.map((answer) => answer.status).join('/')})`);
    }
    const files = await Promise.all(answers.map((answer) => answer.arrayBuffer()));
    return Promise.all(files.map((file) => ctx.decodeAudioData(file)));
  }

  /** Where the playback is now, in seconds. */
  private getPositionSec(): number {
    const duration = this.getDurationSec();
    if (duration <= 0) return 0;
    if (!this.view.isPlaying || !this.graph) return Math.min(this.offsetSec, duration);
    const elapsed = Math.max(0, this.graph.ctx.currentTime - this.startCtxTime); // the sound starts a moment later
    const position = this.offsetSec + elapsed;
    return this.view.isLooping ? position % duration : Math.min(position, duration);
  }

  /** True when the kept position is the end of the take. */
  private isAtEnd(): boolean {
    return this.offsetSec >= this.getDurationSec() - END_TOLERANCE_SEC;
  }

  /** Turn the heard track up and the other down, at once or with a short ramp. */
  private applyTrackGains(immediate: boolean): void {
    if (!this.graph) return;
    const { ctx, gainA, gainB } = this.graph;
    const isRaw = this.view.activeTrack === ReviewConstants.TRACK_A;
    for (const [{ gain }, level] of [[gainA, isRaw ? 1 : 0], [gainB, isRaw ? 0 : 1]] as [GainNode, number][]) {
      if (immediate) gain.setValueAtTime(level, ctx.currentTime);
      else gain.setTargetAtTime(level, ctx.currentTime, ReviewConstants.SWITCH_RAMP_SEC);
    }
  }

  /** Start both tracks together at the kept position. */
  private start(): void {
    const duration = this.getDurationSec();
    if (!this.buffers || duration <= 0 || !this.wake() || !this.graph) return;
    const { ctx, gainA, gainB } = this.graph;
    this.dropSources();
    if (this.isAtEnd()) this.offsetSec = 0;
    const startAt = ctx.currentTime + START_DELAY_SEC;
    const raw = this.startSource(ctx, this.buffers.raw, gainA, startAt);
    const processed = this.startSource(ctx, this.buffers.processed, gainB, startAt);
    raw.onended = () => {
      if (this.sources?.raw === raw && !this.view.isLooping) this.stop(true);
    };
    this.sources = { raw, processed };
    this.startCtxTime = startAt;
    this.view.isPlaying = true;
    this.applyTrackGains(true);
    this.scheduleFrame();
  }

  /** Play one track into its gain from the kept position. */
  private startSource(ctx: AudioContext, buffer: AudioBuffer, gain: GainNode, startAt: number): AudioBufferSourceNode {
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = this.view.isLooping;
    source.connect(gain);
    source.start(startAt, this.offsetSec);
    return source;
  }

  /** Stop and drop the two sound sources. */
  private dropSources(): void {
    for (const source of Object.values(this.sources ?? {})) {
      try {
        source.onended = null;
        source.stop();
        source.disconnect();
      } catch {
        // Source may already be stopped.
      }
    }
    this.sources = null;
  }

  /** Draw the position on every frame while the sound plays. */
  private scheduleFrame(): void {
    this.cancelFrame();
    /** Draw one frame and ask for the next. */
    const tick = (): void => {
      this.refreshView();
      if (this.view.isPlaying) this.frameId = this.deps.requestFrame(tick);
    };
    this.frameId = this.deps.requestFrame(tick);
  }

  /** Stop drawing frames. */
  private cancelFrame(): void {
    if (this.frameId !== null) this.deps.cancelFrame(this.frameId);
    this.frameId = null;
  }

  /** Show the position and length, and draw the waveforms. */
  private refreshView(): void {
    this.view.positionSec = this.getPositionSec();
    this.view.durationSec = this.getDurationSec();
    this.drawWaveforms();
  }
}
