// How often the webapp asks the server again and how long it waits for an answer, in milliseconds.
/** For a read; it may wait behind a change of the device. */
export const READ_TIMEOUT_MS = 15_000;
/** For a change; Windows can take over ten seconds to open a wireless speaker. */
export const CHANGE_TIMEOUT_MS = 30_000;
export const DENOISE_POLL_MS = 2000;
/** The app may still look at the computer, and a new measurement can change a hint. */
export const HARDWARE_POLL_MS = 3000;
export const OUTPUT_ROUTING_POLL_MS = 2000;
export const MODEL_POLL_MS = 1000;
export const HOOK_POLL_MS = 3000;
export const TELEMETRY_POLL_MS = 160;
export const DSP_HEALTH_POLL_MS = 5000;
/** How soon a page that could not read the app's settings at its start tries again. */
export const START_RETRY_MS = 3000;
/** How old the newest telemetry may be before the page shows dashes: a dozen poll intervals. */
export const TELEMETRY_STALE_MS = TELEMETRY_POLL_MS * 12;
/** How often the page looks at the age. */
export const TELEMETRY_AGE_CHECK_MS = 500;
/** How often the recording time on the button is written. */
export const REC_TIMER_MS = 250;
/** How long a slider has to rest before its value is heard. */
export const PREVIEW_DEBOUNCE_MS = 50;
/** The least time between two values of an equalizer drag. */
export const EQ_DRAG_INTERVAL_MS = 40;
/** The spectrum must be empty this long before the plot says so: pauses between words are normal. */
export const SPECTRUM_QUIET_MS = 2000;
/** The browser needs the address of a downloaded file for a moment after the click. */
export const DOWNLOAD_REVOCATION_MS = 1000;
/** After this many failures of the telemetry stream in a row the page asks by itself instead. */
export const STREAM_ERROR_LIMIT = 3;
/** How soon the telemetry stream is tried again after that. */
export const STREAM_RETRY_MS = 10_000;
/** How soon a refused spectrum stream is tried again. */
export const SPECTRUM_RETRY_MS = 5000;
/** Without a picture for this long the spectrum starts to fall. */
export const SPECTRUM_STALE_MS = 500;
// It then goes on as the app would: the app's picture rate and fall speed.
export const SPECTRUM_RATE_HZ = 30;
export const SPECTRUM_FALL_DB_PER_S = 35;
export const SPECTRUM_FALL_STEP_MS = Math.round(1000 / SPECTRUM_RATE_HZ);
export const SPECTRUM_FALL_STEP_DB = SPECTRUM_FALL_DB_PER_S / SPECTRUM_RATE_HZ;
