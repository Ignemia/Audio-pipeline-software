<script setup lang="ts">
import { computed, ref } from 'vue';
import { ANC_FILTER_BANDS } from '../../constants/ancChoices';
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import RaHelpBtn from './RaHelpBtn.vue';
import RaParamSlider from './RaParamSlider.vue';
import RaSubTabs from './RaSubTabs.vue';
import { signedText } from '../../workstation/minusSign';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('anc_filter', props.nodeState));
const alpha = ref(AncUiConstants.DEFAULT_ALPHA);

/** The strength also sets how deep the filter cuts. */
function onStrength(strength: number): void {
  props.nodeState.strength = strength;
  props.nodeState.depthDb = -(strength * 0.25).toFixed(1);
}
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-anc-flow">
      <div class="ra-anc-flow__row">
        <div class="ra-anc-flow__in ra-anc-flow__in--main">
          <span class="ra-anc-flow__badge">{{ adv ? 'CH 1' : 'INPUT 1' }}</span>
          <span class="ra-anc-flow__title">{{ adv ? 'Primary Vocal' : 'Main Mic' }}</span>
          <span class="ra-anc-flow__desc">{{ adv ? 'x(t) Signal' : 'Voice + Room Noise' }}</span>
        </div>
        <div class="ra-anc-flow__math">−</div>
        <div class="ra-anc-flow__in ra-anc-flow__in--anc">
          <span class="ra-anc-flow__badge">{{ adv ? 'CH 2' : 'INPUT 2' }}</span>
          <span class="ra-anc-flow__title">{{ adv ? 'Noise Reference' : 'ANC Aux Mic' }}</span>
          <span class="ra-anc-flow__desc">{{ adv ? 'd(t) Signal' : 'Ambient Noise Reference' }}</span>
        </div>
        <div class="ra-anc-flow__math">=</div>
        <div class="ra-anc-flow__out">
          <span class="ra-anc-flow__badge">{{ adv ? 'RES' : 'OUTPUT' }}</span>
          <span class="ra-anc-flow__title">{{ adv ? 'Cleaned Error e(t)' : 'Subtracted Vocal' }}</span>
          <span class="ra-anc-flow__desc">{{ adv ? 'y(t) = x(t) - W^T d(t)' : 'Acoustically Cleaned Voice' }}</span>
        </div>
      </div>
    </div>

    <RaSubTabs v-if="!adv" :type="type" :adv="adv">
      <template #cancellation>
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-anc-depth', label: 'Active Cancellation Depth (Strength)', help: 'anc_filter_strength',
          value: settings.strength, ...AncUiConstants.STRENGTH_SLIDER,
          text: `${settings.strength}% (${settings.depthDb.toFixed(1)} dB)`
        }" @change="onStrength($event)">
          <div class="ra-param-scale">
            <span>Subtle (-6 dB)</span>
            <span>Balanced (-18 dB)</span>
            <span>Maximum (-25 dB)</span>
          </div>
        </RaParamSlider>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Cancellation Frequency Range</span><RaHelpBtn help-key="anc_band" /></span>
          </div>
          <select v-select-face aria-label="Cancellation Frequency Range" class="ra-select" @change="nodeState.filterBand = inputValue($event)">
            <option v-for="band in ANC_FILTER_BANDS" :key="band.value" :value="band.value" :selected="settings.filterBand.includes(band.match)">{{ band.label }}</option>
          </select>
        </div>
      </template>
      <template #alignment>
        <RaParamSlider :slider="{
          id: 'ra-val-anc-phase', label: 'Fine Phase Alignment', help: 'anc_filter_phase', value: settings.phaseAlign,
          ...AncUiConstants.PHASE_ALIGN_SLIDER, text: `${signedText(settings.phaseAlign)} ms`
        }" @change="nodeState.phaseAlign = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-anc-leak', label: 'Voice Bleed Protection', help: 'anc_filter_leak', value: settings.leakProtect,
          ...AncUiConstants.LEAK_PROTECT_SLIDER, text: `${settings.leakProtect}%`
        }" @change="nodeState.leakProtect = $event" />
      </template>
    </RaSubTabs>
    <RaSubTabs v-else :type="type" :adv="adv">
      <template #algorithm>
        <div class="ra-param-card">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Adaptive Algorithm Architecture</span><RaHelpBtn help-key="anc_algorithm" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Algorithm Architecture" class="ra-select" @change="nodeState.algorithm = inputValue($event)">
            <option value="NLMS" selected>Normalized LMS (NLMS) — Low CPU</option>
            <option value="APF">Affine Projection Filter (APF) — Faster Convergence</option>
            <option value="RLS">Recursive Least Squares (RLS) — Studio Precision</option>
          </select>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Adaptive Filter Order / Taps</span><RaHelpBtn help-key="anc_order" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Filter Order / Taps" class="ra-select" @change="nodeState.filterOrder = inputValue($event)">
            <option value="64 Taps">64 Taps (Low Latency / 1.3 ms)</option>
            <option value="128 Taps (NLMS)" :selected="settings.filterOrder.includes('128')">128 Taps (Standard Balance / 2.6 ms)</option>
            <option value="256 Taps">256 Taps (Deep Room Modeling / 5.3 ms)</option>
          </select>
        </div>
      </template>
      <template #tuning>
        <RaParamSlider :slider="{
          id: 'ra-val-anc-mu', label: 'Learning Step Size (μ)', help: 'anc_step', value: settings.muStep,
          ...AncUiConstants.MU_STEP_SLIDER, text: settings.muStep.toFixed(3)
        }" @change="nodeState.muStep = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-anc-alpha', label: 'Spectral Oversubtraction (α)', help: 'anc_oversubtraction', value: alpha,
          ...AncUiConstants.ALPHA_SLIDER, text: alpha.toFixed(2)
        }" @change="alpha = $event" />
      </template>
    </RaSubTabs>
  </div>
</template>
