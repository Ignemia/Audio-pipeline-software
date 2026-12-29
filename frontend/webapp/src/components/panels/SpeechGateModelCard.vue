<script setup lang="ts">
import { MODEL_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import { APP_SILENT_TEXT } from '../../workstation/deviceOptions';
import { usePolling } from '../../workstation/polling';
import {
  refreshModelStatus,
  speechGateModel,
  startModelDownload,
} from '../../workstation/speechGateModelStore';
import { modelSize } from '../../workstation/modelsApi';
import ModelDownloadButton from './ModelDownloadButton.vue';
import SpeechGateHookCard from './SpeechGateHookCard.vue';

// Detector model: shows whether the Silero model is installed and offers the explicit download
// (never automatic, plan 13-001d D1).
const status = computed(() => speechGateModel.status);
const running = computed(() => status.value.state === 'running');
const ready = computed(() => status.value.present && status.value.sha256Ok);
const sizeText = computed(() => modelSize(status.value.sizeBytes));
const downloadText = computed(() => modelSize(status.value.downloadBytes));

/** What the card says about the model file. */
const modelStateText = computed((): string => {
  if (!speechGateModel.known) return speechGateModel.offline ? APP_SILENT_TEXT : 'Checking…';
  if (running.value) return 'Downloading…';
  if (ready.value) return `Installed (${sizeText.value})`;
  return status.value.present ? 'Hash mismatch' : 'Not installed';
});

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
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>Detector Model (Silero)</span></span>
      <span id="sgate-model-state" class="ra-param-val">
        {{ modelStateText }}
      </span>
    </div>
    <div v-if="speechGateModel.known && !ready" class="ra-aec-loop-warning ra-sgate-model__block">
      <span>The built-in heuristic detector is in use. The neural Silero model (MIT licence, about {{ downloadText }}) is downloaded from its official repository only when you press the button, and its SHA-256 is verified before it is saved.</span>
    </div>
    <div v-if="speechGateModel.known && (!ready || status.state === 'failed')" class="ra-seg-options ra-sgate-model__block">
      <ModelDownloadButton id="btn-sgate-model-download" :state="status.state" label="Download Silero Model" retry-label="Retry Download" @start="startModelDownload" />
    </div>
    <div v-if="status.state === 'failed' && status.error" id="sgate-model-error" class="ra-aec-loop-warning ra-sgate-model__block">
      <span>Download failed: {{ status.error }}</span>
    </div>
    <div v-else-if="speechGateModel.message" class="ra-aec-loop-warning ra-sgate-model__block">
      <span>{{ speechGateModel.message }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready && !status.loaded" id="sgate-model-not-loaded" class="ra-aec-loop-warning ra-sgate-model__block">
      <span>Downloaded, but not in use yet: {{ status.error || 'restart audio to load it' }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready" class="ra-sgate-model__done">
      Model downloaded and loaded; no restart needed.
    </div>
    <SpeechGateHookCard />
  </div>
</template>
