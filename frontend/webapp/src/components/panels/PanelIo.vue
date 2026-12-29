<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import { withSavedDevice } from '../../workstation/deviceOptions';
import { isLowQualityMic, micOptionsFor } from '../../workstation/micOptions';
import { applyPopupToggle, handleInputMicChange } from '../../workstation/wsPopup';
import { bridge, globalState } from '../../workstation/wsState';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import type { SliderSpec } from './sliderSpec';
import SubTabs from './SubTabs.vue';
import IoLiveMeter from './IoLiveMeter.vue';
import OutputDestinationPicker from './OutputDestinationPicker.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;

const isOut = computed(() => props.type === 'output');
const ioVal = computed(() => (isOut.value ? num(props.nodeState.gain, num(props.nodeState.trim, 0.0)) : num(props.nodeState.trim, 0.0)));
const outCap = computed(() => num(props.nodeState.outputCap, 0.0));
const smoothMs = computed(() => num(props.nodeState.gainSmoothMs, 5.0));
const dcOn = computed(() => props.nodeState.dcBlock !== false);
const phaseInv = computed(() => Boolean(props.nodeState.phaseInvert));
const selectedMic = computed(() =>
  typeof props.nodeState.dev === 'string' && props.nodeState.dev.trim() ? props.nodeState.dev.trim() : globalState.mic || ''
);
const micOptions = computed(() => {
  const opts = micOptionsFor(bridge.inputDevices);
  return bridge.inputDevices.length > 0 ? withSavedDevice(opts, selectedMic.value) : opts;
});
const isLowQuality = computed(() => isLowQualityMic(bridge.inputDevices.find((dev) => dev.name === selectedMic.value)));
const micBadge = computed(() => (selectedMic.value ? selectedMic.value.split(' ').slice(0, 3).join(' ') : 'No Device'));

/** The gain card of the input and of the output differ only in the name. */
const gainSlider = (label: string): SliderSpec => ({
  id: 'val-io-gain',
  label,
  help: 'io_gain',
  value: ioVal.value,
  min: -24,
  max: 24,
  step: 0.5,
  text: `${ioVal.value} dB`,
});
const inputGain = computed(() => gainSlider('Microphone Input Gain'));
const outputGain = computed(() => gainSlider('Output Master Gain'));
const smoothing = computed<SliderSpec>(() => ({
  id: 'val-io-smooth',
  label: 'Gain Smoothing Time (Zipper Guard)',
  help: 'io_smooth',
  value: smoothMs.value,
  min: 0,
  max: 30,
  step: 0.5,
  text: `${smoothMs.value.toFixed(1)} ms`,
}));

/** The output keeps its level as 'gain', the input as 'trim'. */
function setGain(value: number): void {
  if (isOut.value) props.nodeState.gain = value;
  else props.nodeState.trim = value;
}
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner v-if="!isOut" />
    <SubTabs v-if="!isOut" :type="type" :adv="adv">
      <template #live><IoLiveMeter :is-out="isOut" /></template>
      <template #input>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Recording Input Microphone</span><HelpBtn help-key="io_mic" /></span>
            <span id="val-input-mic-badge" class="ra-param-val">{{ micBadge }}</span>
          </div>
          <select v-select-face id="input-mic-select" class="ra-param-select" @change="handleInputMicChange(val($event))">
            <option v-for="o in micOptions" :key="o.value" :value="o.value" :selected="o.value === selectedMic">{{ o.label }}</option>
          </select>
          <div v-if="isLowQuality" id="input-mic-quality" class="ra-form-hint">{{ LOW_QUALITY_MIC_HINT }}</div>
        </div>
        <ParamSlider class="ra-param-card--wide" :slider="inputGain" @change="setGain" />
        <ParamSlider v-if="adv" class="ra-param-card--wide" :slider="smoothing" @change="nodeState.gainSmoothMs = $event" />
      </template>
      <template #signal>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>5 Hz DC Offset Blocker</span><HelpBtn help-key="io_dc_block" /></span>
            <span class="ra-param-val">{{ dcOn ? 'Active' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': dcOn }" @click="applyPopupToggle('dcBlock', true)">On (5 Hz)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !dcOn }" @click="applyPopupToggle('dcBlock', false)">Off</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Polarity (180° Phase Invert)</span><HelpBtn help-key="io_polarity" /></span>
            <span class="ra-param-val">{{ phaseInv ? 'Inverted' : 'Normal (0°)' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !phaseInv }" @click="applyPopupToggle('phaseInvert', false)">Normal (0°)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': phaseInv }" @click="applyPopupToggle('phaseInvert', true)">Invert (180°)</button>
          </div>
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #live><IoLiveMeter :is-out="isOut" /></template>
      <template #routing>
        <OutputDestinationPicker />
      </template>
      <template #levels>
        <ParamSlider class="ra-param-card--wide" :slider="outputGain" @change="setGain" />
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Output Volume Cap (Ceiling)</span><HelpBtn help-key="io_cap" /></span>
            <span id="val-io-cap" class="ra-param-val">{{ outCap.toFixed(1) }} dBFS</span>
          </div>
          <input type="range" class="ra-param-slider" min="-36" max="0" step="0.5" :value="outCap" @input="nodeState.outputCap = parseFloat(val($event))">
        </div>
        <ParamSlider v-if="adv" class="ra-param-card--wide" :slider="smoothing" @change="nodeState.gainSmoothMs = $event" />
      </template>
    </SubTabs>
  </div>
</template>
