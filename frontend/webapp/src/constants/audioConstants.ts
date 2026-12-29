// Rates, block sizes and monitor queue limits of the sound in the browser.

/** The rate the app runs at; what the browser's players and old saved takes assume. */
export const APP_SAMPLE_RATE = 48000;
export const APP_SAMPLE_RATE_LABEL = `${APP_SAMPLE_RATE / 1000} kHz`;
/** A rate outside these limits is not one of a sound device. */
export const MIN_SAMPLE_RATE = 8000;
export const MAX_SAMPLE_RATE = 192000;
/** The block size the monitor assumes until it is told the one of the app. */
export const DEFAULT_BLOCK_SAMPLES = 128;
/** The monitor starts playing, and jumps back to, at least this many queued samples. */
export const MONITOR_MIN_QUEUED_SAMPLES = 768;
/** The monitor drops old sound above this many queued samples, or above two blocks and the headroom. */
export const MONITOR_MIN_MAX_QUEUED_SAMPLES = 1536;
export const MONITOR_QUEUE_HEADROOM_SAMPLES = 1024;
/** What is left of the last sample with every further one while the monitor has nothing to play. */
export const MONITOR_STARVED_FADE = 0.92;

/** The volume slider of the take playback; 1 is the take as recorded. */
export const PLAYBACK_VOLUME_SLIDER = { min: 0, max: 1.5, step: 0.02 } as const;

/** What a failed monitor says in a browser without Web Audio. */
export const NO_SOUND_TEXT = 'This browser cannot play sound';
