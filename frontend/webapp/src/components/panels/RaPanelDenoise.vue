<script setup lang="ts">
import { PERFORMANCE_TAB } from '../../constants/nodeSubTabs';
import { DENOISE_POLL_MS, HARDWARE_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import {
  DENOISE_DEMANDING, DENOISE_LIMIT_MAX_DB, DENOISE_LIMIT_MIN_DB, DENOISE_PRESETS, DENOISE_STABILITY_MAX_MS,
  DENOISE_FALLBACK_ENGINE, denoisePresetFor, denoisePresetValues, denoiseStrengthText, type DenoisePresetId,
} from '../../constants/denoiseConstants';
import { DENOISE_FAIL_LABEL, MUTE_LABEL, PASS_THROUGH_LABEL } from '../../constants/settingLabels';
import { denoiseStore, refreshDenoiseStatus } from '../../workstation/denoiseStore';
import { refreshHardware } from '../../workstation/hardwareStore';
import { usePolling } from '../../workstation/polling';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { priorityEffect, priorityWhy } from './denoiseCopy';
import { engineInUse, findDevice, modelsFor } from './denoiseDevices';
import RaChoiceRow from '../RaChoiceRow.vue';
import RaDenoiseDeviceCard from './RaDenoiseDeviceCard.vue';
import RaDenoiseLiveCard from './RaDenoiseLiveCard.vue';
import RaDenoiseModelCard from './RaDenoiseModelCard.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import RaSubTabs from './RaSubTabs.vue';

const STRENGTH_CHOICES = DENOISE_PRESETS.map(({ id, label }) => ({ value: id, label, id: `ra-btn-denoise-preset-${id}` }));

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('denoise', props.nodeState));
const limit = computed(() => settings.value.limit);
const stability = computed(() => settings.value.stabilityMs);
const device = computed(() => settings.value.device);
// Automatic may have fallen back to another model, so the running one counts when it is on this device.
const engine = computed(() => engineInUse(denoiseStore.status, device.value, settings.value.model)
  || (modelsFor(denoiseStore.status, device.value)[0] ?? DENOISE_FALLBACK_ENGINE));
const onGameCard = computed(() => Boolean(findDevice(denoiseStore.status, device.value)?.used_by_games));
const demanding = computed(() => DENOISE_DEMANDING.includes(engine.value));
const priorityOn = computed(() => settings.value.gpuPriority === 'on' || (settings.value.gpuPriority !== 'off' && demanding.value));
const priorityRefused = computed(() => (priorityOn.value ? denoiseStore.status?.node.gpu_priority_message ?? '' : ''));
usePolling(refreshDenoiseStatus, DENOISE_POLL_MS);
usePolling(refreshHardware, HARDWARE_POLL_MS);

/** Store the strength and name the preset it matches. */
function setLimit(value: number): void {
  props.nodeState.limit = value;
  props.nodeState.preset = denoisePresetFor(value);
  clearPresetSelection();
}

/** Apply one of the strength presets. */
function setPreset(id: DenoisePresetId | 'custom'): void {
  if (id === 'custom') return; // it has no button
  props.nodeState.limit = denoisePresetValues(id).limit;
  clearPresetSelection();
  applyPopupToggle('preset', id);
}

</script>

<template>
  <div class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv" :extra-tab="!adv && onGameCard ? PERFORMANCE_TAB : undefined">
      <template #live><RaDenoiseLiveCard :adv="adv" :is-muted="settings.failPolicy === 'mute'" /></template>
      <template #processing="{ hasLiveTab }">
        <RaDenoiseDeviceCard :node-state="nodeState" :has-live-tab="hasLiveTab" />
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-denoise-lim', inputId: 'ra-slider-denoise-limit', label: 'Strength', help: 'denoise_limit',
          spokenLabel: 'Noise removal strength', value: limit, min: DENOISE_LIMIT_MIN_DB, max: DENOISE_LIMIT_MAX_DB,
          step: 1, text: denoiseStrengthText(limit)
        }" @change="setLimit($event)">
          <template #above>
            <RaChoiceRow class="ra-segments" button-class="ra-segments__btn" aria-label="Strength" :options="STRENGTH_CHOICES"
              :value="settings.preset" @change="setPreset($event)" />
          </template>
        </RaParamSlider>
      </template>
      <template #models>
        <RaDenoiseModelCard :adv="adv" :device="device" />
      </template>
      <template #performance>
        <div v-if="onGameCard" id="ra-denoise-priority-card" class="ra-param-card ra-param-card--wide">
          <label class="ra-param-card__head ra-check-row">
            <input id="ra-chk-denoise-priority" type="checkbox" :checked="priorityOn" @change="applyPopupToggle('gpuPriority', ($event.target as HTMLInputElement).checked ? 'on' : 'off')">
            <span>Noise removal goes before my game</span>
          </label>
          <div v-if="settings.gpuPriority === 'auto'" id="ra-denoise-priority-why" class="ra-hint">{{ priorityWhy(demanding) }}</div>
          <div id="ra-denoise-priority-effect" class="ra-hint">{{ priorityEffect(priorityOn) }}</div>
          <div v-if="priorityRefused" id="ra-denoise-priority-refused" class="ra-hint" :title="priorityRefused">Windows did not allow this, so your game goes first.</div>
        </div>
        <template v-if="adv">
          <RaParamChoice :label="DENOISE_FAIL_LABEL" help="denoise_fail"
            :options="[{ value: 'dry', label: PASS_THROUGH_LABEL }, { value: 'mute', label: MUTE_LABEL }]"
            :value="settings.failPolicy === 'mute' ? 'mute' : 'dry'" @change="applyPopupToggle('failPolicy', $event)" />
          <RaParamSlider :slider="{
            inputId: 'ra-slider-denoise-stability', label: 'Extra stability buffer', help: 'denoise_stability',
            spokenLabel: 'Extra stability buffer in milliseconds', value: stability, min: 0,
            max: DENOISE_STABILITY_MAX_MS, step: 5, text: `${stability} ms`
          }" @change="nodeState.stabilityMs = $event" />
        </template>
      </template>
    </RaSubTabs>
  </div>
</template>
