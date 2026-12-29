// The help texts of the settings of the peak limiter.
import type { ParamClarification } from '../clarifications.ts';

export const LIMITER_CLARIFICATIONS = {
  lim_ceiling: {
    title: 'Brickwall Ceiling',
    desc: 'The absolute maximum digital volume peak that will ever be output to the virtual device.',
    higher: '0.0 dBFS; maximum digital loudness, but risks inter-sample distortion in lossy encoders like Discord Opus.',
    lower: 'Leaves safety headroom (-1.0 dBFS) so unexpected screams or laugh bursts never clip downstream.',
    suggestions: 'Broadcast safety standard: -0.5 dBFS to -1.0 dBFS'
  },
  lim_release: {
    title: 'Limiter Release Time',
    desc: 'How quickly the limiter releases attenuation after an extreme peak occurs.',
    higher: 'Smooth recovery, prevents distortion on prolonged loud yells.',
    lower: 'Returns to normal conversation volume rapidly after a sudden clap or bump.',
    suggestions: 'Safe voice limit: 40 – 70 ms (Default: 50 ms)'
  },
  lim_reaction: {
    title: 'Scream Clamp Reaction Speed',
    desc: 'How quickly the brickwall limiter releases attenuation after clamping an extreme screaming spike.',
    higherTag: 'Smooth',
    higher: 'The voice comes back gently (75 ms); broadcast standard, avoids abrupt volume dips.',
    lowerTag: 'Fast',
    lower: 'Volume is back almost at once (35 ms); ideal for gaming with rapid shout bursts.',
    suggestions: 'Gaming / Screaming: Fast | Podcast / Dialogue: Smooth'
  },
  lim_lookahead: {
    title: 'Lookahead Buffer',
    desc: 'Pre-analyzes audio a few milliseconds ahead so the limiter can start clamping before a sharp peak strikes.',
    higher: 'Guarantees zero transient clip distortion, but introduces an extra 2–3 ms of headphone monitoring latency.',
    lower: 'Minimum possible latency (1.0 ms), but ultra-fast transients might graze the ceiling.',
    suggestions: 'Balanced: 1.5 ms (Default)'
  },
  lim_hold: {
    title: 'Peak Hold Time',
    desc: 'Minimum time the limiter keeps its maximum attenuation before it is allowed to recover.',
    higher: 'Longer hold (1.0 ms) keeps sustained screams firmly pinned under the ceiling with no ripple.',
    lower: 'Short hold (0.5 ms) recovers immediately after the peak, keeping quiet words loud and natural.',
    suggestions: 'Gaming / screams: 0.5 ms | Opus-Discord: 0.75 ms | Broadcast: 1.0 ms'
  },
  lim_true_peak: {
    title: 'True-Peak (4× Inter-Sample) Guard',
    desc: 'Measures the reconstructed analogue waveform via 4× oversampling instead of only the stored samples.',
    higherTag: 'On',
    higher: 'Catches peaks between samples so lossy encoders (Opus/AAC) and DACs never overload.',
    lowerTag: 'Off',
    lower: 'Only the samples are checked; a little less attenuation, but peaks between them can clip downstream.',
    suggestions: 'Always leave On for streaming/Discord (Default: True-Peak On)'
  },
  lim_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Charge-form release that slows down on sustained loud passages and speeds up on isolated peaks.',
    higherTag: 'On',
    higher: 'Prevents distortion on long yells and slow recovery after single claps.',
    lowerTag: 'Off',
    lower: 'The release slider is used as it is, for a fixed, predictable recovery.',
    suggestions: 'Leave On for live vocals (Default); turn Off only to replicate a fixed hardware limiter'
  }
} satisfies Record<string, ParamClarification>;
