<script setup lang="ts">
import { ref } from 'vue';
import { ANC_FILTER_BANDS } from '../../constants/ancChoices';
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';
import { inputValue } from '../../workstation/inputEvents';
import { numberOr } from '../../workstation/apiValues';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
const alpha = ref(1.4);
/** A node value as a text; empty without one. */
const str = (v: unknown): string => String(v ?? '');

/** The strength also sets how deep the filter cuts. */
function onStrength(strength: number): void {
  props.nodeState.strength = strength;
  props.nodeState.depthDb = -(strength * 0.25).toFixed(1);
}
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-anc-diagram-card">
      <div class="ra-anc-diagram-flow">
        <div class="ra-anc-flow-in ra-main-in">
          <span class="ra-anc-flow-badge">{{ adv ? 'CH 1' : 'INPUT 1' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Primary Vocal' : 'Main Mic' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'x(t) Signal' : 'Voice + Room Noise' }}</span>
        </div>
        <div class="ra-anc-flow-math">−</div>
        <div class="ra-anc-flow-in ra-anc-in">
          <span class="ra-anc-flow-badge">{{ adv ? 'CH 2' : 'INPUT 2' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Noise Reference' : 'ANC Aux Mic' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'd(t) Signal' : 'Ambient Noise Reference' }}</span>
        </div>
        <div class="ra-anc-flow-math">=</div>
        <div class="ra-anc-flow-out">
          <span class="ra-anc-flow-badge">{{ adv ? 'RES' : 'OUTPUT' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Cleaned Error e(t)' : 'Subtracted Vocal' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'y(t) = x(t) - W^T d(t)' : 'Acoustically Cleaned Voice' }}</span>
        </div>
      </div>
    </div>

    <SubTabs v-if="!adv" :type="type" :adv="adv">
      <template #cancellation>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-anc-depth', label: 'Active Cancellation Depth (Strength)', help: 'anc_filter_strength',
          value: numberOr(nodeState.strength), ...AncUiConstants.STRENGTH_SLIDER,
          text: `${nodeState.strength}% (${numberOr(nodeState.depthDb).toFixed(1)} dB)`
        }" @change="onStrength($event)">
          <div class="ra-param-scale">
            <span>Subtle (-6 dB)</span>
            <span>Balanced (-18 dB)</span>
            <span>Maximum (-25 dB)</span>
          </div>
        </ParamSlider>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Cancellation Frequency Range</span><HelpBtn help-key="anc_band" /></span>
          </div>
          <select v-select-face aria-label="Cancellation Frequency Range" class="ra-form-select" @change="nodeState.filterBand = inputValue($event)">
            <option v-for="band in ANC_FILTER_BANDS" :key="band.value" :value="band.value" :selected="str(nodeState.filterBand).includes(band.match)">{{ band.label }}</option>
          </select>
        </div>
      </template>
      <template #alignment>
        <ParamSlider :slider="{
          id: 'val-anc-phase', label: 'Fine Phase Alignment', help: 'anc_filter_phase', value: numberOr(nodeState.phaseAlign),
          ...AncUiConstants.PHASE_ALIGN_SLIDER, text: `${signedText(numberOr(nodeState.phaseAlign))} ms`
        }" @change="nodeState.phaseAlign = $event" />
        <ParamSlider :slider="{
          id: 'val-anc-leak', label: 'Voice Bleed Protection', help: 'anc_filter_leak', value: numberOr(nodeState.leakProtect),
          ...AncUiConstants.LEAK_PROTECT_SLIDER, text: `${nodeState.leakProtect}%`
        }" @change="nodeState.leakProtect = $event" />
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #algorithm>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Algorithm Architecture</span><HelpBtn help-key="anc_algorithm" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Algorithm Architecture" class="ra-form-select" @change="nodeState.algorithm = inputValue($event)">
            <option value="NLMS" selected>Normalized LMS (NLMS) — Low CPU</option>
            <option value="APF">Affine Projection Filter (APF) — Faster Convergence</option>
            <option value="RLS">Recursive Least Squares (RLS) — Studio Precision</option>
          </select>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Filter Order / Taps</span><HelpBtn help-key="anc_order" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Filter Order / Taps" class="ra-form-select" @change="nodeState.filterOrder = inputValue($event)">
            <option value="64 Taps">64 Taps (Low Latency / 1.3 ms)</option>
            <option value="128 Taps (NLMS)" :selected="str(nodeState.filterOrder).includes('128')">128 Taps (Standard Balance / 2.6 ms)</option>
            <option value="256 Taps">256 Taps (Deep Room Modeling / 5.3 ms)</option>
          </select>
        </div>
      </template>
      <template #tuning>
        <ParamSlider :slider="{
          id: 'val-anc-mu', label: 'Learning Step Size (μ)', help: 'anc_step', value: numberOr(nodeState.muStep),
          ...AncUiConstants.MU_STEP_SLIDER, text: numberOr(nodeState.muStep).toFixed(3)
        }" @change="nodeState.muStep = $event" />
        <ParamSlider :slider="{
          id: 'val-anc-alpha', label: 'Spectral Oversubtraction (α)', help: 'anc_oversubtraction', value: alpha,
          ...AncUiConstants.ALPHA_SLIDER, text: alpha.toFixed(2)
        }" @change="alpha = $event" />
      </template>
    </SubTabs>
  </div>
</template>
