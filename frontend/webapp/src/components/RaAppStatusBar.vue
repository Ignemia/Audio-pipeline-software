<script setup lang="ts">
import { computed } from 'vue';
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants';
import { NO_ANSWER_TEXT } from '../constants/toastConstants';
import { recording } from '../workstation/abRecording';
import { connection } from '../workstation/connection';
import { healthPill } from '../workstation/healthPill';
import { engineHealth } from '../workstation/statePoll';
import { delayHelp } from '../workstation/statsView';
import { useStatusNews } from '../workstation/statusNews';
import { CONNECTING_TEXT, filterTimeText, NO_ANSWER_HELP, outputPeakText, totalDelayText } from '../workstation/statusBarTexts';
import { liveTelemetry } from '../workstation/telemetryAge';
import { liveValues } from '../workstation/telemetryFeed';
import { auditionPillText, resetAuditionToMaster } from '../workstation/wsAudition';
import { outputRouting } from '../workstation/wsOutputRouting';
import { ui } from '../workstation/wsState';

const news = useStatusNews();
const outputHelp = 'Peak level of the sound you are monitoring';
const filterHelp = 'How long your PC needs to calculate the filters for one block of audio. This is not the delay of your voice.';
const totalHelp = computed(() => delayHelp(outputRouting.master?.state === 'streaming'));
const totalDelay = computed(() => totalDelayText(engineHealth.voiceDelayMs, engineHealth.nodeDelays));
const hasDelayList = computed(() => engineHealth.nodeDelays.length > 0);
</script>

<template>
  <footer class="ra-app-status">
    <!-- Always there, so that a screen reader speaks the text when it comes. -->
    <span id="ra-status-news" class="ra-spoken-only" role="status">{{ news }}</span>
    <div id="ra-live-telemetry-pill" class="ra-app-status__live">
      <span v-if="connection.isOffline || recording.isRecording" id="ra-live-backend-dot" class="ra-app-status__dot" :class="connection.isOffline ? 'ra-app-status__dot--offline' : 'ra-app-status__dot--recording'"></span>
      <span id="ra-live-telemetry-text" class="ra-app-status__values">
        <template v-if="connection.isConnecting">{{ CONNECTING_TEXT }}</template>
        <button v-else-if="connection.isOffline" id="ra-no-answer" type="button" class="ra-app-status__more" aria-haspopup="dialog"
          :aria-label="`${NO_ANSWER_TEXT}, opens ${DspHealthUiConstants.DIALOG_TITLE}`" :title="`${NO_ANSWER_HELP}\nClick to open this text.`"
          :aria-description="NO_ANSWER_HELP" @click="ui.healthOpen = true"
        >{{ NO_ANSWER_TEXT }}</button>
        <template v-else>
          <span tabindex="0" :title="outputHelp" :aria-description="outputHelp">Output <b>{{ outputPeakText(liveTelemetry ? liveValues.outputPeakDb : null) }}</b></span>
          <span tabindex="0" :title="filterHelp" :aria-description="filterHelp">Filter time <b class="is-time">{{ filterTimeText(liveTelemetry ? liveValues.dspTimeUs : null) }}</b></span>
          <button v-if="hasDelayList" id="ra-voice-delay" type="button" class="ra-app-status__more" aria-haspopup="dialog"
            :title="`${totalHelp} Click to see where it comes from.`" :aria-description="totalHelp" @click="ui.delayListOpen = true"
          >Total delay <b class="is-time">{{ totalDelay }}</b></button>
          <span v-else id="ra-voice-delay" tabindex="0" :title="totalHelp" :aria-description="totalHelp">Total delay <b class="is-time">{{ totalDelay }}</b></span>
        </template>
      </span>
    </div>
    <button v-show="healthPill.visible" id="ra-dsp-health-pill" type="button" class="ra-app-status__more ra-app-status__health" :class="healthPill.stateClass"
      aria-haspopup="dialog" :aria-label="`${healthPill.label}, opens ${DspHealthUiConstants.DIALOG_TITLE}`"
      :title="`${healthPill.title}\nClick to open this text.`" :aria-description="healthPill.title" @click="ui.healthOpen = true"
    ><span id="ra-dsp-health-label">{{ healthPill.label }}</span></button>
    <button
      id="ra-audition-status"
      type="button"
      class="ra-app-status__monitoring"
      :title="`Monitoring: ${auditionPillText}. Click to return to Master Output. Shift-Click any unlocked filters (including Mic Input & Virtual Output) to monitor only those filters in connection order.`"
      @click="resetAuditionToMaster()"
    ><span>Monitoring: </span>{{ auditionPillText }}</button>
  </footer>
</template>
