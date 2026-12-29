// The choice buttons of the Basic views: the value a button sets and the text on it.

export interface BasicChoice {
  value: number;
  label: string;
}

/** Noise gate, "Level when closed": the floor in dB. */
export const GATE_FLOOR_CHOICES: readonly BasicChoice[] = [
  { value: -18, label: 'Natural Broadcast (-18 dB)' },
  { value: -40, label: 'Clean Room (-40 dB)' },
  { value: -80, label: 'Hard Mute (-80 dB)' },
];

/** High-pass: the cutoff in Hz. */
export const HPF_CUTOFF_CHOICES: readonly BasicChoice[] = [
  { value: 65, label: 'Gentle (65 Hz)' },
  { value: 85, label: 'Standard (85 Hz)' },
  { value: 110, label: 'Heavy Bump Cut (110 Hz)' },
];

/** Compressor: the target output volume in dB. */
export const COMP_TARGET_VOL_CHOICES: readonly BasicChoice[] = [
  { value: -6, label: 'Soft (-6 dB)' },
  { value: 0, label: 'Discord / Stream (0 dB)' },
  { value: 3, label: 'YouTube Loud (+3 dB)' },
  { value: 6, label: 'Max Broadcast (+6 dB)' },
];
