// The help texts of the settings of the high-pass filter.
import type { ParamClarification } from '../clarifications.ts';

export const HPF_CLARIFICATIONS = {
  hpf_cutoff: {
    title: 'Cutoff Frequency',
    desc: 'Eliminates sub-audible low rumble, mechanical desk bumps, and plosive wind ("P", "B" pops) below this frequency.',
    higher: 'Thins out the low-end; helps boomy microphones, but values above 120 Hz will make male voices sound tinny.',
    lower: 'Preserves full chest resonance and warm bass, but allows desk vibrations and AC hum through.',
    suggestions: 'Male voices: 70 – 85 Hz | Female voices: 80 – 100 Hz | Desk boom: 90 Hz'
  },
  hpf_slope: {
    title: 'Filter Slope Order',
    desc: 'How steep the low-cut frequency roll-off curve is.',
    higher: '24 dB/oct (4th order); brickwall steep attenuation for heavy desk vibrations or cheap boom arms.',
    lower: '6 dB/oct (1st order) is the gentlest; 12 dB/oct (2nd order) is a smooth, natural low-end taper.',
    suggestions: 'Close microphone voice: 18 dB/oct (Default)'
  },
  hpf_q: {
    title: 'Resonance / Q-Factor',
    desc: 'Damping behavior at the cutoff point. Butterworth response is Q=0.707 (maximally flat passband).',
    higher: 'Adds a resonant bass bump right above the cutoff frequency, giving an artificial bass punch.',
    lower: 'Gentler, more gradual roll-off without any resonance peak.',
    suggestions: 'Butterworth neutral: 0.707 (Default)'
  }
} satisfies Record<string, ParamClarification>;
