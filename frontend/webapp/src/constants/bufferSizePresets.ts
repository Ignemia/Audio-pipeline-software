// Discrete power-of-two buffer size presets matching backend BufferSizePreset (src/audio/enums.py).
import { clampNumber } from '../../../shared/src/types/common.ts';

export interface BufferSizeOption {
  samples: number;
  latencyMs: string;
  tier: string;
  chooseWhen: string;
  avoidWhen: string;
}

/** The audio engine runs at 48 kHz. */
const SAMPLES_PER_MS = 48;

const BUFFER_SIZES: readonly Omit<BufferSizeOption, 'latencyMs'>[] = [
  {
    samples: 64,
    tier: 'Ultra Low',
    chooseWhen:
      'You have a very fast CPU, a minimal filter chain, and need the absolute tightest live monitoring latency.',
    avoidWhen:
      'Running full Python DSP chains (AEC, True-Peak limiter, compressor) — the 1.33 ms deadline easily overruns and causes static/crackles.',
  },
  {
    samples: 128,
    tier: 'Low Latency',
    chooseWhen:
      'You want snappy real-time response on a fast desktop CPU with plenty of single-thread headroom.',
    avoidWhen:
      'DSP load approaches or exceeds 2.67 ms on mid-range CPUs, which drops input packets and introduces buzz or chopped speech.',
  },
  {
    samples: 256,
    tier: 'Balanced',
    chooseWhen:
      'You want low latency with roughly double the CPU deadline while keeping live headphone monitoring tight.',
    avoidWhen:
      'Heavy chains (AEC + dereverb + True-Peak limiter) still spike over 5.33 ms under background load.',
  },
  {
    samples: 512,
    tier: 'Stable',
    chooseWhen:
      'Running the full Python DSP chain on typical desktops or laptops — aligns closely with Windows WASAPI 10 ms periods for clean, dropout-free audio.',
    avoidWhen:
      'You monitor your own voice live in closed-back headphones and are sensitive to ~11 ms of extra block delay.',
  },
  {
    samples: 1024,
    tier: 'High Stability',
    chooseWhen:
      'You want generous CPU headroom for full processing on older, power-saving, or multitasking systems during calls, streaming, or recording.',
    avoidWhen:
      'You rely on real-time self-monitoring (21 ms block delay starts feeling noticeably detached in headphones).',
  },
  {
    samples: 2048,
    tier: 'Heavy Load',
    chooseWhen:
      'Your PC is heavily loaded (gaming, encoding, compiling) or struggling to keep smaller buffers glitch-free.',
    avoidWhen:
      'Live self-monitoring or rapid meter/RTA feedback matters — 43 ms block delay feels echo-like in headphones.',
  },
  {
    samples: 4096,
    tier: 'Max Stability',
    chooseWhen:
      'Running on very slow hardware, VMs, or testing to rule out CPU starvation and buffer-overrun static completely.',
    avoidWhen:
      'In fast two-way voice calls or live monitoring — 85 ms of block latency creates noticeable conversational lag.',
  },
  {
    samples: 8192,
    tier: 'Extreme / Diagnostic',
    chooseWhen:
      'Recording non-interactive voiceovers under extreme CPU contention or diagnosing whether static comes from hardware vs. DSP overruns.',
    avoidWhen:
      'Using live calls, streaming with lip-sync, or live monitoring — 171 ms block latency causes obvious delay.',
  },
];

export const BUFFER_SIZE_OPTIONS: readonly BufferSizeOption[] = BUFFER_SIZES.map((size) => ({
  ...size,
  latencyMs: `${(size.samples / SAMPLES_PER_MS).toFixed(2)} ms`,
}));

export const DEFAULT_BUFFER_INDEX = 1; // 128 samples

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
