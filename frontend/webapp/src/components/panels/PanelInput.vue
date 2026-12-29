<script setup lang="ts">
// The dialog of the microphone: which one records, its gain and its conditioning.
import { computed } from 'vue';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { audioDevices } from '../../workstation/audioDevices';
import { isLowQualityMic, micOptionsFor } from '../../workstation/micOptions';
import { handleInputMicChange } from '../../workstation/micInputDialog';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle } from '../../workstation/wsPopup';
import { outputRouting } from '../../workstation/wsOutputRouting';
import { globalState } from '../../workstation/wsState';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import HelpBtn from './HelpBtn.vue';
import IoLiveMeter from './IoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import ParamChoice from './ParamChoice.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('input', props.nodeState));

const dcOn = computed(() => settings.value.dcBlock);
const phaseInv = computed(() => settings.value.phaseInvert);
const selectedMic = computed(() => settings.value.dev.trim() || globalState.mic);
const micOptions = computed(() => micOptionsFor(audioDevices.inputDevices, selectedMic.value, outputRouting.devicesRead));
const isLowQuality = computed(() => isLowQualityMic(audioDevices.inputDevices.find((dev) => dev.name === selectedMic.value)));
const micBadge = computed(() => (selectedMic.value ? selectedMic.value.split(' ').slice(0, 3).join(' ') : 'No Device'));
const gain = computed(() => gainSlider('Microphone Input Gain', settings.value.trim));
const smoothing = computed(() => smoothingSlider(settings.value.gainSmoothMs));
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
        <ParamChoice label="5 Hz DC Offset Blocker" help="io_dc_block" :text="dcOn ? 'Active' : 'Off'"
          :options="[{ value: true, label: 'On (5 Hz)' }, { value: false, label: 'Off' }]" :value="dcOn"
          @change="applyPopupToggle('dcBlock', $event)" />
        <ParamChoice label="Polarity (180° Phase Invert)" help="io_polarity" :text="phaseInv ? 'Inverted' : 'Normal (0°)'"
          :options="[{ value: false, label: 'Normal (0°)' }, { value: true, label: 'Invert (180°)' }]" :value="phaseInv"
          @change="applyPopupToggle('phaseInvert', $event)" />
      </template>
    </SubTabs>
  </div>
</template>
