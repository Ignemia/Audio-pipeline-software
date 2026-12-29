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
