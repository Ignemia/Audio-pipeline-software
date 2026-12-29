<script setup lang="ts">
// The dialog of the microphone: which one records, its gain and its conditioning.
import { computed } from 'vue';
import { IoUiConstants } from '../../constants/ioUiConstants';
import { LOW_QUALITY_MIC_HINT } from '../../constants/micConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { audioDevices } from '../../workstation/audioDevices';
import { isLowQualityMic, micListValue, micOptionsFor } from '../../workstation/micOptions';
import { handleInputMicChange } from '../../workstation/micInputDialog';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle } from '../../workstation/wsPopup';
import { outputRouting } from '../../workstation/wsOutputRouting';
import { globalState } from '../../workstation/wsState';
import RaAecSoloGuardBanner from './RaAecSoloGuardBanner.vue';
import RaHelpBtn from './RaHelpBtn.vue';
import RaIoLiveMeter from './RaIoLiveMeter.vue';
import { gainSlider, smoothingSlider } from './ioSliders';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import RaSubTabs from './RaSubTabs.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('input', props.nodeState));

const dcOn = computed(() => settings.value.dcBlock);
const phaseInv = computed(() => settings.value.phaseInvert);
const selectedMic = computed(() => settings.value.dev.trim() || globalState.mic);
const micOptions = computed(() => micOptionsFor(audioDevices.inputDevices, selectedMic.value, outputRouting.devicesRead, globalState.micSystem));
const selectedValue = computed(() => micListValue(audioDevices.inputDevices, selectedMic.value, globalState.micSystem));
const isLowQuality = computed(() => isLowQualityMic(audioDevices.inputDevices.find((dev) => dev.name === selectedMic.value)));
const micBadge = computed(() => (selectedMic.value ? selectedMic.value.split(' ').slice(0, 3).join(' ') : 'No Device'));
const gain = computed(() => gainSlider('Microphone gain', 'io_gain', settings.value.trim));
const smoothing = computed(() => smoothingSlider(settings.value.gainSmoothMs));
</script>

<template>
  <div class="ra-param-grid">
    <RaAecSoloGuardBanner />
    <RaSubTabs :type="type" :adv="adv">
      <template #live><RaIoLiveMeter node-id="input" :adv="adv" :is-dc-blocked="dcOn" /></template>
      <template #input>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Recording Input Microphone</span><RaHelpBtn help-key="io_mic" /></span>
            <span id="ra-val-input-mic-badge" class="ra-param-card__value">{{ micBadge }}</span>
          </div>
          <select v-select-face aria-label="Recording Input Microphone" id="ra-input-mic-select" class="ra-param-card__select" @change="handleInputMicChange(inputValue($event))">
            <option v-for="option in micOptions" :key="option.value" :value="option.value" :selected="option.value === selectedValue">{{ option.label }}</option>
          </select>
          <div v-if="isLowQuality" id="ra-input-mic-quality" class="ra-hint">{{ LOW_QUALITY_MIC_HINT }}</div>
        </div>
        <RaParamSlider class="ra-param-card--wide" :slider="gain" @change="nodeState.trim = $event" />
        <RaParamSlider v-if="adv" class="ra-param-card--wide" :slider="smoothing" @change="nodeState.gainSmoothMs = $event" />
      </template>
      <template #signal>
        <!-- Expert settings: only in Advanced. -->
        <template v-if="adv">
          <RaParamChoice :label="`${IoUiConstants.DC_CUTOFF_HZ} Hz DC Offset Blocker`" help="io_dc_block" :text="dcOn ? 'Active' : 'Off'"
            :options="[{ value: true, label: `On (${IoUiConstants.DC_CUTOFF_HZ} Hz)` }, { value: false, label: 'Off' }]" :value="dcOn"
            @change="applyPopupToggle('dcBlock', $event)" />
          <RaParamChoice label="Polarity (180° Phase Invert)" help="io_polarity" :text="phaseInv ? 'Inverted' : 'Normal (0°)'"
            :options="[{ value: false, label: 'Normal (0°)' }, { value: true, label: 'Invert (180°)' }]" :value="phaseInv"
            @change="applyPopupToggle('phaseInvert', $event)" />
        </template>
      </template>
    </RaSubTabs>
  </div>
</template>
