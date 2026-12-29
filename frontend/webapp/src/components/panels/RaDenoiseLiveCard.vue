<script setup lang="ts">
import { computed } from 'vue';
import { denoiseStore } from '../../workstation/denoiseStore';
import { deviceLine, restLine, statusHeadline } from './denoiseCopy';

// What actually runs, on which device, and how hard it works. Values come only from the server.
defineProps<{ adv: boolean; isMuted: boolean }>();
const status = computed(() => denoiseStore.status);
const running = computed(() => status.value?.node.health === 'running');
</script>

<template>
  <div id="ra-denoise-live-card" class="ra-param-card ra-param-card--wide">
    <div id="ra-denoise-status-headline" class="ra-param-card__head">
      <span class="ra-param-card__name"><span>{{ statusHeadline(status, isMuted, denoiseStore.offline) }}</span></span>
    </div>
    <div v-if="deviceLine(status)" id="ra-denoise-device-line" class="ra-form-hint">{{ deviceLine(status) }}</div>
    <div v-if="running && status?.node.message" id="ra-denoise-why-line" class="ra-form-hint">{{ status.node.message }}</div>
    <div v-if="restLine(status)" id="ra-denoise-rest-line" class="ra-form-hint">{{ restLine(status) }}</div>
    <div v-if="running && status" class="ra-gate-meter__foot ra-denoise-stats">
      <span v-if="adv">Processing time <strong>{{ status.node.infer_ms.toFixed(1) }} ms</strong></span>
      <span v-if="adv">Late audio <strong>{{ status.node.late_percent.toFixed(1) }}%</strong></span>
      <span>Added delay <strong>{{ status.node.latency_ms.toFixed(0) }} ms</strong></span>
      <span>Noise removed <strong>-{{ status.node.reduction_db.toFixed(0) }} dB</strong></span>
    </div>
  </div>
</template>
