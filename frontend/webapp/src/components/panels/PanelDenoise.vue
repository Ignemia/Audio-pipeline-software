<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import {
  DENOISE_DEMANDING, DENOISE_ENGINES, DENOISE_LIMIT_MAX_DB, DENOISE_LIMIT_MIN_DB, DENOISE_PRESETS, DENOISE_STABILITY_MAX_MS,
  denoisePresetFor,
} from '../../constants/denoiseConstants';
import { DENOISE_POLL_MS, denoiseStore, fetchDenoiseStatus } from '../../workstation/denoiseApi';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { priorityEffect, priorityWhy, restartHint } from './denoiseCopy';
import DenoiseLiveCard from './DenoiseLiveCard.vue';
import DenoiseModelCard from './DenoiseModelCard.vue';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
const limit = computed(() => Number(props.s.limit ?? 28));
const stability = computed(() => Number(props.s.stabilityMs ?? 0));
const engine = computed(() => (props.s.model === 'auto' ? denoiseStore.status?.node.engine || denoiseStore.status?.recommended[0] || 'dpdfnet8' : String(props.s.model)));
const demanding = computed(() => DENOISE_DEMANDING.includes(engine.value));
const priorityOn = computed(() => (props.s.gpuPriority === 'on' || (props.s.gpuPriority !== 'off' && demanding.value)));
const restartNeeded = computed(() => Boolean(denoiseStore.status?.node.restart_required));
const priorityRefused = computed(() => (priorityOn.value ? denoiseStore.status?.node.gpu_priority_message ?? '' : ''));
const adapters = computed(() => denoiseStore.status?.adapters ?? []);
let timer: number | null = null;

function setLimit(value: string): void {
  props.s.limit = Number(value);
  props.s.preset = denoisePresetFor(Number(value));
  clearPresetSelection();
}

function setPreset(id: string, presetLimit: number): void {
  props.s.limit = presetLimit;
  clearPresetSelection();
  applyPopupToggle('preset', id);
}

onMounted(() => {
  void fetchDenoiseStatus();
  timer = window.setInterval(() => void fetchDenoiseStatus(), DENOISE_POLL_MS);
});

onBeforeUnmount(() => {
  if (timer !== null) window.clearInterval(timer);
});
</script>

<template>
  <div class="ra-param-grid">
    <DenoiseLiveCard />
    <div class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Noise removal engine</span><HelpBtn k="denoise_model" /></span>
      </div>
      <select id="denoise-engine-select" class="ra-form-select" :value="s.model" @change="applyPopupToggle('model', val($event))">
        <option v-for="engine in DENOISE_ENGINES" :key="engine.value" :value="engine.value">{{ engine.label }}</option>
      </select>
      <div id="denoise-restart-hint" class="ra-form-hint" :style="restartNeeded ? 'color:var(--accent-amber, #ffb74d);' : ''">{{ restartHint(restartNeeded) }}</div>
    </div>
    <div class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Strength</span><HelpBtn k="denoise_limit" /></span>
        <span id="val-denoise-lim" class="ra-param-val">{{ limit >= DENOISE_LIMIT_MAX_DB ? 'Full' : `${limit} dB` }}</span>
      </div>
      <div class="ra-seg-options">
        <button v-for="preset in DENOISE_PRESETS" :key="preset.id" :id="`btn-denoise-preset-${preset.id}`" class="ra-seg-opt-btn" :class="{ 'is-active': s.preset === preset.id }" @click="setPreset(preset.id, preset.limit)">{{ preset.label }}</button>
      </div>
      <input id="slider-denoise-limit" type="range" class="ra-param-slider" :min="DENOISE_LIMIT_MIN_DB" :max="DENOISE_LIMIT_MAX_DB" step="1" :value="limit" @input="setLimit(val($event))">
    </div>
    <div id="ra-denoise-priority-card" class="ra-param-card" style="grid-column: span 2;">
      <label class="ra-param-label-row" style="justify-content:flex-start; gap:8px; cursor:pointer;">
        <input id="chk-denoise-priority" type="checkbox" :checked="priorityOn" @change="applyPopupToggle('gpuPriority', ($event.target as HTMLInputElement).checked ? 'on' : 'off')">
        <span>Prioritize denoise on GPU scheduler</span>
      </label>
      <div v-if="s.gpuPriority === 'auto'" id="denoise-priority-why" class="ra-form-hint">{{ priorityWhy(demanding) }}</div>
      <div id="denoise-priority-effect" class="ra-form-hint">{{ priorityEffect(priorityOn) }}</div>
      <div v-if="priorityRefused" id="denoise-priority-refused" class="ra-form-hint" :title="priorityRefused">Windows did not allow this, so your game goes first.</div>
    </div>
    <DenoiseModelCard :adv="adv" />
    <template v-if="adv">
      <div class="ra-param-card">
        <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>When the PC can't keep up</span><HelpBtn k="denoise_fail" /></span></div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy !== 'mute' }" @click="applyPopupToggle('failPolicy', 'dry')">Let my mic through</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy === 'mute' }" @click="applyPopupToggle('failPolicy', 'mute')">Mute</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Extra stability buffer</span><HelpBtn k="denoise_stability" /></span>
          <span class="ra-param-val">{{ stability }} ms</span>
        </div>
        <input id="slider-denoise-stability" type="range" class="ra-param-slider" min="0" :max="DENOISE_STABILITY_MAX_MS" step="5" :value="stability" @input="s.stabilityMs = Number(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row"><span class="ra-param-name-wrap"><span>Graphics card</span><HelpBtn k="denoise_adapter" /></span></div>
        <select id="denoise-adapter-select" class="ra-form-select" :value="s.adapter" @change="applyPopupToggle('adapter', val($event))">
          <option value="auto">Automatic (the strongest card)</option>
          <option v-for="adapter in adapters" :key="adapter.index" :value="String(adapter.index)">{{ adapter.name }}</option>
        </select>
      </div>
    </template>
  </div>
</template>
