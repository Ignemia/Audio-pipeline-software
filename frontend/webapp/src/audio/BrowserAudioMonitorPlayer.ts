// Live monitor playback in the browser: the stream of the app goes into an AudioWorklet ring buffer,
// or into buffers that are played one after the other when the browser has no AudioWorklet.
import { API_PATHS } from '../constants/apiPaths';
import { APP_SAMPLE_RATE, DEFAULT_BLOCK_SAMPLES, MIN_SAMPLE_RATE, NO_SOUND_TEXT } from '../constants/audioConstants';
import { openRingNode, ringOptions } from './monitorRingNode';
import { MonitorSinkRouter, type SinkFallbackHandler } from './MonitorSinkRouter';
import { MonitorStreamReader } from './MonitorStreamReader';
import { openAudioContext, resumeAudioContext } from './openAudioContext';

/** Told why the monitor stream ended on its own. */
type StreamEndedHandler = (reason: string) => void;

/** Open a context at this rate; a device that refuses it gets one with its own. */
function openMonitorContext(sampleRate: number): AudioContext | null {
  for (const options of [{ sampleRate, latencyHint: 'interactive' }, { latencyHint: 'interactive' }] as AudioContextOptions[]) {
    try {
      return openAudioContext(options);
    } catch {
      /* the next options ask for less */
    }
  }
  return openAudioContext();
}

/** Plays the live monitor stream of the app in this page. */
export class BrowserAudioMonitorPlayer {
  static JITTER_CUSHION_SEC = 0.045;
  static MAX_LAG_SEC = 0.16;

  private readonly sinks = new MonitorSinkRouter();
  private audioCtx: AudioContext | null = null;
  private ringNode: AudioWorkletNode | null = null;
  private stream: MonitorStreamReader | null = null;
  private nextPlayTime = 0;
  private streamSampleRate = APP_SAMPLE_RATE;
  private engineBufferSize = DEFAULT_BLOCK_SAMPLES;

  /** Take the block size of the app; false for a number that cannot be one. */
  public setEngineBufferSize(samples: number): boolean {
    if (!Number.isFinite(samples) || samples <= 0) return false;
    this.engineBufferSize = Math.round(samples);
    this.ringNode?.port.postMessage({ type: 'bufferSize', bufferSize: this.engineBufferSize });
    return true;
  }

  /** True between start and stop, or until the stream ends. */
  public isPlaying(): boolean {
    return this.stream?.isReading() ?? false;
  }

  /** The id of the output in use; empty for the default. */
  public getOutputDevice(): string {
    return this.sinks.getAppliedId();
  }

  /** Set who is told when the chosen output cannot be opened. */
  public setSinkFallbackHandler(handler: SinkFallbackHandler | null): boolean {
    this.sinks.setFallbackHandler(handler);
    return true;
  }

  /** Choose the output to play on. */
  public async setOutputDevice(sinkId: string): Promise<boolean> {
    return this.sinks.choose(sinkId);
  }

  /** Make and resume the audio context and its worklet; needs a click. False without sound. */
  public async prepareAudioContext(preferredRate: number = APP_SAMPLE_RATE): Promise<boolean> {
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      this.audioCtx = openMonitorContext(preferredRate >= MIN_SAMPLE_RATE ? preferredRate : APP_SAMPLE_RATE);
      if (!this.audioCtx) return false;
      this.ringNode = null;
      await this.sinks.attach(this.audioCtx);
    }
    await resumeAudioContext(this.audioCtx);
    this.ringNode ??= await openRingNode(this.audioCtx, ringOptions(this.streamSampleRate, this.engineBufferSize));
    return true;
  }

  /** Play the stream from this address. */
  public async start(streamUrl: string = API_PATHS.monitorStream, onStreamEnded: StreamEndedHandler | null = null): Promise<boolean> {
    this.stream?.stop();
    if (!(await this.prepareAudioContext(this.streamSampleRate))) throw new Error(NO_SOUND_TEXT);
    this.nextPlayTime = (this.audioCtx?.currentTime ?? 0) + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    this.ringNode?.port.postMessage({ type: 'reset' });
    this.stream = new MonitorStreamReader({
      onRate: (sampleRate) => this.takeStreamRate(sampleRate),
      onSamples: (samples) => this.play(samples),
      onEnded: (reason) => onStreamEnded?.(reason),
    });
    void this.stream.read(streamUrl);
    return true;
  }

  /** Stop playing and close the audio context. */
  public async stop(): Promise<boolean> {
    this.stream?.stop();
    this.stream = null;
    this.ringNode?.port.postMessage({ type: 'reset' });
    this.ringNode?.disconnect();
    this.ringNode = null;
    this.sinks.detach();
    const ctx = this.audioCtx;
    this.audioCtx = null;
    this.nextPlayTime = 0;
    try {
      await ctx?.close();
    } catch {
      /* it is closed already */
    }
    return true;
  }

  /** The stream tells its rate before its first sample. */
  private takeStreamRate(sampleRate: number): void {
    this.streamSampleRate = sampleRate;
    this.ringNode?.port.postMessage({ type: 'rate', sampleRate });
  }

  /** Play one block of samples, through the worklet or as a buffer of its own. */
  private play(samples: Float32Array): void {
    if (this.ringNode) this.ringNode.port.postMessage(samples, [samples.buffer]);
    else if (this.audioCtx) this.playAsBuffer(this.audioCtx, samples);
  }

  /** Play one block as a buffer that starts where the one before ends. */
  private playAsBuffer(ctx: AudioContext, samples: Float32Array): void {
    const buffer = ctx.createBuffer(1, samples.length, this.streamSampleRate);
    buffer.getChannelData(0).set(samples);
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);
    const now = ctx.currentTime;
    const maxLagSec = Math.max(BrowserAudioMonitorPlayer.MAX_LAG_SEC, (this.engineBufferSize / this.streamSampleRate) * 3);
    if (this.nextPlayTime < now || this.nextPlayTime - now > maxLagSec) {
      this.nextPlayTime = now + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    }
    source.start(this.nextPlayTime);
    this.nextPlayTime += buffer.duration;
  }
}
