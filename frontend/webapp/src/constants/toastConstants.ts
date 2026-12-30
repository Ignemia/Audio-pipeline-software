// How long a toast stays, in milliseconds.
export const TOAST_BRIEF_MS = 2800; // a confirmation of what the user just did
export const TOAST_NORMAL_MS = 4200;
export const TOAST_LONG_MS = 5200; // errors that need reading
export const TOAST_NOTICE_MS = 15000; // shown once, must not be missed
export const TOAST_WARNINGS_MAX = 3; // of several warnings at once a toast shows these and counts the rest
export const TOAST_DEFAULT_MS = 3600; // a message without a time of its own
export const TOAST_MIC_LOST_MS = 8000; // the microphone stopped: the user has to see it
export const TOAST_VIRTUAL_INPUT_LOST_MS = 8000; // the virtual input stopped: others do not hear the user
export const TOAST_RECORDING_LINK_MS = 6500; // long enough to press the link to the new recording

// What every message says when the app does not answer.
export const NO_ANSWER_TEXT = 'The app does not answer';
// For every request without an answer, also behind what did not work; it does not say that a change was lost.
export const NO_ANSWER_SENTENCE = `${NO_ANSWER_TEXT}.`;
export const ANSWERS_AGAIN_SENTENCE = 'The app answers again.';
export const NO_ANSWER_TOAST = `${NO_ANSWER_SENTENCE} Your change was not saved.`; // the request of a save failed
export const MONITOR_NOT_SET_TOAST = 'The settings were saved, but the monitor stays where it was. Choose its device again.';
// An open filter dialog took the values that another tab saved.
export const CHANGED_ELSEWHERE_TOAST = 'These settings were changed in another window. The new values are shown.';
// An action that needs the app while it is not there; {action} names it.
export const APP_NOT_RUNNING_TOAST = 'The app is not running. Start it to {action}.';
// Shown where the list of recordings would be.
export const NO_RECORDINGS_TEXT = APP_NOT_RUNNING_TOAST.replace('{action}', 'see your recordings');
