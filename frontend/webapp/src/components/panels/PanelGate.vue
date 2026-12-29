<script setup lang="ts">
import { computed } from 'vue';
import { GATE_FLOOR_CHOICES } from '../../constants/basicChoices';
import { GateUiConstants } from '../../constants/gateUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { applyPopupToggle } from '../../workstation/wsPopup';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import GateLiveCard from './GateLiveCard.vue';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import SubTabs from './SubTabs.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** A node value as a number; the fallback without one. */
const n = (v: unknown, d = 0): number => (v === undefined || v === null ? d : Number(v));
/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
// Plan 13-001c: mirrors GateConstants Basic look-ahead choices (0 = Off).
const LOOKAHEAD_BASIC_MS = [0, 5, 10, 20, 40];
/** A look-ahead choice in words. */
const lookaheadLabel = (ms: number): string => (ms <= 0 ? 'Off' : `${ms} ms`);

/** The level detector in use; RMS while the state names none. */
const detMode = computed(() => props.nodeState.detectMode || GateUiConstants.DETECT_MODE_RMS);

/** A frequency in whole hertz. */
const formatWholeHz = (value: number): string => `${Math.round(value)} Hz`;

const sidechainSliders = computed(() => [
  nodeSlider(props.nodeState, { id: 'val-gate-rms-win', label: 'RMS Integration Window', help: 'gate_rms_window', key: 'rmsWindowMs', ...GateUiConstants.RMS_WINDOW_SLIDER }, 15, (value) => `${value.toFixed(1)} ms`),
  nodeSlider(props.nodeState, { id: 'val-gate-sc-hpf', label: 'Sidechain High-Pass', help: 'gate_sc_hpf', key: 'sidechainHpfHz', ...GateUiConstants.SIDECHAIN_HPF_SLIDER }, 250, formatWholeHz),
  nodeSlider(props.nodeState, { id: 'val-gate-sc-lpf', label: 'Sidechain Low-Pass', help: 'gate_sc_lpf', key: 'sidechainLpfHz', ...GateUiConstants.SIDECHAIN_LPF_SLIDER }, 4500, formatWholeHz),
]);

/** In Basic the close level follows the open level. */
function onBasicThresh(ev: Event): void {
  props.nodeState.thresh = parseFloat(val(ev));
  props.nodeState.closeThresh = Math.max(GateUiConstants.MIN_THRESH_DB, Number(props.nodeState.thresh) - GateUiConstants.BASIC_HYSTERESIS_DB);
}
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner />
    <SubTabs v-if="!adv" :type="type" :adv="adv">
      <template #live><GateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #main>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Noise Sensitivity (Threshold)</span><HelpBtn help-key="gate_thresh" /></span>
            <span id="val-thresh" class="ra-param-val">{{ n(nodeState.thresh).toFixed(1) }} dB</span>
          </div>
          <input id="slider-gate-thresh" type="range" class="ra-param-slider" v-bind="GateUiConstants.BASIC_THRESH_SLIDER" :value="nodeState.thresh" @input="onBasicThresh">
          <div class="ra-param-scale">
            <span>Quiet Room (-54 dB)</span>
            <span>Normal (-48 dB)</span>
            <span>Noisy Room (-30 dB)</span>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Muting Style</span><HelpBtn help-key="gate_floor" /></span>
          </div>
          <div class="ra-seg-options ra-seg-options--roomy">
            <button v-for="choice in GATE_FLOOR_CHOICES" :key="choice.value" class="ra-seg-opt-btn ra-two-line"
              :class="{ 'is-active': nodeState.floor === choice.value }" @click="applyPopupToggle('floor', choice.value)"><ChipLabel :text="choice.label" /></button>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Pre-Open (Lookahead)</span><HelpBtn help-key="gate_lookahead" /></span>
            <span id="val-gate-lookahead" class="ra-param-val">{{ lookaheadLabel(n(nodeState.lookaheadMs)) }}</span>
          </div>
          <div class="ra-seg-options ra-seg-options--roomy">
            <button v-for="ms in LOOKAHEAD_BASIC_MS" :key="ms" class="ra-seg-opt-btn" :class="{ 'is-active': n(nodeState.lookaheadMs) === ms }" @click="applyPopupToggle('lookaheadMs', ms)">{{ lookaheadLabel(ms) }}</button>
          </div>
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #live><GateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #levels>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Open Threshold</span><HelpBtn help-key="gate_thresh" /></span>
            <span id="val-thresh" class="ra-param-val">{{ n(nodeState.thresh).toFixed(1) }} dB</span>
          </div>
          <input id="slider-gate-thresh" type="range" class="ra-param-slider" v-bind="GateUiConstants.THRESH_SLIDER" :value="nodeState.thresh" @input="nodeState.thresh = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Hysteresis</span><HelpBtn help-key="gate_close_thresh" /></span>
            <span id="val-close-thresh" class="ra-param-val">{{ n(nodeState.closeThresh).toFixed(1) }} dB</span>
          </div>
          <input id="slider-gate-close-thresh" type="range" class="ra-param-slider" v-bind="GateUiConstants.THRESH_SLIDER" :value="nodeState.closeThresh" @input="nodeState.closeThresh = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Floor Attenuation</span><HelpBtn help-key="gate_floor" /></span>
            <span id="val-floor" class="ra-param-val">{{ nodeState.floor }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" v-bind="GateUiConstants.FLOOR_SLIDER" :value="nodeState.floor" @input="nodeState.floor = parseInt(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Auto Floor Guard (Anti-Latch)</span><HelpBtn help-key="gate_auto_floor" /></span>
            <span class="ra-param-val">{{ nodeState.autoFloorMargin !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoFloorMargin !== false }" @click="applyPopupToggle('autoFloorMargin', true)">On (Safe Guard)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoFloorMargin === false }" @click="applyPopupToggle('autoFloorMargin', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Attack Time</span><HelpBtn help-key="gate_attack" /></span>
            <span id="val-attack" class="ra-param-val">{{ n(nodeState.attack).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" v-bind="GateUiConstants.ATTACK_SLIDER" :value="nodeState.attack" @input="nodeState.attack = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Pre-Open (Lookahead)</span><HelpBtn help-key="gate_lookahead" /></span>
            <span id="val-gate-lookahead-adv" class="ra-param-val">{{ n(nodeState.lookaheadMs).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" v-bind="GateUiConstants.LOOKAHEAD_SLIDER" :value="n(nodeState.lookaheadMs)" @input="nodeState.lookaheadMs = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Hold Duration</span><HelpBtn help-key="gate_hold" /></span>
            <span id="val-hold" class="ra-param-val">{{ nodeState.hold }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" v-bind="GateUiConstants.HOLD_SLIDER" :value="nodeState.hold" @input="nodeState.hold = parseInt(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn help-key="gate_release" /></span>
            <span id="val-release" class="ra-param-val">{{ nodeState.release }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" v-bind="GateUiConstants.RELEASE_SLIDER" :value="nodeState.release" @input="nodeState.release = parseInt(val($event))">
        </div>
      </template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Level Detector Mode</span><HelpBtn help-key="comp_detect_mode" /></span>
            <span class="ra-param-val">{{ detMode }}</span>
          </div>
          <div class="ra-seg-options ra-seg-options--detect">
            <button class="ra-seg-opt-btn ra-two-line" :class="{ 'is-active': detMode === GateUiConstants.DETECT_MODE_RMS }" @click="applyPopupToggle('detectMode', GateUiConstants.DETECT_MODE_RMS)"><ChipLabel text="RMS Envelope (Vocal Smooth)" /></button>
            <button class="ra-seg-opt-btn ra-two-line" :class="{ 'is-active': detMode === GateUiConstants.DETECT_MODE_PEAK }" @click="applyPopupToggle('detectMode', GateUiConstants.DETECT_MODE_PEAK)"><ChipLabel text="Peak Detector (Transient Fast)" /></button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Sidechain Voice Bandpass</span><HelpBtn help-key="gate_sidechain" /></span>
            <span class="ra-param-val">{{ nodeState.sidechainEnabled !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.sidechainEnabled !== false }" @click="applyPopupToggle('sidechainEnabled', true)">On (Bandpass)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.sidechainEnabled === false }" @click="applyPopupToggle('sidechainEnabled', false)">Off (Fullband)</button>
          </div>
        </div>
        <div class="ra-gate-sidechain-row">
          <ParamSlider v-for="slider in sidechainSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        </div>
      </template>
    </SubTabs>
  </div>
</template>
