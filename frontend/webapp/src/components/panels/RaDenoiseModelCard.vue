<script setup lang="ts">
import { computed } from 'vue';
import { cancelDenoiseDownload, denoiseStore, startDenoiseDownload } from '../../workstation/denoiseStore';
import type { DenoiseModel } from '../../workstation/denoiseApi';
import { useDownloadNews } from '../../workstation/downloadNews';
import { downloadingText, modelSize, type DownloadState } from '../../workstation/modelsApi';
import { isTightDialog } from '../../workstation/windowLayout';
import { failedDownloads, inworldLine, NPU_HINT_RUN_COMMAND } from './denoiseCopy';
import { modelsFor, needsNpuInstall } from './denoiseDevices';
import RaModelDownloadButton from './RaModelDownloadButton.vue';

// The models of the chosen device; Advanced lists all of them.
const props = defineProps<{ adv: boolean; device: string }>();
const status = computed(() => denoiseStore.status);
const fitting = computed(() => modelsFor(status.value, props.device));
const models = computed(() => (status.value?.models ?? []).filter((item) => props.adv || fitting.value.includes(item.id)));
const news = useDownloadNews(
  () => (status.value?.models ?? []).map(({ title, state, installed, error }) => ({ title, state, isInstalled: installed, error })),
  () => denoiseStore.message,
);
const failed = computed(() => failedDownloads(models.value));
// A small or low window has no room for the command beside the device, so it stands here.
const showsNpuCommand = computed(() => isTightDialog.value && needsNpuInstall(status.value, props.device));
/** What stands behind the name of a model: its size and licence, or that it is being downloaded. */
function modelNote(model: DenoiseModel): string {
  return model.state === 'running' ? downloadingText(model.download_bytes) : `${modelSize(model.download_bytes)} · ${model.license}`;
}
/** The buttons all read the same, so screen readers need the model name. */
function buttonLabel(title: string, state: DownloadState): string {
  if (state === 'running') return `Cancel Download of ${title}`;
  return `${state === 'cancelling' ? 'Cancelling' : 'Download'} ${title}`;
}
</script>

<template>
  <div id="ra-denoise-model-card" class="ra-param-card ra-param-card--wide">
    <div class="ra-param-card__head"><span class="ra-param-card__name"><span>Models</span></span></div>
    <!-- Always there, so that a screen reader speaks the text when it comes. -->
    <span id="ra-denoise-download-news" class="ra-spoken-only" role="status">{{ news }}</span>
    <div v-for="model in models" :key="model.id" class="ra-denoise-model" :class="{ 'has-download': !model.installed }">
      <span class="ra-param-card__name"><span>{{ model.title }} · {{ modelNote(model) }}</span></span>
      <span v-if="model.installed" :id="`ra-denoise-model-${model.id}`" tabindex="-1" class="ra-param-card__value">Installed</span>
      <RaModelDownloadButton v-else :id="`ra-btn-denoise-download-${model.id}`" class="ra-denoise-model__download" :aria-label="buttonLabel(model.title, model.state)" :state="model.state" :next="`ra-denoise-model-${model.id}`" @start="startDenoiseDownload(model.id)" @cancel="cancelDenoiseDownload(model.id)" />
    </div>
    <div v-if="failed.length" class="ra-warning">
      <span><span v-for="line in failed" :key="line" class="ra-denoise-model__failed">{{ line }}</span></span>
    </div>
    <div v-if="denoiseStore.message" class="ra-warning"><span>{{ denoiseStore.message }}</span></div>
    <div v-if="showsNpuCommand" id="ra-denoise-npu-install" class="ra-hint">
      {{ NPU_HINT_RUN_COMMAND }}
      <div class="ra-command">{{ status?.npu.install_command }}</div>
    </div>
    <div v-if="status && fitting.includes('inworld')" id="ra-denoise-inworld-row" class="ra-hint">
      <strong>Inworld</strong> · {{ inworldLine(status) }}
      <div v-if="!status.inworld.installed && status.inworld.install_command" class="ra-command">{{ status.inworld.install_command }}</div>
    </div>
  </div>
</template>
