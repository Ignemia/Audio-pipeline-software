// Hardware-tier copy for the AI Denoise popup (legacy buildControlsHtml 'denoise' case).
// Rich text is kept as segments ({t: text, b: bold}) so templates never need v-html.
export type HwTier = 'high' | 'mid' | 'budget';
export interface Seg { t: string; b?: boolean }
export interface Opt { value: string; label: string }

export interface HwBanner { icon: string; tagClass: string; tagLabel: string; title: string; desc: Seg[] }

export const HW_BANNERS: Record<HwTier, HwBanner> = {
  high: {
    icon: '🚀', tagClass: 'ra-tag-high', tagLabel: 'Studio Performance · 8+ Cores',
    title: '🚀 High-Tier Rig Detected (CPU Headroom Available)',
    desc: [
      { t: 'Your system has abundant multi-core CPU headroom to run studio-grade neural filtering alongside 3D games with zero dropped frames. ' },
      { t: 'DeepFilterNet 48kHz', b: true },
      { t: ' is prioritized for maximum vocal clarity and natural acoustic timbre.' },
    ],
  },
  mid: {
    icon: '⚖️', tagClass: 'ra-tag-mid', tagLabel: 'Mainstream Specs · 6 Cores',
    title: '⚖️ Mid-Tier PC Detected (Balanced System)',
    desc: [
      { t: 'Your system can comfortably run ' },
      { t: 'DeepFilterNet', b: true },
      { t: ' for streaming or calls (~4% CPU), or switch to ' },
      { t: 'RNNoise (<1% CPU)', b: true },
      { t: ' during competitive high-FPS esports to preserve maximum gaming frame rates.' },
    ],
  },
  budget: {
    icon: '⚡', tagClass: 'ra-tag-budget', tagLabel: 'Efficiency Priority · Dual/Quad Core',
    title: '⚡ Budget PC / Laptop Detected (Conserve CPU)',
    desc: [
      { t: 'Heavy neural networks cause high CPU spikes, audio buffer underruns (crackling), and game micro-stutters on budget processors. ' },
      { t: 'RNNoise (<1% CPU)', b: true },
      { t: ' is strongly recommended for smooth gameplay and zero audio latency.' },
    ],
  },
};

export const MODEL_OPTIONS: Record<HwTier, Opt[]> = {
  high: [
    { value: 'DeepFilterNet', label: 'DeepFilterNet — Full 48kHz Studio Quality ★ RECOMMENDED FOR YOUR SYSTEM' },
    { value: 'RNNoise', label: 'RNNoise — Gaming Low-CPU (<1% CPU fallback)' },
    { value: 'Off', label: 'Off / Passthrough (Untouched Raw Audio)' },
  ],
  mid: [
    { value: 'DeepFilterNet', label: 'DeepFilterNet — Full 48kHz Studio Quality (Best for Streaming & Meetings)' },
    { value: 'RNNoise', label: 'RNNoise — Ultra-Low CPU (<1% CPU, Best for High-FPS Esports)' },
    { value: 'Off', label: 'Off / Passthrough' },
  ],
  budget: [
    { value: 'RNNoise', label: 'RNNoise — Gaming Low-CPU (<1% CPU) ★ RECOMMENDED FOR YOUR SYSTEM' },
    { value: 'DeepFilterNet', label: 'DeepFilterNet — Studio Quality ⚠️ High CPU Warning (May cause frame drops in games)' },
    { value: 'Off', label: 'Off / Passthrough' },
  ],
};

const HINTS: Record<string, Record<HwTier, Seg[]>> = {
  DeepFilterNet: {
    high: [{ t: '✨ ' }, { t: 'Studio Broadcast Active:', b: true }, { t: ' Full-spectrum 48kHz neural suppression removes fans, AC hum, and mechanical keyboard clicks without muffling speech timbre. CPU load is negligible on your high-tier rig (~2%).' }],
    mid: [{ t: '🎙️ ' }, { t: 'Studio Quality Active:', b: true }, { t: ' Full 48kHz suppression running at ~4% background CPU. If you play highly CPU-bound competitive games (Valorant, CS2), toggle to RNNoise to maximize FPS.' }],
    budget: [{ t: '⚠️ ' }, { t: 'High CPU Warning:', b: true }, { t: ' DeepFilterNet uses heavy convolutional neural layers (~12–15% CPU load on budget processors). This may cause audio crackles, robotic buffer dropouts, or game FPS drops on lower-spec hardware. Recommended for podcasts or quiet recording tasks only.' }],
  },
  RNNoise: {
    high: [{ t: '⚡ ' }, { t: 'Lightweight Fallback:', b: true }, { t: ' Fast recurrent neural network using negligible CPU (<0.5%). Note: audio is band-limited to 16kHz internally. DeepFilterNet is recommended for your rig for higher 48kHz clarity.' }],
    mid: [{ t: '🎮 ' }, { t: 'Esports Performance Active:', b: true }, { t: ' Consumes <1% CPU, guaranteeing zero impact on game framerates while eliminating mechanical keyboard clatter and fan noise.' }],
    budget: [{ t: '🛡️ ' }, { t: 'Optimal Efficiency Active:', b: true }, { t: ' Consumes <1% CPU with sub-millisecond inference time. Prevents audio buffer underruns, keeps CPU temperatures cool, and preserves 100% of CPU for game performance.' }],
  },
};
const BYPASS_HINT: Seg[] = [{ t: '🔇 ' }, { t: 'Bypassed:', b: true }, { t: ' No AI noise filtering applied. Clean acoustic environment assumed.' }];

export function engineHint(model: unknown, tier: HwTier): Seg[] {
  const byModel = typeof model === 'string' ? HINTS[model] : undefined;
  return byModel ? byModel[tier] : BYPASS_HINT;
}

export function precisionOptions(tier: HwTier): Opt[] {
  if (tier === 'high') {
    return [
      { value: 'float32', label: 'Float32 (Studio Uncompressed) ★ Recommended' },
      { value: 'int8', label: 'Int8 Quantized (40% Lower CPU)' },
    ];
  }
  if (tier === 'budget') {
    return [
      { value: 'int8', label: 'Int8 Quantized (40% Lower CPU) ★ Recommended for Budget' },
      { value: 'float32', label: 'Float32 (Studio Uncompressed — Higher CPU)' },
    ];
  }
  return [
    { value: 'float32', label: 'Float32 (Studio Uncompressed)' },
    { value: 'int8', label: 'Int8 Quantized (Lower CPU)' },
  ];
}

export function hopOptions(tier: HwTier): Opt[] {
  if (tier === 'budget') {
    return [
      { value: '20 ms (960 spl)', label: '20 ms (960 samples) — Power Saver ★ Recommended for Budget' },
      { value: '10 ms (480 spl)', label: '10 ms (480 samples) — Ultra Low Latency (Higher Interrupts)' },
    ];
  }
  return [
    { value: '10 ms (480 spl)', label: '10 ms (480 samples) — Ultra Low Latency ★ Recommended' },
    { value: '20 ms (960 spl)', label: '20 ms (960 samples) — Power Saver' },
  ];
}

export const SAMPLE_LENGTH_OPTIONS: Opt[] = [
  { value: '2 seconds', label: '2 Seconds (Quick Room Sample)' },
  { value: '5 seconds', label: '5 Seconds (Recommended Standard)' },
  { value: '10 seconds', label: '10 Seconds (Deep Room Calibration)' },
];

// Legacy matched hop/sample options with String.includes on the leading number; the last match wins.
export function includesMatchIndex(current: unknown, opts: Opt[]): number {
  let idx = -1;
  if (typeof current !== 'string') return idx;
  opts.forEach((o, i) => {
    const lead = o.value.split(' ')[0];
    if (current.includes(lead)) idx = i;
  });
  return idx;
}
