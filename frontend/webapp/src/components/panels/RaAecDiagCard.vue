<script setup lang="ts">
// Live echo cancellation diagnostics of the node dialog.
import { computed } from 'vue';
import { AecEchoTestBurstPlayer } from '../../audio/AecEchoTestBurstPlayer';
import { aecDiagView } from '../../workstation/aecDiagView';
import { burstPlayer, liveMonitor } from '../../workstation/wsTransport';
import { echoSentence } from '../../workstation/liveSentences';
import { missingSpeakerText } from '../../workstation/speakerCapture';
import { engineHealth } from '../../workstation/statePoll';
import { liveTelemetry } from '../../workstation/telemetryAge';

defineProps<{ adv: boolean; isCancelling: boolean }>();
const view = computed(() => aecDiagView(liveTelemetry.value));
const missingSpeaker = computed(() => missingSpeakerText(engineHealth.speakerCapture));
</script>

<template>
  <div class="ra-live-card ra-live-card--aec">
    <div v-if="!adv" class="ra-live-card__head"><span id="ra-aec-live-sentence">{{ echoSentence(liveTelemetry, missingSpeaker, isCancelling) }}</span></div>
    <div v-else class="ra-live-card__head">
      <span>Live Speaker Loopback &amp; Echo Telemetry</span>
      <span id="ra-aec-diag-loop-led" class="ra-led" :class="view.loopClass">{{ view.loopLed }}</span>
    </div>
    <div v-if="adv" class="ra-aec-diag__grid">
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Loopback Level</span></span>
        <span id="ra-aec-diag-loopback" class="ra-live-card__value">{{ view.loop }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Auto Delay</span></span>
        <span id="ra-aec-diag-delay" class="ra-live-card__value">{{ view.delay }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Echo Return Loss (ERLE)</span></span>
        <span id="ra-aec-diag-erle" class="ra-live-card__value">{{ view.erle }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Double-Talk Detector</span></span>
        <span id="ra-aec-diag-dtd" class="ra-led" :class="view.doubleTalkClass">{{ view.doubleTalk }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Howl Guard</span></span>
        <span id="ra-aec-diag-howl" class="ra-led" :class="view.howlClass">{{ view.howl }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Room Dereverb</span></span>
        <span id="ra-aec-diag-dereverb" class="ra-live-card__value">{{ view.dereverb }}</span>
      </div>
    </div>
    <div class="ra-aec-diag__actions">
      <button id="ra-btn-aec-echo-burst" type="button" class="ra-aec-diag__burst" :class="{ 'is-playing': liveMonitor.burstPlaying }" @click="burstPlayer.toggle()">
        {{ liveMonitor.burstPlaying ? 'Stop Speaker Echo Test Burst' : 'Play Speaker Echo Test Burst' }}
      </button>
      <span v-if="adv && missingSpeaker" id="ra-aec-diag-missing" class="ra-aec-diag__hint">{{ missingSpeaker }}</span>
      <span v-else class="ra-aec-diag__hint">Plays {{ AecEchoTestBurstPlayer.DURATION_SEC }} seconds of test sound through your speakers. The card then shows whether its echo is removed.</span>
    </div>
  </div>
</template>
