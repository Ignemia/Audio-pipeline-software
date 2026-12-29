<script setup lang="ts">
import { computed } from 'vue';
import { GATE_FLOOR_CHOICES } from '../../constants/basicChoices';
import { GateUiConstants } from '../../constants/gateUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { GATE_THRESH_MARKS } from '../../workstation/sliderScales';
import { applyPopupToggle } from '../../workstation/wsPopup';
import RaAecSoloGuardBanner from './RaAecSoloGuardBanner.vue';
import RaGateLiveCard from './RaGateLiveCard.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import RaSliderScale from './RaSliderScale.vue';
import RaSubTabs from './RaSubTabs.vue';
import { settingsOf } from '../../workstation/nodeSettings';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('gate', props.nodeState));
/** The close threshold the gate uses: never above the open one. */
const closeThresh = computed(() => Math.min(settings.value.thresh, settings.value.closeThresh));
/** A look-ahead choice in words. */
const lookaheadLabel = (ms: number): string => (ms <= 0 ? 'Off' : `${ms} ms`);

/** The level detector in use. */
const detMode = computed(() => settings.value.detectMode);

/** A frequency in whole hertz. */
const formatWholeHz = (value: number): string => `${Math.round(value)} Hz`;

/** Three cards in one row: a small window has no room for the value beside the name. */
const sidechainSliders = computed(() => [
  nodeSlider(settings.value, { id: 'ra-val-gate-rms-win', label: 'RMS Integration Window', help: 'gate_rms_window', key: 'rmsWindowMs', ...GateUiConstants.RMS_WINDOW_SLIDER, isTextBelow: true }, (value) => `${value.toFixed(1)} ms`),
  nodeSlider(settings.value, { id: 'ra-val-gate-sc-hpf', label: 'Sidechain High-Pass', help: 'gate_sc_hpf', key: 'sidechainHpfHz', ...GateUiConstants.SIDECHAIN_HPF_SLIDER, isTextBelow: true }, formatWholeHz),
  nodeSlider(settings.value, { id: 'ra-val-gate-sc-lpf', label: 'Sidechain Low-Pass', help: 'gate_sc_lpf', key: 'sidechainLpfHz', ...GateUiConstants.SIDECHAIN_LPF_SLIDER, isTextBelow: true }, formatWholeHz),
]);

const lookaheadChoices = GateUiConstants.BASIC_LOOKAHEAD_CHOICES_MS.map((value) => ({ value, label: lookaheadLabel(value) }));

/** In Basic the close level follows the open level. */
function onBasicThresh(thresh: number): void {
  props.nodeState.thresh = thresh;
  props.nodeState.closeThresh = Math.max(GateUiConstants.MIN_THRESH_DB, settings.value.thresh - GateUiConstants.BASIC_HYSTERESIS_DB);
}
</script>

<template>
  <div class="ra-param-grid">
    <RaAecSoloGuardBanner />
    <RaSubTabs v-if="!adv" :type="type" :adv="adv">
      <template #live><RaGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #main>
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-thresh', inputId: 'ra-slider-gate-thresh', label: 'Noise Sensitivity (Threshold)',
          help: 'gate_thresh', value: settings.thresh, ...GateUiConstants.BASIC_THRESH_SLIDER,
          text: `${settings.thresh.toFixed(1)} dB`
        }" @change="onBasicThresh($event)">
          <RaSliderScale :marks="GATE_THRESH_MARKS" />
        </RaParamSlider>
        <RaParamChoice class="ra-param-card--wide" label="Level when closed" help="gate_floor" layout="roomy" is-two-line
          :options="GATE_FLOOR_CHOICES" :value="settings.floor" @change="applyPopupToggle('floor', $event)" />
        <RaParamChoice class="ra-param-card--wide" label="Look-ahead" help="gate_lookahead" text-id="ra-val-gate-lookahead"
          :text="lookaheadLabel(settings.lookaheadMs)" layout="roomy" :options="lookaheadChoices" :value="settings.lookaheadMs"
          @change="applyPopupToggle('lookaheadMs', $event)" />
      </template>
    </RaSubTabs>
    <RaSubTabs v-else :type="type" :adv="adv">
      <template #live><RaGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #levels>
        <RaParamSlider :slider="{
          id: 'ra-val-thresh', inputId: 'ra-slider-gate-thresh', label: 'Open Threshold', help: 'gate_thresh',
          value: settings.thresh, ...GateUiConstants.THRESH_SLIDER, text: `${settings.thresh.toFixed(1)} dB`
        }" @change="nodeState.thresh = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-close-thresh', inputId: 'ra-slider-gate-close-thresh', label: 'Close Threshold',
          help: 'gate_close_thresh', value: closeThresh, ...GateUiConstants.THRESH_SLIDER, max: settings.thresh,
          text: `${closeThresh.toFixed(1)} dB`
        }" @change="nodeState.closeThresh = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-floor', label: 'Level when closed', help: 'gate_floor', value: settings.floor,
          ...GateUiConstants.FLOOR_SLIDER, text: `${settings.floor} dB`
        }" @change="nodeState.floor = $event" />
        <RaParamChoice label="Auto Floor Guard (Anti-Latch)" help="gate_auto_floor"
          :text="settings.autoFloorMargin !== false ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Safe Guard)' }, { value: false, label: 'Off (Fixed)' }]"
          :value="settings.autoFloorMargin !== false" @change="applyPopupToggle('autoFloorMargin', $event)" />
      </template>
      <template #timing>
        <RaParamSlider :slider="{
          id: 'ra-val-attack', label: 'Attack Time', help: 'gate_attack', value: settings.attack,
          ...GateUiConstants.ATTACK_SLIDER, text: `${settings.attack.toFixed(1)} ms`
        }" @change="nodeState.attack = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-gate-lookahead-adv', label: 'Look-ahead', help: 'gate_lookahead',
          value: settings.lookaheadMs, ...GateUiConstants.LOOKAHEAD_SLIDER,
          text: `${settings.lookaheadMs.toFixed(1)} ms`
        }" @change="nodeState.lookaheadMs = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-hold', label: 'Hold Duration', help: 'gate_hold', value: settings.hold,
          ...GateUiConstants.HOLD_SLIDER, text: `${settings.hold} ms`
        }" @change="nodeState.hold = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-release', label: 'Release Time', help: 'gate_release', value: settings.release,
          ...GateUiConstants.RELEASE_SLIDER, text: `${settings.release} ms`
        }" @change="nodeState.release = $event" />
      </template>
      <template #detection>
        <RaParamChoice label="Level Detector Mode" help="comp_detect_mode" :text="detMode" layout="detect" is-two-line
          :options="[{ value: GateUiConstants.DETECT_MODE_RMS, label: 'RMS Envelope (Vocal Smooth)' }, { value: GateUiConstants.DETECT_MODE_PEAK, label: 'Peak Detector (Transient Fast)' }]"
          :value="detMode" @change="applyPopupToggle('detectMode', $event)" />
        <RaParamChoice label="Sidechain Voice Bandpass" help="gate_sidechain"
          :text="settings.sidechainEnabled !== false ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Bandpass)' }, { value: false, label: 'Off (Fullband)' }]"
          :value="settings.sidechainEnabled !== false" @change="applyPopupToggle('sidechainEnabled', $event)" />
        <div class="ra-gate-sidechain">
          <RaParamSlider v-for="slider in sidechainSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        </div>
      </template>
    </RaSubTabs>
  </div>
</template>
