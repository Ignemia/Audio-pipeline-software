<script setup lang="ts">
import { HOOK_POLL_MS, MODEL_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import { usePolling } from '../../workstation/polling';
import {
  fetchHookClients,
  fetchModelStatus,
  speechGateModel,
  startModelDownload,
} from '../../workstation/speechGateModelApi';
import { modelSize } from '../../workstation/modelsApi';
import ModelDownloadButton from './ModelDownloadButton.vue';

// Detector model + push-to-talk hook status: shows whether the Silero model is installed, offers the
// explicit download (never automatic, plan 13-001d D1) and the number of connected hook clients.
const status = computed(() => speechGateModel.status);
const running = computed(() => status.value.state === 'running');
const ready = computed(() => status.value.present && status.value.sha256Ok);
const sizeText = computed(() => modelSize(status.value.sizeBytes));

// The file only changes during a download, but it is read again each time the panel opens.
let isFirst = true;
/** Read the model file state: once on opening, then only during a download. */
async function refreshModel(): Promise<void> {
  if (!isFirst && !running.value && speechGateModel.known) return;
  isFirst = false;
  await fetchModelStatus();
}
usePolling(refreshModel, MODEL_POLL_MS);
usePolling(fetchHookClients, HOOK_POLL_MS);
</script>

<template>
  <div id="ra-sgate-model-card" class="ra-param-card">
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>Detector Model (Silero)</span></span>
      <span id="sgate-model-state" class="ra-param-val">
        {{ !speechGateModel.known ? '--' : running ? 'Downloading…' : ready ? `Installed (${sizeText})` : status.present ? 'Hash mismatch' : 'Not installed' }}
      </span>
    </div>
    <div v-if="speechGateModel.known && !ready" class="ra-aec-loop-warning" style="margin-top:6px;">
      <span>ℹ️ The built-in heuristic detector is in use. The neural Silero model (MIT licence, about 2 MB) is downloaded from its official repository only when you press the button, and its SHA-256 is verified before it is saved.</span>
    </div>
    <div v-if="speechGateModel.known && (!ready || status.state === 'failed')" class="ra-seg-options" style="margin-top:6px;">
      <ModelDownloadButton id="btn-sgate-model-download" :state="status.state" label="Download Silero Model" retry-label="Retry Download" @start="startModelDownload" />
    </div>
    <div v-if="status.state === 'failed' && status.error" id="sgate-model-error" class="ra-aec-loop-warning" style="margin-top:6px;">
      <span>⚠️ Download failed: {{ status.error }}</span>
    </div>
    <div v-else-if="speechGateModel.message" class="ra-aec-loop-warning" style="margin-top:6px;">
      <span>⚠️ {{ speechGateModel.message }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready && !status.loaded" id="sgate-model-not-loaded" class="ra-aec-loop-warning" style="margin-top:6px;">
      <span>⚠️ Downloaded, but not in use yet: {{ status.error || 'restart audio to load it' }}</span>
    </div>
    <div v-else-if="status.state === 'done' && ready" style="font-size:9.5px; color:var(--text-dim); margin-top:4px;">
      Model downloaded and loaded; no restart needed.
    </div>
    <div class="ra-gate-live-foot" style="margin-top:8px;">
      <span>Push-to-talk hook clients: <strong id="sgate-hook-clients">{{ speechGateModel.hookKnown ? speechGateModel.hookClients : '--' }}</strong></span>
      <span style="font-family:var(--font-mono); color:var(--text-dim);">/api/hooks/vad/stream</span>
    </div>
  </div>
</template>
