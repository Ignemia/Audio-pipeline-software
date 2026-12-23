<script setup lang="ts">
import { computed } from 'vue';
import { denoiseStore, startDenoiseDownload } from '../../workstation/denoiseApi';
import { modelSize } from '../../workstation/modelsApi';
import { inworldLine } from './denoiseCopy';
import { modelsFor } from './denoiseDevices';
import ModelDownloadButton from './ModelDownloadButton.vue';

// The models of the chosen device; Advanced lists all of them.
const props = defineProps<{ adv: boolean; device: string }>();
const status = computed(() => denoiseStore.status);
const fitting = computed(() => modelsFor(status.value, props.device));
const models = computed(() => (status.value?.models ?? []).filter((item) => props.adv || fitting.value.includes(item.id)));
</script>

<template>
  <div id="ra-denoise-model-card" class="ra-param-card" style="grid-column: span 2;">
    <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>Models</span></span></div>
    <div v-for="model in models" :key="model.id" class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>{{ model.title }} · {{ modelSize(model.download_bytes) }} · {{ model.license }}</span></span>
      <span v-if="model.installed" :id="`denoise-model-${model.id}`" class="ra-param-val">Installed</span>
      <ModelDownloadButton v-else :id="`btn-denoise-download-${model.id}`" style="flex:0 0 auto; min-width:110px;" :state="model.state" @start="startDenoiseDownload(model.id)" />
    </div>
    <div v-for="model in models.filter((item) => item.state === 'failed')" :key="`err-${model.id}`" class="ra-aec-loop-warning">
      <span>⚠️ {{ model.title }}: {{ model.error }}</span>
    </div>
    <div v-if="denoiseStore.message" class="ra-aec-loop-warning"><span>⚠️ {{ denoiseStore.message }}</span></div>
    <div v-if="status && fitting.includes('inworld')" id="denoise-inworld-row" style="margin-top:8px; font-size:10px; color:var(--text-dim);">
      <strong>Inworld</strong> · {{ inworldLine(status) }}
      <div v-if="!status.inworld.installed && status.inworld.install_command" style="font-family:var(--font-mono);">{{ status.inworld.install_command }}</div>
    </div>
  </div>
</template>
