// Puts the ring buffer of the monitor (MonitorRingProcessor.js) into an audio context.
import {
  MONITOR_MIN_MAX_QUEUED_SAMPLES,
  MONITOR_MIN_QUEUED_SAMPLES,
  MONITOR_QUEUE_HEADROOM_SAMPLES,
  MONITOR_STARVED_FADE,
} from '../constants/audioConstants';
import processorCode from './MonitorRingProcessor.js?raw';

export const RING_PROCESSOR_NAME = 'monitor-ring-processor';

/** What the ring buffer is told at its start. */
export interface RingOptions {
  streamSampleRate: number;
  engineBufferSize: number;
  limits: { minQueued: number; minMaxQueued: number; headroom: number; starvedFade: number };
}

/** The options for a stream of this rate and an app with this block size. */
export function ringOptions(streamSampleRate: number, engineBufferSize: number): RingOptions {
  return {
    streamSampleRate,
    engineBufferSize,
    limits: {
      minQueued: MONITOR_MIN_QUEUED_SAMPLES,
      minMaxQueued: MONITOR_MIN_MAX_QUEUED_SAMPLES,
      headroom: MONITOR_QUEUE_HEADROOM_SAMPLES,
      starvedFade: MONITOR_STARVED_FADE,
    },
  };
}

/** The ring buffer, connected to the speakers of the context; null when the browser cannot run it. */
export async function openRingNode(ctx: AudioContext, options: RingOptions): Promise<AudioWorkletNode | null> {
  if (typeof ctx.audioWorklet?.addModule !== 'function') return null;
  const codeUrl = URL.createObjectURL(new Blob([processorCode], { type: 'application/javascript' }));
  try {
    await ctx.audioWorklet.addModule(codeUrl);
    const node = new AudioWorkletNode(ctx, RING_PROCESSOR_NAME, {
      numberOfInputs: 0,
      numberOfOutputs: 1,
      outputChannelCount: [1],
      processorOptions: options,
    });
    node.connect(ctx.destination);
    return node;
  } catch {
    return null;
  } finally {
    URL.revokeObjectURL(codeUrl);
  }
}
