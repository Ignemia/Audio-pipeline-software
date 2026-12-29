// The health mark of the status bar as it is now: the button there and the dialog behind it show the same.
import { computed } from 'vue';
import { NO_ANSWER_SENTENCE } from '../constants/toastConstants';
import { connection } from './connection';
import { healthPillView } from './dspHealthSummary';
import { openWarnings } from './settingsNotice';
import { engineHealth } from './statePoll';
import { NO_ANSWER_HELP } from './statusBarTexts';

export const healthPill = computed(() => healthPillView(engineHealth.dspHealth, engineHealth.hasFailed, openWarnings.value));

/** The lines of the dialog: what the app reports, or what to do while it does not answer. */
export const reportLines = computed(() => (connection.isOffline ? [NO_ANSWER_SENTENCE, NO_ANSWER_HELP] : healthPill.value.title.split('\n')));
