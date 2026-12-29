// The health mark of the status bar as it is now: the button there and the dialog behind it show the same.
import { computed } from 'vue';
import { healthPillView } from './dspHealthSummary';
import { openWarnings } from './settingsNotice';
import { engineHealth } from './statePoll';

export const healthPill = computed(() => healthPillView(engineHealth.dspHealth, engineHealth.hasFailed, openWarnings.value));
