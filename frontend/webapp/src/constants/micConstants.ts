// The warning about microphones that only offer telephone sample rates.
export const LOW_QUALITY_MIC_HINT =
  'This microphone only delivers telephone quality. Bluetooth headsets do that during calls. A wired or USB microphone, or the one of your webcam, sounds much better.';
export const LOW_QUALITY_MAX_HZ = 24000;

/** Stands between a name and its sound system in a value of the microphone list; no name holds it. */
export const MIC_SYSTEM_SEPARATOR = '\u001f';

/** The sound system of the microphone before one is saved, as in the app. */
export const DEFAULT_MIC_SYSTEM = 'Windows WASAPI';

/** What the app calls a sound system it does not know; it tells the user nothing. */
export const UNKNOWN_MIC_SYSTEM = 'Other';
