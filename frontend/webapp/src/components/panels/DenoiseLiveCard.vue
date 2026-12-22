<script setup lang="ts">
import { computed } from 'vue';
import { denoiseStore } from '../../workstation/denoiseApi';
import { gpuLine, statusHeadline } from './denoiseCopy';

// What actually runs, on which card, and how hard it works. Values come only from the server.
const status = computed(() => denoiseStore.status);
const running = computed(() => status.value?.node.health === 'running');
</script>

<template>
  <div id="ra-denoise-live-card" class="ra-param-card" style="grid-column: span 2;">
    <div id="denoise-status-headline" class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>{{ statusHeadline(status) }}</span></span>
    </div>
    <div style="font-size:9.5px; color:var(--text-dim);">{{ gpuLine(status) }}</div>
    <div v-if="running && status" class="ra-gate-live-foot" style="margin-top:8px;">
      <span>Frame time <strong>{{ status.node.infer_ms.toFixed(1) }} ms</strong></span>
      <span>Late <strong>{{ status.node.late_percent.toFixed(1) }}%</strong></span>
      <span>Added delay <strong>{{ status.node.latency_ms.toFixed(0) }} ms</strong></span>
      <span>Noise <strong>-{{ status.node.reduction_db.toFixed(0) }} dB</strong></span>
    </div>
  </div>
</template>
