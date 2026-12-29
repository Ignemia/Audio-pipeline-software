<script setup lang="ts">
import { DENOISE_POLL_MS } from '../../constants/pollingConstants';
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import {
  DENOISE_DEMANDING, DENOISE_LIMIT_MAX_DB, DENOISE_LIMIT_MIN_DB, DENOISE_PRESETS, DENOISE_STABILITY_MAX_MS,
  DENOISE_DEFAULT_LIMIT_DB, DENOISE_FALLBACK_ENGINE, denoisePresetFor, denoiseStrengthText,
} from '../../constants/denoiseConstants';
import { denoiseStore, fetchDenoiseStatus } from '../../workstation/denoiseStore';
import { usePolling } from '../../workstation/polling';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { priorityEffect, priorityWhy } from './denoiseCopy';
import { findDevice, modelsFor } from './denoiseDevices';
import DenoiseDeviceCard from './DenoiseDeviceCard.vue';
import DenoiseLiveCard from './DenoiseLiveCard.vue';
import DenoiseModelCard from './DenoiseModelCard.vue';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
/** Basic has this tab only while there is a priority to choose. */
const PERFORMANCE_TAB = { id: 'performance', label: 'Performance' };
/** The text of the input that raised the event. */
const inputValue = (ev: Event): string => (ev.target as HTMLInputElement).value;
const limit = computed(() => Number(props.s.limit ?? DENOISE_DEFAULT_LIMIT_DB));
const stability = computed(() => Number(props.s.stabilityMs ?? 0));
const device = computed(() => String(props.s.device ?? 'auto'));
// Automatic may have fallen back to another model, so the running one counts when it is on this device.
const engine = computed(() => {
  if (props.s.model !== 'auto') return String(props.s.model);
  const node = denoiseStore.status?.node;
  if (node?.engine && (device.value === 'auto' || findDevice(denoiseStore.status, device.value)?.key === node.device)) return node.engine;
  return modelsFor(denoiseStore.status, device.value)[0] ?? DENOISE_FALLBACK_ENGINE;
});
const onGameCard = computed(() => Boolean(findDevice(denoiseStore.status, device.value)?.used_by_games));
const demanding = computed(() => DENOISE_DEMANDING.includes(engine.value));
const priorityOn = computed(() => (props.s.gpuPriority === 'on' || (props.s.gpuPriority !== 'off' && demanding.value)));
const priorityRefused = computed(() => (priorityOn.value ? denoiseStore.status?.node.gpu_priority_message ?? '' : ''));
usePolling(fetchDenoiseStatus, DENOISE_POLL_MS);

/** Store the strength and name the preset it matches. */
function setLimit(value: string): void {
  props.s.limit = Number(value);
  props.s.preset = denoisePresetFor(Number(value));
  clearPresetSelection();
}

/** Apply one of the strength presets. */
function setPreset(id: string, presetLimit: number): void {
  props.s.limit = presetLimit;
  clearPresetSelection();
  applyPopupToggle('preset', id);
}

</script>

<template>
  <div class="ra-param-grid">
    <SubTabs :type="type" :adv="adv" :extra-tab="!adv && onGameCard ? PERFORMANCE_TAB : undefined">
      <template #live><DenoiseLiveCard :adv="adv" :is-muted="s.failPolicy === 'mute'" /></template>
      <template #processing>
        <DenoiseDeviceCard :node-state="s" />
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Strength</span><HelpBtn k="denoise_limit" /></span>
            <span id="val-denoise-lim" class="ra-param-val">{{ denoiseStrengthText(limit) }}</span>
          </div>
          <div class="ra-seg-options">
            <button v-for="preset in DENOISE_PRESETS" :key="preset.id" :id="`btn-denoise-preset-${preset.id}`" class="ra-seg-opt-btn" :class="{ 'is-active': s.preset === preset.id }" :aria-pressed="s.preset === preset.id" @click="setPreset(preset.id, preset.limit)">{{ preset.label }}</button>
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
          <div v-if="s.gpuPriority === 'auto'" id="denoise-priority-why" class="ra-form-hint">{{ priorityWhy(demanding) }}</div>
          <div id="denoise-priority-effect" class="ra-form-hint">{{ priorityEffect(priorityOn) }}</div>
          <div v-if="priorityRefused" id="denoise-priority-refused" class="ra-form-hint" :title="priorityRefused">Windows did not allow this, so your game goes first.</div>
        </div>
        <template v-if="adv">
          <div class="ra-param-card">
            <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>When the PC can't keep up</span><HelpBtn k="denoise_fail" /></span></div>
            <div class="ra-seg-options">
              <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy !== 'mute' }" :aria-pressed="s.failPolicy !== 'mute'" @click="applyPopupToggle('failPolicy', 'dry')">Let my mic through</button>
              <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy === 'mute' }" :aria-pressed="s.failPolicy === 'mute'" @click="applyPopupToggle('failPolicy', 'mute')">Mute</button>
            </div>
          </div>
          <div class="ra-param-card">
            <div class="ra-param-label-row">
              <span class="ra-param-name-wrap"><span>Extra stability buffer</span><HelpBtn k="denoise_stability" /></span>
              <span class="ra-param-val">{{ stability }} ms</span>
            </div>
            <input id="slider-denoise-stability" type="range" class="ra-param-slider" aria-label="Extra stability buffer in milliseconds" min="0" :max="DENOISE_STABILITY_MAX_MS" step="5" :value="stability" @input="s.stabilityMs = Number(inputValue($event))">
          </div>
        </template>
      </template>
    </SubTabs>
  </div>
</template>
