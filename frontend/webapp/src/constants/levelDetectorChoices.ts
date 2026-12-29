// The level detector of the noise gate and the compressor. LevelDetectMode in
// src/dsp_math/enums.py is the source.
import type { DetectMode } from '../types/nodeChoices.ts';

export const DETECT_MODE_RMS: DetectMode = 'RMS';
export const DETECT_MODE_PEAK: DetectMode = 'Peak';

/** The choices of "Level Detector Mode" in both dialogs. */
export const DETECT_MODE_CHOICES: { value: DetectMode; label: string }[] = [
  { value: DETECT_MODE_RMS, label: 'RMS Envelope (Vocal Smooth)' },
  { value: DETECT_MODE_PEAK, label: 'Peak Detector (Transient Fast)' },
];
