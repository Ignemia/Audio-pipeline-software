// What the noise cancelling dialogs offer. The values are the saved codes, so the words can change. Earlier
// versions saved a whole display text, which is recognised by its `match` part.

/** One choice: its saved code, the part of an old saved text that names it, and its words. */
export interface AncChoice {
  value: string;
  match: string;
  label: string;
}

/** The reference microphones; Advanced words them shorter. */
export const ANC_REFERENCE_MICS: readonly (AncChoice & { shortLabel: string })[] = [
  { value: 'realtek', match: 'Realtek', label: 'Realtek Audio (Rear Desk Mic facing room)', shortLabel: 'Realtek Audio (Rear Desk Mic)' },
  { value: 'webcam', match: 'Webcam', label: 'HD Webcam Mic (Directed away from user)', shortLabel: 'HD Webcam Mic (Room Sensor)' },
  { value: 'headset', match: 'Headset', label: 'Headset Exterior Ambient Capsule (Ear-Cup)', shortLabel: 'Headset Exterior Ambient Capsule' },
  { value: 'secondary', match: 'Secondary', label: 'Secondary USB Condenser Mic (Room Reference)', shortLabel: 'Secondary USB Condenser Mic' },
];

/** Shown while no reference microphone is chosen. */
export const NO_REFERENCE_MIC_LABEL = 'No microphone chosen';

/** The frequency ranges the canceller can work in. */
export const ANC_FILTER_BANDS: readonly AncChoice[] = [
  { value: 'full', match: 'Full', label: 'Full Band (40 Hz – 8 kHz) — Complete Spectrum' },
  { value: 'low_mid', match: 'Low-Mid', label: 'Low-Mid (40 Hz – 2 kHz) — Continuous Fan & AC Drones' },
  { value: 'mid_high', match: 'Mid-High', label: 'Mid-High (500 Hz – 6 kHz) — Mechanical Keyboard Clatter' },
  { value: 'low_rumble', match: 'Low Rumble', label: 'Low Rumble (30 Hz – 800 Hz) — Traffic & Sub-bass' },
];

/** How long a filter the canceller can learn with. */
export const ANC_FILTER_ORDERS: readonly AncChoice[] = [
  { value: '64', match: '64 Taps', label: '64 Taps (Low Latency / 1.3 ms)' },
  { value: '128', match: '128 Taps', label: '128 Taps (Standard Balance / 2.6 ms)' },
  { value: '256', match: '256 Taps', label: '256 Taps (Deep Room Modeling / 5.3 ms)' },
];

/** The code of a saved value: the code itself or an old display text; empty when it names no choice. */
export function ancChoiceCode(choices: readonly AncChoice[], saved: string): string {
  return choices.find((choice) => saved === choice.value || saved.includes(choice.match))?.value ?? '';
}
