<script setup lang="ts">
import { computed } from 'vue';
import { GATE_FLOOR_CHOICES } from '../../constants/basicChoices';
import { GateUiConstants } from '../../constants/gateUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { GATE_THRESH_MARKS } from '../../workstation/sliderScales';
import { applyPopupToggle } from '../../workstation/wsPopup';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import GateLiveCard from './GateLiveCard.vue';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import SliderScale from './SliderScale.vue';
import SubTabs from './SubTabs.vue';
import { settingsOf } from '../../workstation/nodeSettings';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('gate', props.nodeState));
// Plan 13-001c: mirrors GateConstants Basic look-ahead choices (0 = Off).
const LOOKAHEAD_BASIC_MS = [0, 5, 10, 20, 40];
/** A look-ahead choice in words. */
const lookaheadLabel = (ms: number): string => (ms <= 0 ? 'Off' : `${ms} ms`);

/** The level detector in use. */
const detMode = computed(() => settings.value.detectMode);

/** A frequency in whole hertz. */
const formatWholeHz = (value: number): string => `${Math.round(value)} Hz`;

const sidechainSliders = computed(() => [
  nodeSlider(settings.value, { id: 'val-gate-rms-win', label: 'RMS Integration Window', help: 'gate_rms_window', key: 'rmsWindowMs', ...GateUiConstants.RMS_WINDOW_SLIDER }, (value) => `${value.toFixed(1)} ms`),
  nodeSlider(settings.value, { id: 'val-gate-sc-hpf', label: 'Sidechain High-Pass', help: 'gate_sc_hpf', key: 'sidechainHpfHz', ...GateUiConstants.SIDECHAIN_HPF_SLIDER }, formatWholeHz),
  nodeSlider(settings.value, { id: 'val-gate-sc-lpf', label: 'Sidechain Low-Pass', help: 'gate_sc_lpf', key: 'sidechainLpfHz', ...GateUiConstants.SIDECHAIN_LPF_SLIDER }, formatWholeHz),
]);

/** In Basic the close level follows the open level. */
function onBasicThresh(thresh: number): void {
  props.nodeState.thresh = thresh;
  props.nodeState.closeThresh = Math.max(GateUiConstants.MIN_THRESH_DB, settings.value.thresh - GateUiConstants.BASIC_HYSTERESIS_DB);
}
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner />
    <SubTabs v-if="!adv" :type="type" :adv="adv">
      <template #live><GateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #main>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-thresh', inputId: 'slider-gate-thresh', label: 'Noise Sensitivity (Threshold)',
          help: 'gate_thresh', value: settings.thresh, ...GateUiConstants.BASIC_THRESH_SLIDER,
          text: `${settings.thresh.toFixed(1)} dB`
        }" @change="onBasicThresh($event)">
          <SliderScale :marks="GATE_THRESH_MARKS" />
        </ParamSlider>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Muting Style</span><HelpBtn help-key="gate_floor" /></span>
          </div>
          <div class="ra-seg-options ra-seg-options--roomy" role="group" aria-label="Muting Style">
            <button v-for="choice in GATE_FLOOR_CHOICES" :key="choice.value" class="ra-seg-opt-btn ra-two-line"
              :class="{ 'is-active': settings.floor === choice.value }" :aria-pressed="settings.floor === choice.value" @click="applyPopupToggle('floor', choice.value)"><ChipLabel :text="choice.label" /></button>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Pre-Open (Lookahead)</span><HelpBtn help-key="gate_lookahead" /></span>
            <span id="val-gate-lookahead" class="ra-param-val">{{ lookaheadLabel(settings.lookaheadMs) }}</span>
          </div>
          <div class="ra-seg-options ra-seg-options--roomy" role="group" aria-label="Pre-Open (Lookahead)">
            <button v-for="ms in LOOKAHEAD_BASIC_MS" :key="ms" class="ra-seg-opt-btn" :class="{ 'is-active': settings.lookaheadMs === ms }" :aria-pressed="settings.lookaheadMs === ms" @click="applyPopupToggle('lookaheadMs', ms)">{{ lookaheadLabel(ms) }}</button>
          </div>
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #live><GateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #levels>
        <ParamSlider :slider="{
          id: 'val-thresh', inputId: 'slider-gate-thresh', label: 'Open Threshold', help: 'gate_thresh',
          value: settings.thresh, ...GateUiConstants.THRESH_SLIDER, text: `${settings.thresh.toFixed(1)} dB`
        }" @change="nodeState.thresh = $event" />
        <ParamSlider :slider="{
          id: 'val-close-thresh', inputId: 'slider-gate-close-thresh', label: 'Close Threshold',
          help: 'gate_close_thresh', value: settings.closeThresh, ...GateUiConstants.THRESH_SLIDER,
          text: `${settings.closeThresh.toFixed(1)} dB`
        }" @change="nodeState.closeThresh = $event" />
        <ParamSlider :slider="{
          id: 'val-floor', label: 'Floor Attenuation', help: 'gate_floor', value: settings.floor,
          ...GateUiConstants.FLOOR_SLIDER, text: `${settings.floor} dB`
        }" @change="nodeState.floor = $event" />
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Auto Floor Guard (Anti-Latch)</span><HelpBtn help-key="gate_auto_floor" /></span>
            <span class="ra-param-val">{{ settings.autoFloorMargin !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Auto Floor Guard (Anti-Latch)">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.autoFloorMargin !== false }" :aria-pressed="settings.autoFloorMargin !== false" @click="applyPopupToggle('autoFloorMargin', true)">On (Safe Guard)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.autoFloorMargin === false }" :aria-pressed="settings.autoFloorMargin === false" @click="applyPopupToggle('autoFloorMargin', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-attack', label: 'Attack Time', help: 'gate_attack', value: settings.attack,
          ...GateUiConstants.ATTACK_SLIDER, text: `${settings.attack.toFixed(1)} ms`
        }" @change="nodeState.attack = $event" />
        <ParamSlider :slider="{
          id: 'val-gate-lookahead-adv', label: 'Pre-Open (Lookahead)', help: 'gate_lookahead',
          value: settings.lookaheadMs, ...GateUiConstants.LOOKAHEAD_SLIDER,
          text: `${settings.lookaheadMs.toFixed(1)} ms`
        }" @change="nodeState.lookaheadMs = $event" />
        <ParamSlider :slider="{
          id: 'val-hold', label: 'Hold Duration', help: 'gate_hold', value: settings.hold,
          ...GateUiConstants.HOLD_SLIDER, text: `${settings.hold} ms`
        }" @change="nodeState.hold = $event" />
        <ParamSlider :slider="{
          id: 'val-release', label: 'Release Time', help: 'gate_release', value: settings.release,
          ...GateUiConstants.RELEASE_SLIDER, text: `${settings.release} ms`
        }" @change="nodeState.release = $event" />
      </template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Level Detector Mode</span><HelpBtn help-key="comp_detect_mode" /></span>
            <span class="ra-param-val">{{ detMode }}</span>
          </div>
          <div class="ra-seg-options ra-seg-options--detect" role="group" aria-label="Level Detector Mode">
            <button class="ra-seg-opt-btn ra-two-line" :class="{ 'is-active': detMode === GateUiConstants.DETECT_MODE_RMS }" :aria-pressed="detMode === GateUiConstants.DETECT_MODE_RMS" @click="applyPopupToggle('detectMode', GateUiConstants.DETECT_MODE_RMS)"><ChipLabel text="RMS Envelope (Vocal Smooth)" /></button>
            <button class="ra-seg-opt-btn ra-two-line" :class="{ 'is-active': detMode === GateUiConstants.DETECT_MODE_PEAK }" :aria-pressed="detMode === GateUiConstants.DETECT_MODE_PEAK" @click="applyPopupToggle('detectMode', GateUiConstants.DETECT_MODE_PEAK)"><ChipLabel text="Peak Detector (Transient Fast)" /></button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Sidechain Voice Bandpass</span><HelpBtn help-key="gate_sidechain" /></span>
            <span class="ra-param-val">{{ settings.sidechainEnabled !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Sidechain Voice Bandpass">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.sidechainEnabled !== false }" :aria-pressed="settings.sidechainEnabled !== false" @click="applyPopupToggle('sidechainEnabled', true)">On (Bandpass)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.sidechainEnabled === false }" :aria-pressed="settings.sidechainEnabled === false" @click="applyPopupToggle('sidechainEnabled', false)">Off (Fullband)</button>
          </div>
        </div>
        <div class="ra-gate-sidechain-row">
          <ParamSlider v-for="slider in sidechainSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        </div>
      </template>
    </SubTabs>
  </div>
</template>
