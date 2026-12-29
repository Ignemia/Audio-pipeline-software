<script setup lang="ts">
import { ANC_REFERENCE_MICS } from '../../constants/ancChoices';
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { applyPopupToggle, setNodeConfigMode } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';
import { numberOr } from '../../workstation/apiValues';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The name of the saved reference microphone. */
const deviceName = (): string => String(props.nodeState.dev ?? '');
/** The delay compensation in samples at the app's rate. */
const delaySamples = (): number => Math.round(numberOr(props.nodeState.delayComp) * AncUiConstants.SAMPLES_PER_MS);
/** How far apart the microphones are for the delay compensation to fit, in centimetres. */
const spacingCm = (): number => numberOr(props.nodeState.delayComp) * AncUiConstants.SOUND_CM_PER_MS;
/** Write a slider's number into the node. */
function setNum(key: string, value: number): void {
  props.nodeState[key] = value;
}
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #source>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ambient Noise Reference Microphone</span><HelpBtn help-key="anc_input_dev" /></span>
          </div>
          <select v-select-face aria-label="Ambient Noise Reference Microphone" class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option v-for="mic in ANC_REFERENCE_MICS" :key="mic.value" :value="mic.value" :selected="deviceName().includes(mic.match)">{{ mic.label }}</option>
          </select>
        </div>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-ancin-trim', label: 'Ambient Gain Trim', help: 'anc_input_trim', value: numberOr(nodeState.trim),
          ...AncUiConstants.TRIM_SLIDER, text: `${signedText(numberOr(nodeState.trim))} dB`
        }" @change="setNum('trim', $event)" />
      </template>
      <template #alignment>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-ancin-delay', label: 'Physical Delay Compensation', help: 'anc_input_delay',
          value: numberOr(nodeState.delayComp), ...AncUiConstants.DELAY_COMP_SLIDER,
          text: `${numberOr(nodeState.delayComp).toFixed(1)} ms`
        }" @change="setNum('delayComp', $event)">
          <div class="ra-form-hint ra-param-note">
            Est. Mic Spacing: <strong id="val-ancin-dist" class="ra-param-note__value">{{ (spacingCm() / 100).toFixed(2) }}m (~{{ Math.round(spacingCm()) }}cm)</strong>
          </div>
        </ParamSlider>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Polarity Inversion</span><HelpBtn help-key="anc_polarity" /></span>
            <span class="ra-param-val">{{ nodeState.phaseInvert ? '180° Inverted' : '0° Normal' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Polarity Inversion">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !nodeState.phaseInvert }" :aria-pressed="!nodeState.phaseInvert" @click="applyPopupToggle('phaseInvert', false)">0° In-Phase (Standard)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.phaseInvert }" :aria-pressed="Boolean(nodeState.phaseInvert)" @click="applyPopupToggle('phaseInvert', true)">180° Inverted (Hardware Reversal)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #device>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Hardware Sensor Device</span><HelpBtn help-key="anc_device" /></span>
          </div>
          <select v-select-face aria-label="Hardware Sensor Device" class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option v-for="mic in ANC_REFERENCE_MICS" :key="mic.value" :value="mic.value" :selected="deviceName().includes(mic.match)">{{ mic.shortLabel }}</option>
          </select>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ring Buffer Length</span><HelpBtn help-key="anc_buffer" /></span>
          </div>
          <select v-select-face aria-label="Ring Buffer Length" class="ra-form-select" @change="nodeState.bufferLen = ($event.target as HTMLSelectElement).value">
            <option value="128">128 Samples (2.67 ms) — Ultra-Low Jitter</option>
            <option value="256" selected>256 Samples (5.33 ms) — Balanced</option>
            <option value="512">512 Samples (10.67 ms) — Safe</option>
          </select>
        </div>
      </template>
      <template #signal>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ambient Pre-Filter Rumble Cut</span><HelpBtn help-key="anc_prefilter" /></span>
          </div>
          <select v-select-face aria-label="Ambient Pre-Filter Rumble Cut" class="ra-form-select" @change="nodeState.preFilter = ($event.target as HTMLSelectElement).value">
            <option value="none">Flat / No Cut</option>
            <option value="40hz" selected>40 Hz Low-Cut (Sub-sonic Rumble)</option>
            <option value="80hz">80 Hz Low-Cut (Eliminate Handling Thumps)</option>
          </select>
        </div>
        <ParamSlider :slider="{
          id: 'val-ancin-spl', label: 'Exact Fine Delay (Samples)', help: 'anc_fine_delay', value: delaySamples(),
          ...AncUiConstants.DELAY_SAMPLES_SLIDER, text: `${delaySamples()} spl`
        }" @change="nodeState.delayComp = $event / AncUiConstants.SAMPLES_PER_MS" />
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>DC Offset Removal</span><HelpBtn help-key="anc_dc" /></span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="DC Offset Removal">
            <button class="ra-seg-opt-btn is-active" @click="setNodeConfigMode('adv')">Enabled (Highpass 5Hz)</button>
            <button class="ra-seg-opt-btn" @click="setNodeConfigMode('adv')">Disabled</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
