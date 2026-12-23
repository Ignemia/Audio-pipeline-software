<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import { isLowQualityMic, micOptionsFor, STATIC_MICS } from '../../workstation/micOptions';
import { applyPopupToggle, handleInputMicChange } from '../../workstation/wsPopup';
import { bridge, globalState } from '../../workstation/wsState';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import HelpBtn from './HelpBtn.vue';
import IoLiveMeter from './IoLiveMeter.vue';
import OutputDestinationPicker from './OutputDestinationPicker.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;

const isOut = computed(() => props.type === 'output');
const ioVal = computed(() => (isOut.value ? num(props.s.gain, num(props.s.trim, 0.0)) : num(props.s.trim, 0.0)));
const outCap = computed(() => num(props.s.outputCap, 0.0));
const smoothMs = computed(() => num(props.s.gainSmoothMs, 5.0));
const dcOn = computed(() => props.s.dcBlock !== false);
const phaseInv = computed(() => Boolean(props.s.phaseInvert));
const selectedMic = computed(() =>
  typeof props.s.dev === 'string' && props.s.dev.trim() ? props.s.dev.trim() : globalState.mic || ''
);
const micOptions = computed(() => {
  const live = bridge.inputDevices;
  const opts = micOptionsFor(live);
  if (live.length > 0 && selectedMic.value && !live.some((d) => d.name === selectedMic.value)) {
    return [{ value: selectedMic.value, label: selectedMic.value }, ...opts];
  }
  return opts.length > 0 ? opts : STATIC_MICS;
});
const isLowQuality = computed(() => isLowQualityMic(bridge.inputDevices.find((dev) => dev.name === selectedMic.value)));
const micBadge = computed(() => (selectedMic.value ? selectedMic.value.split(' ').slice(0, 3).join(' ') : 'No Device'));

function onGain(ev: Event): void {
  const v = parseFloat(val(ev));
  if (isOut.value) props.s.gain = v;
  else props.s.trim = v;
}
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner v-if="!isOut" />
    <IoLiveMeter :is-out="isOut" />
    <OutputDestinationPicker v-if="isOut" />
    <div v-if="!isOut" class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Recording Input Microphone</span></span>
        <span id="val-input-mic-badge" class="ra-param-val">{{ micBadge }}</span>
      </div>
      <select id="input-mic-select" class="ra-param-select" @change="handleInputMicChange(val($event))">
        <option v-for="o in micOptions" :key="o.value" :value="o.value" :selected="o.value === selectedMic">{{ o.label }}</option>
      </select>
      <div v-if="isLowQuality" id="input-mic-quality" class="ra-form-hint">{{ LOW_QUALITY_MIC_HINT }}</div>
    </div>
    <div class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>{{ isOut ? 'Output Master Gain' : 'Microphone Input Gain' }}</span><HelpBtn k="io_gain" /></span>
        <span id="val-io-gain" class="ra-param-val">{{ ioVal }} dB</span>
      </div>
      <input type="range" class="ra-param-slider" min="-24" max="24" step="0.5" :value="ioVal" @input="onGain">
    </div>
    <div v-if="isOut" class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Output Volume Cap (Ceiling)</span><HelpBtn k="lim_ceiling" /></span>
        <span id="val-io-cap" class="ra-param-val">{{ outCap.toFixed(1) }} dBFS</span>
      </div>
      <input type="range" class="ra-param-slider" min="-36" max="0" step="0.5" :value="outCap" @input="s.outputCap = parseFloat(val($event))">
    </div>
    <template v-else>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>5 Hz DC Offset Blocker</span></span>
          <span class="ra-param-val">{{ dcOn ? 'Active' : 'Off' }}</span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': dcOn }" @click="applyPopupToggle('dcBlock', true)">On (5 Hz)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': !dcOn }" @click="applyPopupToggle('dcBlock', false)">Off</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Polarity (180° Phase Invert)</span></span>
          <span class="ra-param-val">{{ phaseInv ? 'Inverted' : 'Normal (0°)' }}</span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': !phaseInv }" @click="applyPopupToggle('phaseInvert', false)">Normal (0°)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': phaseInv }" @click="applyPopupToggle('phaseInvert', true)">Invert (180°)</button>
        </div>
      </div>
    </template>
    <div v-if="adv" class="ra-param-card" style="grid-column: span 2;">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Gain Smoothing Time (Zipper Guard)</span><HelpBtn k="io_smooth" /></span>
        <span id="val-io-smooth" class="ra-param-val">{{ smoothMs.toFixed(1) }} ms</span>
      </div>
      <input type="range" class="ra-param-slider" min="0" max="30" step="0.5" :value="smoothMs" @input="s.gainSmoothMs = parseFloat(val($event))">
    </div>
  </div>
</template>
