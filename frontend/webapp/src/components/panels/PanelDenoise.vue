<script setup lang="ts">
import { PERFORMANCE_TAB } from '../../constants/nodeSubTabs';
import { DENOISE_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import {
  DENOISE_DEMANDING, DENOISE_LIMIT_MAX_DB, DENOISE_LIMIT_MIN_DB, DENOISE_PRESETS, DENOISE_STABILITY_MAX_MS,
  DENOISE_DEFAULT_LIMIT_DB, DENOISE_FALLBACK_ENGINE, denoisePresetFor, denoiseStrengthText, type DenoisePresetId,
} from '../../constants/denoiseConstants';
import { denoiseStore, refreshDenoiseStatus } from '../../workstation/denoiseStore';
import { usePolling } from '../../workstation/polling';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { priorityEffect, priorityWhy } from './denoiseCopy';
import { findDevice, modelsFor } from './denoiseDevices';
import DenoiseDeviceCard from './DenoiseDeviceCard.vue';
import DenoiseLiveCard from './DenoiseLiveCard.vue';
import DenoiseModelCard from './DenoiseModelCard.vue';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
const limit = computed(() => Number(props.nodeState.limit ?? DENOISE_DEFAULT_LIMIT_DB));
const stability = computed(() => Number(props.nodeState.stabilityMs ?? 0));
const device = computed(() => String(props.nodeState.device ?? 'auto'));
// Automatic may have fallen back to another model, so the running one counts when it is on this device.
const engine = computed(() => {
  if (props.nodeState.model !== 'auto') return String(props.nodeState.model);
  const node = denoiseStore.status?.node;
  if (node?.engine && (device.value === 'auto' || findDevice(denoiseStore.status, device.value)?.key === node.device)) return node.engine;
  return modelsFor(denoiseStore.status, device.value)[0] ?? DENOISE_FALLBACK_ENGINE;
});
const onGameCard = computed(() => Boolean(findDevice(denoiseStore.status, device.value)?.used_by_games));
const demanding = computed(() => DENOISE_DEMANDING.includes(engine.value));
const priorityOn = computed(() => (props.nodeState.gpuPriority === 'on' || (props.nodeState.gpuPriority !== 'off' && demanding.value)));
const priorityRefused = computed(() => (priorityOn.value ? denoiseStore.status?.node.gpu_priority_message ?? '' : ''));
usePolling(refreshDenoiseStatus, DENOISE_POLL_MS);

/** Store the strength and name the preset it matches. */
function setLimit(value: string): void {
  props.nodeState.limit = Number(value);
  props.nodeState.preset = denoisePresetFor(Number(value));
  clearPresetSelection();
}

/** Apply one of the strength presets. */
function setPreset(id: DenoisePresetId, presetLimit: number): void {
  props.nodeState.limit = presetLimit;
  clearPresetSelection();
  applyPopupToggle('preset', id);
}

</script>

<template>
  <div class="ra-param-grid">
    <SubTabs :type="type" :adv="adv" :extra-tab="!adv && onGameCard ? PERFORMANCE_TAB : undefined">
      <template #live><DenoiseLiveCard :adv="adv" :is-muted="nodeState.failPolicy === 'mute'" /></template>
      <template #processing>
        <DenoiseDeviceCard :node-state="nodeState" />
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Strength</span><HelpBtn help-key="denoise_limit" /></span>
            <span id="val-denoise-lim" class="ra-param-val">{{ denoiseStrengthText(limit) }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Strength">
            <button v-for="preset in DENOISE_PRESETS" :key="preset.id" :id="`btn-denoise-preset-${preset.id}`" class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.preset === preset.id }" :aria-pressed="nodeState.preset === preset.id" @click="setPreset(preset.id, preset.limit)">{{ preset.label }}</button>
          </div>
          <input id="slider-denoise-limit" type="range" class="ra-param-slider" aria-label="Noise removal strength" :min="DENOISE_LIMIT_MIN_DB" :max="DENOISE_LIMIT_MAX_DB" step="1" :value="limit" @input="setLimit(inputValue($event))">
        </div>
      </template>
      <template #models>
        <DenoiseModelCard :adv="adv" :device="device" />
      </template>
      <template #performance>
        <div v-if="onGameCard" id="ra-denoise-priority-card" class="ra-param-card ra-param-card--wide">
          <label class="ra-param-label-row ra-check-row">
            <input id="chk-denoise-priority" type="checkbox" :checked="priorityOn" @change="applyPopupToggle('gpuPriority', ($event.target as HTMLInputElement).checked ? 'on' : 'off')">
            <span>Prioritize denoise on GPU scheduler</span>
          </label>
          <div v-if="nodeState.gpuPriority === 'auto'" id="denoise-priority-why" class="ra-form-hint">{{ priorityWhy(demanding) }}</div>
          <div id="denoise-priority-effect" class="ra-form-hint">{{ priorityEffect(priorityOn) }}</div>
          <div v-if="priorityRefused" id="denoise-priority-refused" class="ra-form-hint" :title="priorityRefused">Windows did not allow this, so your game goes first.</div>
        </div>
        <template v-if="adv">
          <div class="ra-param-card">
            <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>When the PC can't keep up</span><HelpBtn help-key="denoise_fail" /></span></div>
            <div class="ra-seg-options" role="group" aria-label="When the PC can't keep up">
              <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.failPolicy !== 'mute' }" :aria-pressed="nodeState.failPolicy !== 'mute'" @click="applyPopupToggle('failPolicy', 'dry')">Let my mic through</button>
              <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.failPolicy === 'mute' }" :aria-pressed="nodeState.failPolicy === 'mute'" @click="applyPopupToggle('failPolicy', 'mute')">Mute</button>
            </div>
          </div>
          <div class="ra-param-card">
            <div class="ra-param-label-row">
              <span class="ra-param-name-wrap"><span>Extra stability buffer</span><HelpBtn help-key="denoise_stability" /></span>
              <span class="ra-param-val">{{ stability }} ms</span>
            </div>
            <input id="slider-denoise-stability" type="range" class="ra-param-slider" aria-label="Extra stability buffer in milliseconds" min="0" :max="DENOISE_STABILITY_MAX_MS" step="5" :value="stability" @input="nodeState.stabilityMs = Number(inputValue($event))">
          </div>
        </template>
      </template>
    </SubTabs>
  </div>
</template>
