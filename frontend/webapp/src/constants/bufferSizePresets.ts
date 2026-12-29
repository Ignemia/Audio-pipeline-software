// Discrete power-of-two buffer size presets matching backend BufferSizePreset (src/audio/enums.py).
import { APP_SAMPLE_RATE, DEFAULT_BLOCK_SAMPLES } from './audioConstants.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';

export interface BufferSizeOption {
  samples: number;
  latencyMs: string;
  tier: string;
  chooseWhen: string;
  avoidWhen: string;
}

const BUFFER_SIZES: readonly Omit<BufferSizeOption, 'latencyMs'>[] = [
  {
    samples: 64,
    tier: 'Ultra Low',
    chooseWhen:
      'You want the shortest delay, have a very fast computer and use only a few filters.',
    avoidWhen:
      'Your voice crackles or drops out. Take a larger size.',
  },
  {
    samples: 128,
    tier: 'Default',
    chooseWhen:
      'Start here. You hear yourself with very little delay.',
    avoidWhen:
      'You hear crackling, buzzing or chopped words. Take a larger size.',
  },
  {
    samples: 256,
    tier: 'Balanced',
    chooseWhen:
      'The default crackles. The delay is still too short for most people to notice.',
    avoidWhen:
      'It still crackles, for example with echo cancelling while other programs are busy.',
  },
  {
    samples: 512,
    tier: 'Stable',
    chooseWhen:
      'Smaller sizes crackle, for example with many filters on a laptop.',
    avoidWhen:
      'You listen to yourself in headphones and the short delay bothers you.',
  },
  {
    samples: 1024,
    tier: 'High Stability',
    chooseWhen:
      'An older or power-saving computer, or many programs open during calls, streaming or recording.',
    avoidWhen:
      'You listen to yourself while you speak: your voice sounds detached.',
  },
  {
    samples: 2048,
    tier: 'Heavy Load',
    chooseWhen:
      'The computer is very busy (a game, video encoding) and smaller sizes crackle.',
    avoidWhen:
      'You listen to yourself or watch the meters: the delay sounds like an echo.',
  },
  {
    samples: 4096,
    tier: 'Max Stability',
    chooseWhen:
      'A very slow or virtual computer, or to find out whether crackling comes from too much load.',
    avoidWhen:
      'Calls or listening to yourself: the delay is easy to hear.',
  },
  {
    samples: 8192,
    tier: 'Troubleshooting',
    chooseWhen:
      'Recording a voice-over where nothing has to answer quickly, or as a last test for crackling.',
    avoidWhen:
      'Calls and live streams: picture and voice no longer match.',
  },
];

export const BUFFER_SIZE_OPTIONS: readonly BufferSizeOption[] = BUFFER_SIZES.map((size) => ({
  ...size,
  latencyMs: `${(size.samples * 1000 / APP_SAMPLE_RATE).toFixed(2)} ms`,
}));

export const DEFAULT_BUFFER_INDEX = BUFFER_SIZES.findIndex((size) => size.samples === DEFAULT_BLOCK_SAMPLES);

/** The place of a size on the slider; the nearest one for any other number. */
export function bufferSizeToIndex(value: string | number): number {
  const num = typeof value === 'number' ? value : parseInt(String(value), 10);
  if (!Number.isFinite(num)) return DEFAULT_BUFFER_INDEX;
  const exact = BUFFER_SIZE_OPTIONS.findIndex((opt) => opt.samples === num);
  if (exact >= 0) return exact;
  let nearestIdx = DEFAULT_BUFFER_INDEX;
  let nearestDiff = Number.POSITIVE_INFINITY;
  for (let i = 0; i < BUFFER_SIZE_OPTIONS.length; i++) {
    const diff = Math.abs(BUFFER_SIZE_OPTIONS[i].samples - num);
    if (diff < nearestDiff) {
      nearestDiff = diff;
      nearestIdx = i;
    }
  }
  return nearestIdx;
}

/** The size at a place of the slider. */
export function indexToBufferSize(index: number): string {
  const clamped = clampNumber(Math.round(index), 0, BUFFER_SIZE_OPTIONS.length - 1);
  return String(BUFFER_SIZE_OPTIONS[clamped].samples);
}

/** The listed option of a buffer size. */
export function bufferOptionFor(value: string | number): BufferSizeOption {
  return BUFFER_SIZE_OPTIONS[bufferSizeToIndex(value)];
}
