// How often the webapp asks the server again, in milliseconds.
export const DENOISE_POLL_MS = 2000;
export const OUTPUT_ROUTING_POLL_MS = 2000;
export const MODEL_POLL_MS = 1000;
export const HOOK_POLL_MS = 3000;
export const TELEMETRY_POLL_MS = 160;
export const DSP_HEALTH_POLL_MS = 5000;
/** How old the newest telemetry may be before the page shows dashes: a dozen poll intervals. */
export const TELEMETRY_STALE_MS = TELEMETRY_POLL_MS * 12;
/** How often the page looks at the age. */
export const TELEMETRY_AGE_CHECK_MS = 500;
/** How often the recording time on the button is written. */
export const REC_TIMER_MS = 250;
