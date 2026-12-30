<script setup lang="ts">
import { MODEL_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import { usePolling } from '../../workstation/polling';
import { useDownloadNews } from '../../workstation/downloadNews';
import { isDownloadActive } from '../../workstation/modelsApi';
import {
  cancelModelDownload,
  refreshModelStatus,
  speechGateModel,
  startModelDownload,
} from '../../workstation/speechGateModelStore';
import { missingModelText, modelStateText, runningDetectorName } from '../../workstation/speechDetectorTexts';
import { liveTelemetry } from '../../workstation/telemetryAge';
import RaModelDownloadButton from './RaModelDownloadButton.vue';
import RaSpeechGateHookCard from './RaSpeechGateHookCard.vue';

// Detector model: shows whether the Silero model is installed and offers the explicit download
// (never automatic, plan 13-001d D1).
defineProps<{ adv: boolean }>();
const status = computed(() => speechGateModel.status);
const running = computed(() => isDownloadActive(status.value.state));
const ready = computed(() => status.value.present && status.value.sha256Ok);

const news = useDownloadNews(
  () => [{ title: 'Silero', state: status.value.state, isInstalled: ready.value, error: status.value.error }],
  () => speechGateModel.message,
);
const stateText = computed(() => modelStateText(speechGateModel.known ? status.value : null, speechGateModel.offline));
const missingText = computed(() => missingModelText(status.value, runningDetectorName(liveTelemetry.value)));

// The file only changes during a download, but it is read again each time the panel opens.
let isFirst = true;
/** Read the model file state: once on opening, then only during a download. */
async function refreshModel(): Promise<void> {
  if (!isFirst && !running.value && speechGateModel.known) return;
  isFirst = false;
  await refreshModelStatus();
}
usePolling(refreshModel, MODEL_POLL_MS);
</script>

<template>
  <div id="ra-sgate-model-card" class="ra-param-card">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>Detector Model (Silero)</span></span>
      <span id="ra-sgate-model-state" tabindex="-1" class="ra-param-card__value">
        {{ stateText }}
      </span>
    </div>
    <!-- Always there, so that a screen reader speaks the text when it comes. -->
    <span id="ra-sgate-download-news" class="ra-spoken-only" role="status">{{ news }}</span>
    <div v-if="speechGateModel.known && !ready" class="ra-warning ra-sgate-model__block">
      <span>{{ missingText }}</span>
    </div>
    <div v-if="speechGateModel.known && (!ready || status.state === 'failed')" class="ra-segments ra-sgate-model__block">
      <RaModelDownloadButton id="ra-btn-sgate-model-download" :state="status.state" next="ra-sgate-model-state" label="Download Silero Model" retry-label="Retry Download" @start="startModelDownload" @cancel="cancelModelDownload" />
    </div>
    <div v-if="status.state === 'failed' && status.error" id="ra-sgate-model-error" class="ra-warning ra-sgate-model__block">
      <span>{{ status.error }}</span>
    </div>
    <div v-else-if="speechGateModel.message" class="ra-warning ra-sgate-model__block">
      <span>{{ speechGateModel.message }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready && !status.loaded" id="ra-sgate-model-not-loaded" class="ra-warning ra-sgate-model__block">
      <span>Downloaded, but not in use yet: {{ status.error || 'restart the app to load it' }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready" class="ra-sgate-model__done">
      Model downloaded and loaded; no restart needed.
    </div>
    <RaSpeechGateHookCard v-if="adv" />
  </div>
</template>
