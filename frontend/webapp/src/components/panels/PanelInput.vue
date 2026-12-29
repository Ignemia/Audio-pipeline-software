<script setup lang="ts">
// The dialog of the microphone: which one records, its gain and its conditioning.
import { computed } from 'vue';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { audioDevices } from '../../workstation/audioDevices';
import { isLowQualityMic, micOptionsFor } from '../../workstation/micOptions';
import { handleInputMicChange } from '../../workstation/micInputDialog';
import { applyPopupToggle } from '../../workstation/wsPopup';
import { outputRouting } from '../../workstation/wsOutputRouting';
import { globalState } from '../../workstation/wsState';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import HelpBtn from './HelpBtn.vue';
import IoLiveMeter from './IoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();

const dcOn = computed(() => props.nodeState.dcBlock !== false);
const phaseInv = computed(() => Boolean(props.nodeState.phaseInvert));
const selectedMic = computed(() =>
  typeof props.nodeState.dev === 'string' && props.nodeState.dev.trim() ? props.nodeState.dev.trim() : globalState.mic || ''
);
const micOptions = computed(() => micOptionsFor(audioDevices.inputDevices, selectedMic.value, outputRouting.devicesRead));
const isLowQuality = computed(() => isLowQualityMic(audioDevices.inputDevices.find((dev) => dev.name === selectedMic.value)));
const micBadge = computed(() => (selectedMic.value ? selectedMic.value.split(' ').slice(0, 3).join(' ') : 'No Device'));
const gain = computed(() => gainSlider('Microphone Input Gain', num(props.nodeState.trim, 0.0)));
const smoothing = computed(() => smoothingSlider(num(props.nodeState.gainSmoothMs, 5.0)));
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner />
    <SubTabs :type="type" :adv="adv">
      <template #live><IoLiveMeter node-id="input" :adv="adv" :is-dc-blocked="dcOn" /></template>
      <template #input>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Recording Input Microphone</span><HelpBtn help-key="io_mic" /></span>
            <span id="val-input-mic-badge" class="ra-param-val">{{ micBadge }}</span>
          </div>
          <select v-select-face aria-label="Recording Input Microphone" id="input-mic-select" class="ra-param-select" @change="handleInputMicChange(inputValue($event))">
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
          <div class="ra-seg-options" role="group" aria-label="5 Hz DC Offset Blocker">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': dcOn }" :aria-pressed="dcOn" @click="applyPopupToggle('dcBlock', true)">On (5 Hz)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !dcOn }" :aria-pressed="!dcOn" @click="applyPopupToggle('dcBlock', false)">Off</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Polarity (180° Phase Invert)</span><HelpBtn help-key="io_polarity" /></span>
            <span class="ra-param-val">{{ phaseInv ? 'Inverted' : 'Normal (0°)' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Polarity (180° Phase Invert)">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !phaseInv }" :aria-pressed="!phaseInv" @click="applyPopupToggle('phaseInvert', false)">Normal (0°)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': phaseInv }" :aria-pressed="phaseInv" @click="applyPopupToggle('phaseInvert', true)">Invert (180°)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
