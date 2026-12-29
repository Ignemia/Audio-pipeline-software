<script setup lang="ts">
// The dialog of the microphone: which one records, its gain and its conditioning.
import { computed } from 'vue';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { withSavedDevice } from '../../workstation/deviceOptions';
import { isLowQualityMic, micOptionsFor } from '../../workstation/micOptions';
import { applyPopupToggle, handleInputMicChange } from '../../workstation/wsPopup';
import { bridge, globalState } from '../../workstation/wsState';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import HelpBtn from './HelpBtn.vue';
import IoLiveMeter from './IoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;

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
const gain = computed(() => gainSlider('Microphone Input Gain', num(props.nodeState.trim, 0.0)));
const smoothing = computed(() => smoothingSlider(num(props.nodeState.gainSmoothMs, 5.0)));
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner />
    <SubTabs :type="type" :adv="adv">
      <template #live><IoLiveMeter node-id="input" /></template>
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
        <ParamSlider class="ra-param-card--wide" :slider="gain" @change="nodeState.trim = $event" />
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
  </div>
</template>
