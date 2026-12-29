<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState } from '../../types/pipeline';
import { DENOISE_ENGINES } from '../../constants/denoiseConstants';
import { modelWarningText } from '../../constants/hardwareTexts';
import { denoiseStore } from '../../workstation/denoiseStore';
import { hardwareStore } from '../../workstation/hardwareStore';
import type { ReadOutcome } from '../../workstation/deviceOptions';
import { settingsOf } from '../../workstation/nodeSettings';
import { isTightDialog } from '../../workstation/windowLayout';
import { applyPopupToggle } from '../../workstation/wsPopup';
import { NPU_HINT_ON_MODELS_TAB, NPU_HINT_RUN_COMMAND, recommendation, restartHint, troubleText } from './denoiseCopy';
import { deviceLabel, engineInUse, findDevice, isInstalled, missingDeviceLabel, modelsFor, needsNpuInstall } from './denoiseDevices';
import RaHardwareHint from '../RaHardwareHint.vue';
import RaHelpBtn from './RaHelpBtn.vue';

// Where noise removal runs, and with which model. Only pairs that the server lists are offered.
const props = defineProps<{
  nodeState: NodeBaseState;
  /** What noise removal does now stands on a tab of its own, so this card tells of trouble. */
  hasLiveTab?: boolean;
}>();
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
/** Says when the model is too heavy for the device or did not run there; else empty. */
const heavyText = computed(() => {
  const used = findDevice(status.value, device.value);
  const model = engineInUse(status.value, device.value, settings.value.model);
  const warning = hardwareStore.report?.warnings.find((entry) =>
    entry.id !== 'low_ram' && entry.model === model && entry.device === used?.key);
  return used && warning ? modelWarningText(warning, used.kind, used.models) : '';
});
const isRestartAsked = computed(() => restartNeeded.value || restartProblem.value !== '');
/** Says that no noise is removed; a restart that is asked for comes first. */
const trouble = computed(() => (props.hasLiveTab && !isRestartAsked.value
  ? troubleText(status.value, settings.value.failPolicy === 'mute', denoiseStore.offline) : ''));
/** Where the dialog has no room for two texts, trouble comes before the hint and the hint before the usual line. */
const hasHeavyHint = computed(() => heavyText.value !== '' && !(trouble.value && isTightDialog.value));
const hasRestartLine = computed(() => isRestartAsked.value || !(heavyText.value && isTightDialog.value));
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
  <div class="ra-param-card ra-param-card--wide ra-denoise-device">
    <div class="ra-param-card__head">
      <span class="ra-param-card__name"><span>Run noise removal on</span><RaHelpBtn help-key="denoise_device" /></span>
    </div>
    <select v-select-face id="ra-denoise-device-select" class="ra-select" aria-label="Run noise removal on" :value="device" @change="setDevice(selectedValue($event))">
      <option value="auto">Automatic (recommended)</option>
      <option v-if="!listed" :value="device">{{ missingDeviceLabel(device, devicesRead) }}</option>
      <option v-for="item in status?.devices ?? []" :key="item.key" :value="item.key">{{ deviceLabel(item) }}</option>
    </select>
    <div v-if="suggested" id="ra-denoise-device-tip" class="ra-hint ra-denoise-device__tip">
      <span>{{ recommendation(suggested) }}<template v-if="isTightDialog && npuNeedsInstall"> Its extra download is on the Models tab.</template></span>
      <button id="ra-btn-denoise-use-device" class="ra-segments__btn ra-denoise-device__use" @click="setDevice(suggested.key)">Use it</button>
    </div>
    <div v-else-if="isTightDialog && npuNeedsInstall" class="ra-hint">{{ NPU_HINT_ON_MODELS_TAB }}</div>
    <div v-if="!isTightDialog && npuNeedsInstall" id="ra-denoise-npu-install" class="ra-hint">
      {{ NPU_HINT_RUN_COMMAND }}
      <div class="ra-command">{{ status?.npu.install_command }}</div>
    </div>
    <div class="ra-param-card__head ra-param-card__head--spaced">
      <span class="ra-param-card__name"><span>Noise removal model</span><RaHelpBtn help-key="denoise_model" /></span>
    </div>
    <select v-select-face id="ra-denoise-engine-select" class="ra-select ra-denoise-device__model" aria-label="Noise removal model" :value="settings.model" @change="applyPopupToggle('model', selectedValue($event))">
      <option v-for="engine in engines" :key="engine.value" :value="engine.value">
        {{ engine.label }}{{ engine.value === 'auto' || isInstalled(status, engine.value) ? '' : ' · not installed' }}
      </option>
    </select>
    <RaHardwareHint v-if="hasHeavyHint" id="ra-denoise-heavy" :text="heavyText" />
    <div v-if="trouble" id="ra-denoise-trouble" class="ra-hint is-warning">{{ trouble }}</div>
    <div v-else-if="hasRestartLine" id="ra-denoise-restart-hint" class="ra-hint" :class="{ 'is-warning': isRestartAsked }">{{ restartHint(restartNeeded, restartProblem) }}</div>
  </div>
</template>
