<script setup lang="ts">
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { applyPopupToggle, setNodeConfigMode } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** A node value as a number; 0 without one. */
const toNumber = (value: unknown): number => Number(value ?? 0);
/** The name of the saved reference microphone. */
const deviceName = (): string => String(props.nodeState.dev ?? '');
/** The delay compensation in samples at the app's rate. */
const delaySamples = (): number => Math.round(toNumber(props.nodeState.delayComp) * AncUiConstants.SAMPLES_PER_MS);
/** How far apart the microphones are for the delay compensation to fit, in centimetres. */
const spacingCm = (): number => toNumber(props.nodeState.delayComp) * AncUiConstants.SOUND_CM_PER_MS;
/** Write a slider's number into the node. */
function setNum(key: string, event: Event): void {
  props.nodeState[key] = parseFloat((event.target as HTMLInputElement).value);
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
          <select v-select-face class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option value="Realtek Audio (Rear Ambient Mic)" :selected="deviceName().includes('Realtek')">Realtek Audio (Rear Desk Mic facing room)</option>
            <option value="HD Webcam Mic (Room Sensor)" :selected="deviceName().includes('Webcam')">HD Webcam Mic (Directed away from user)</option>
            <option value="Headset Ambient Capsule" :selected="deviceName().includes('Headset')">Headset Exterior Ambient Capsule (Ear-Cup)</option>
            <option value="Secondary USB Mic" :selected="deviceName().includes('Secondary')">Secondary USB Condenser Mic (Room Reference)</option>
          </select>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ambient Gain Trim</span><HelpBtn help-key="anc_input_trim" /></span>
            <span id="val-ancin-trim" class="ra-param-val">{{ signedText(toNumber(nodeState.trim)) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" min="-24" max="18" step="0.5" :value="nodeState.trim" @input="setNum('trim', $event)">
        </div>
      </template>
      <template #alignment>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Physical Delay Compensation</span><HelpBtn help-key="anc_input_delay" /></span>
            <span id="val-ancin-delay" class="ra-param-val">{{ toNumber(nodeState.delayComp).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" :max="AncUiConstants.MAX_DELAY_COMP_MS" step="0.1" :value="nodeState.delayComp" @input="setNum('delayComp', $event)">
          <div class="ra-form-hint ra-param-note">
            Est. Mic Spacing: <strong id="val-ancin-dist" class="ra-param-note__value">{{ (spacingCm() / 100).toFixed(2) }}m (~{{ Math.round(spacingCm()) }}cm)</strong>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Polarity Inversion</span><HelpBtn help-key="anc_polarity" /></span>
            <span class="ra-param-val">{{ nodeState.phaseInvert ? '180° Inverted' : '0° Normal' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !nodeState.phaseInvert }" @click="applyPopupToggle('phaseInvert', false)">0° In-Phase (Standard)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.phaseInvert }" @click="applyPopupToggle('phaseInvert', true)">180° Inverted (Hardware Reversal)</button>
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
          <select v-select-face class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option value="Realtek Audio (Rear Ambient Mic)" :selected="deviceName().includes('Realtek')">Realtek Audio (Rear Desk Mic)</option>
            <option value="HD Webcam Mic (Room Sensor)" :selected="deviceName().includes('Webcam')">HD Webcam Mic (Room Sensor)</option>
            <option value="Headset Ambient Capsule" :selected="deviceName().includes('Headset')">Headset Exterior Ambient Capsule</option>
          </select>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ring Buffer Length</span><HelpBtn help-key="anc_buffer" /></span>
          </div>
          <select v-select-face class="ra-form-select" @change="nodeState.bufferLen = ($event.target as HTMLSelectElement).value">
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
          <select v-select-face class="ra-form-select" @change="nodeState.preFilter = ($event.target as HTMLSelectElement).value">
            <option value="none">Flat / No Cut</option>
            <option value="40hz" selected>40 Hz Low-Cut (Sub-sonic Rumble)</option>
            <option value="80hz">80 Hz Low-Cut (Eliminate Handling Thumps)</option>
          </select>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Exact Fine Delay (Samples)</span><HelpBtn help-key="anc_fine_delay" /></span>
            <span id="val-ancin-spl" class="ra-param-val">{{ delaySamples() }} spl</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" :max="AncUiConstants.MAX_DELAY_COMP_MS * AncUiConstants.SAMPLES_PER_MS" step="1" :value="delaySamples()"
            @input="nodeState.delayComp = parseInt(($event.target as HTMLInputElement).value) / AncUiConstants.SAMPLES_PER_MS">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>DC Offset Removal</span><HelpBtn help-key="anc_dc" /></span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn is-active" @click="setNodeConfigMode('adv')">Enabled (Highpass 5Hz)</button>
            <button class="ra-seg-opt-btn" @click="setNodeConfigMode('adv')">Disabled</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
