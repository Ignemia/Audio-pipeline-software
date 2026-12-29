<script setup lang="ts">
import { computed } from 'vue';
import { ANC_REFERENCE_MICS, NO_REFERENCE_MIC_LABEL } from '../../constants/ancChoices';
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle, setNodeConfigMode } from '../../workstation/wsPopup';
import RaHelpBtn from './RaHelpBtn.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import RaSubTabs from './RaSubTabs.vue';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('anc_input', props.nodeState));
/** The delay compensation in samples at the app's rate. */
const delaySamples = (): number => Math.round(settings.value.delayComp * AncUiConstants.SAMPLES_PER_MS);
/** How far apart the microphones are for the delay compensation to fit, in centimetres. */
const spacingCm = (): number => settings.value.delayComp * AncUiConstants.SOUND_CM_PER_MS;
/** Write a slider's number into the node. */
function setNum(key: string, value: number): void {
  props.nodeState[key] = value;
}
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv">
      <template #source>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Ambient Noise Reference Microphone</span><RaHelpBtn help-key="anc_input_dev" /></span>
          </div>
          <select v-select-face aria-label="Ambient Noise Reference Microphone" class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option v-if="!settings.dev" value="" selected>{{ NO_REFERENCE_MIC_LABEL }}</option>
            <option v-for="mic in ANC_REFERENCE_MICS" :key="mic.value" :value="mic.value" :selected="settings.dev.includes(mic.match)">{{ mic.label }}</option>
          </select>
        </div>
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-ancin-trim', label: 'Ambient Gain Trim', help: 'anc_input_trim', value: settings.trim,
          ...AncUiConstants.TRIM_SLIDER, text: `${signedText(settings.trim)} dB`
        }" @change="setNum('trim', $event)" />
      </template>
      <template #alignment>
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-ancin-delay', label: 'Physical Delay Compensation', help: 'anc_input_delay',
          value: settings.delayComp, ...AncUiConstants.DELAY_COMP_SLIDER,
          text: `${settings.delayComp.toFixed(1)} ms`
        }" @change="setNum('delayComp', $event)">
          <div class="ra-form-hint ra-param-note">
            Est. Mic Spacing: <strong id="ra-val-ancin-dist" class="ra-param-note__value">{{ (spacingCm() / 100).toFixed(2) }}m (~{{ Math.round(spacingCm()) }}cm)</strong>
          </div>
        </RaParamSlider>
        <RaParamChoice class="ra-param-card--wide" label="Polarity Inversion" help="anc_polarity"
          :text="settings.phaseInvert ? '180° Inverted' : '0° Normal'"
          :options="[{ value: false, label: '0° In-Phase (Standard)' }, { value: true, label: '180° Inverted (Hardware Reversal)' }]"
          :value="settings.phaseInvert" @change="applyPopupToggle('phaseInvert', $event)" />
      </template>
    </RaSubTabs>
  </div>
  <div v-else class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv">
      <template #device>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Hardware Sensor Device</span><RaHelpBtn help-key="anc_device" /></span>
          </div>
          <select v-select-face aria-label="Hardware Sensor Device" class="ra-form-select" @change="nodeState.dev = ($event.target as HTMLSelectElement).value">
            <option v-if="!settings.dev" value="" selected>{{ NO_REFERENCE_MIC_LABEL }}</option>
            <option v-for="mic in ANC_REFERENCE_MICS" :key="mic.value" :value="mic.value" :selected="settings.dev.includes(mic.match)">{{ mic.shortLabel }}</option>
          </select>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Ring Buffer Length</span><RaHelpBtn help-key="anc_buffer" /></span>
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
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Ambient Pre-Filter Rumble Cut</span><RaHelpBtn help-key="anc_prefilter" /></span>
          </div>
          <select v-select-face aria-label="Ambient Pre-Filter Rumble Cut" class="ra-form-select" @change="nodeState.preFilter = ($event.target as HTMLSelectElement).value">
            <option value="none">Flat / No Cut</option>
            <option value="40hz" selected>40 Hz Low-Cut (Sub-sonic Rumble)</option>
            <option value="80hz">80 Hz Low-Cut (Eliminate Handling Thumps)</option>
          </select>
        </div>
        <RaParamSlider :slider="{
          id: 'ra-val-ancin-spl', label: 'Exact Fine Delay (Samples)', help: 'anc_fine_delay', value: delaySamples(),
          ...AncUiConstants.DELAY_SAMPLES_SLIDER, text: `${delaySamples()} spl`
        }" @change="nodeState.delayComp = $event / AncUiConstants.SAMPLES_PER_MS" />
        <RaParamChoice class="ra-param-card--wide" label="DC Offset Removal" help="anc_dc"
          :options="[{ value: true, label: 'Enabled (Highpass 5Hz)' }, { value: false, label: 'Disabled' }]" :value="true"
          @change="setNodeConfigMode('adv')" />
      </template>
    </RaSubTabs>
  </div>
</template>
