<script setup lang="ts">
import { computed } from 'vue';
import { denoiseStore, startDenoiseDownload } from '../../workstation/denoiseApi';
import { modelSize } from '../../workstation/modelsApi';
import { isTightDialog } from '../../workstation/windowLayout';
import { failedDownloads, inworldLine } from './denoiseCopy';
import { modelsFor, needsNpuInstall } from './denoiseDevices';
import ModelDownloadButton from './ModelDownloadButton.vue';

// The models of the chosen device; Advanced lists all of them.
const props = defineProps<{ adv: boolean; device: string }>();
const status = computed(() => denoiseStore.status);
const fitting = computed(() => modelsFor(status.value, props.device));
const models = computed(() => (status.value?.models ?? []).filter((item) => props.adv || fitting.value.includes(item.id)));
const failed = computed(() => failedDownloads(models.value));
// A small or low window has no room for the command beside the device, so it stands here.
const showsNpuCommand = computed(() => isTightDialog.value && needsNpuInstall(status.value, props.device));
/** The buttons all read "Download", so screen readers need the model name. */
const buttonLabel = (title: string, state: string): string => `${state === 'running' ? 'Downloading' : 'Download'} ${title}`;
</script>

<template>
  <div id="ra-denoise-model-card" class="ra-param-card ra-param-card--wide">
    <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>Models</span></span></div>
    <div v-for="model in models" :key="model.id" class="ra-denoise-model-row" :class="{ 'has-download': !model.installed }">
      <span class="ra-param-name-wrap"><span>{{ model.title }} · {{ modelSize(model.download_bytes) }} · {{ model.license }}</span></span>
      <span v-if="model.installed" :id="`denoise-model-${model.id}`" class="ra-param-val">Installed</span>
      <ModelDownloadButton v-else :id="`btn-denoise-download-${model.id}`" class="ra-denoise-download-btn" :aria-label="buttonLabel(model.title, model.state)" :state="model.state" @start="startDenoiseDownload(model.id)" />
    </div>
    <div v-if="failed.length" class="ra-aec-loop-warning">
      <span><span v-for="line in failed" :key="line" class="ra-denoise-failed-line">{{ line }}</span></span>
    </div>
    <div v-if="denoiseStore.message" class="ra-aec-loop-warning"><span>{{ denoiseStore.message }}</span></div>
    <div v-if="showsNpuCommand" id="denoise-npu-install" class="ra-form-hint">
      The AI processor needs an extra download first. Run this command in the app folder:
      <div class="ra-command">{{ status?.npu.install_command }}</div>
    </div>
    <div v-if="status && fitting.includes('inworld')" id="denoise-inworld-row" class="ra-form-hint">
      <strong>Inworld</strong> · {{ inworldLine(status) }}
      <div v-if="!status.inworld.installed && status.inworld.install_command" class="ra-command">{{ status.inworld.install_command }}</div>
    </div>
  </div>
</template>
