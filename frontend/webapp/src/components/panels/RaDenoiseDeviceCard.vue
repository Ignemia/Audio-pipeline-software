<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState } from '../../types/pipeline';
import { DENOISE_ENGINES } from '../../constants/denoiseConstants';
import { denoiseStore } from '../../workstation/denoiseStore';
import type { ReadOutcome } from '../../workstation/deviceOptions';
import { settingsOf } from '../../workstation/nodeSettings';
import { isTightDialog } from '../../workstation/windowLayout';
import { applyPopupToggle } from '../../workstation/wsPopup';
import { NPU_HINT_ON_MODELS_TAB, NPU_HINT_RUN_COMMAND, recommendation, restartHint } from './denoiseCopy';
import { deviceLabel, findDevice, isInstalled, missingDeviceLabel, modelsFor, needsNpuInstall } from './denoiseDevices';
import RaHelpBtn from './RaHelpBtn.vue';

// Where noise removal runs, and with which model. Only pairs that the server lists are offered.
const props = defineProps<{ nodeState: NodeBaseState }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('denoise', props.nodeState));
const status = computed(() => denoiseStore.status);
const device = computed(() => settings.value.device);
/** The devices stay known when the app stops answering later. */
const devicesRead = computed((): ReadOutcome => {
  if (status.value) return true;
  return denoiseStore.offline ? false : null;
});
const listed = computed(() => device.value === 'auto' || (status.value?.devices ?? []).some((item) => item.key === device.value));
const engines = computed(() => {
  const models = modelsFor(status.value, device.value);
  return DENOISE_ENGINES.filter((item) => item.value === 'auto' || item.value === settings.value.model || models.includes(item.value));
});
const suggested = computed(() => (device.value === 'auto' ? findDevice(status.value, status.value?.recommended_device ?? '') : null));
const npuNeedsInstall = computed(() => needsNpuInstall(status.value, device.value));
const restartNeeded = computed(() => Boolean(status.value?.node.restart_required));
const restartProblem = computed(() => status.value?.node.restart_problem ?? '');
/** The value of the list that raised the event. */
const selectedValue = (ev: Event): string => (ev.target as HTMLSelectElement).value;

/** Choose a device; a model it cannot run goes back to automatic. */
function setDevice(key: string): void {
  const { model } = settings.value;
  const isRunnable = model === 'auto' || modelsFor(status.value, key).includes(model);
  if (!isRunnable) applyPopupToggle('model', 'auto');
  applyPopupToggle('device', key);
}
</script>

<template>
  <div class="ra-param-card ra-param-card--wide ra-denoise-device-card">
    <div class="ra-param-label-row">
      <span class="ra-param-name-wrap"><span>Run noise removal on</span><RaHelpBtn help-key="denoise_device" /></span>
    </div>
    <select v-select-face id="ra-denoise-device-select" class="ra-form-select" aria-label="Run noise removal on" :value="device" @change="setDevice(selectedValue($event))">
      <option value="auto">Automatic (recommended)</option>
      <option v-if="!listed" :value="device">{{ missingDeviceLabel(device, devicesRead) }}</option>
      <option v-for="item in status?.devices ?? []" :key="item.key" :value="item.key">{{ deviceLabel(item) }}</option>
    </select>
    <div v-if="suggested" id="ra-denoise-device-tip" class="ra-form-hint ra-denoise-device-card__tip">
      <span>{{ recommendation(suggested) }}<template v-if="isTightDialog && npuNeedsInstall"> Its extra download is on the Models tab.</template></span>
      <button id="ra-btn-denoise-use-device" class="ra-seg-opt-btn ra-denoise-use-btn" @click="setDevice(suggested.key)">Use it</button>
    </div>
    <div v-else-if="isTightDialog && npuNeedsInstall" class="ra-form-hint">{{ NPU_HINT_ON_MODELS_TAB }}</div>
    <div v-if="!isTightDialog && npuNeedsInstall" id="ra-denoise-npu-install" class="ra-form-hint">
      {{ NPU_HINT_RUN_COMMAND }}
      <div class="ra-command">{{ status?.npu.install_command }}</div>
    </div>
    <div class="ra-param-label-row ra-param-label-row--spaced">
      <span class="ra-param-name-wrap"><span>Noise removal model</span><RaHelpBtn help-key="denoise_model" /></span>
    </div>
    <select v-select-face id="ra-denoise-engine-select" class="ra-form-select ra-denoise-device-card__model" aria-label="Noise removal model" :value="settings.model" @change="applyPopupToggle('model', selectedValue($event))">
      <option v-for="engine in engines" :key="engine.value" :value="engine.value">
        {{ engine.label }}{{ engine.value === 'auto' || isInstalled(status, engine.value) ? '' : ' · not installed' }}
      </option>
    </select>
    <div id="ra-denoise-restart-hint" class="ra-form-hint" :class="{ 'is-warning': restartNeeded || restartProblem }">{{ restartHint(restartNeeded, restartProblem) }}</div>
  </div>
</template>
