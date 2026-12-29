<script setup lang="ts">
import { computed } from 'vue';
import { AecUiConstants } from '../../constants/aecUiConstants';
import { DEFAULT_SPEAKER_ID } from '../../constants/pipelineDefaults';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { handleAecStrengthInput } from '../../workstation/aecDialog';
import { applyPopupToggle } from '../../workstation/wsPopup';
import AecDiagCard from './AecDiagCard.vue';
import AecReferenceCard from './AecReferenceCard.vue';
import ParamChoice from './ParamChoice.vue';
import ParamSlider from './ParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import SubTabs from './SubTabs.vue';
import { liveMonitor } from '../../workstation/wsTransport';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('aec', props.nodeState));

const cancelLoop = computed(() => settings.value.cancelSpeakerLoop);
const dereverbOn = computed(() => settings.value.dereverbEnabled);
const delayMode = computed(() => (settings.value.delayMode === 'manual' ? 'manual' : 'auto'));
const divGuard = computed(() => settings.value.divergenceGuard);
const refDev = computed(() => settings.value.refDevice || DEFAULT_SPEAKER_ID);

/** A time in milliseconds with its unit. */
const formatMs = (value: number): string => `${value} ms`;

/** A share in percent. */
const formatPercent = (value: number): string => `${value}%`;

const strengthSlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'val-aec-strength',
    label: 'AEC Cancellation Strength',
    help: 'aec_strength',
    key: 'aecStrength',
    ...AecUiConstants.STRENGTH_SLIDER,
  },
  formatPercent,
));
const dereverbSlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'val-aec-dereverb-str',
    label: 'Dereverb Strength',
    help: 'aec_dereverb',
    key: 'dereverbStrength',
    ...AecUiConstants.STRENGTH_SLIDER,
  },
  formatPercent,
));
const tailSlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'val-aec-tail',
    label: 'Adaptive Tail Length',
    help: 'aec_tail',
    key: 'tailMs',
    ...AecUiConstants.TAIL_SLIDER,
  },
  formatMs,
));
const manualDelaySlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'val-aec-manual-delay',
    label: 'Manual Delay Offset',
    help: 'aec_delay',
    key: 'manualDelayMs',
    ...AecUiConstants.MANUAL_DELAY_SLIDER,
  },
  formatMs,
));
const suppressionSliders = computed(() => [
  nodeSlider(
    settings.value,
    {
      id: 'val-aec-step',
      label: 'PBFDAF Step Size (μ)',
      help: 'aec_step',
      key: 'stepSize',
      ...AecUiConstants.STEP_SIZE_SLIDER,
    },
    (value) => value.toFixed(2),
  ),
  nodeSlider(
    settings.value,
    {
      id: 'val-aec-dtd',
      label: 'Double-Talk Sensitivity',
      help: 'aec_dtd',
      key: 'dtdSensitivity',
      ...AecUiConstants.DTD_SLIDER,
    },
    (value) => value.toFixed(2),
  ),
  nodeSlider(
    settings.value,
    {
      id: 'val-aec-res',
      label: 'Residual Echo Suppression',
      help: 'aec_res',
      key: 'resDepthDb',
      ...AecUiConstants.RES_DEPTH_SLIDER,
    },
    (value) => `${value} dB`,
  ),
  nodeSlider(
    settings.value,
    {
      id: 'val-aec-floor',
      label: 'Spectral Gain Floor',
      help: 'aec_floor',
      key: 'gainFloorDb',
      ...AecUiConstants.GAIN_FLOOR_SLIDER,
    },
    (value) => `${value} dBFS`,
  ),
]);
</script>

<template>
  <div class="ra-param-grid">
    <div v-if="cancelLoop && liveMonitor.monitorEnabled" id="aec-loop-warning" class="ra-aec-loop-warning">
      <span><strong>Heads up:</strong> The monitor plays your voice. Through speakers it comes back as echo, so use headphones, or record and listen in Compare.</span>
    </div>
    <SubTabs v-if="!adv" :type="type" :adv="adv">
      <template #live><AecDiagCard :adv="adv" /></template>
      <template #echo>
        <ParamChoice class="ra-param-card--wide" label="Cancel Speakers Feedback Loop" help="aec_loop"
          :text="cancelLoop ? 'Loopback AEC Active' : 'Speaker Loop Off'"
          :options="[{ value: true, label: 'ON — Cancel Speaker Echo' }, { value: false, label: 'OFF — Headphones Only' }]"
          :value="cancelLoop" @change="applyPopupToggle('cancelSpeakerLoop', $event)" />
        <AecReferenceCard class="ra-param-card--wide" label="Speaker Loopback Reference Device" :device="refDev" @change="nodeState.refDevice = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="strengthSlider" @change="handleAecStrengthInput($event)" />
      </template>
      <template #reverb>
        <ParamChoice label="Room Echo / Dereverb" help="aec_dereverb" :text="dereverbOn ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Dry Room)' }, { value: false, label: 'Off' }]" :value="dereverbOn"
          @change="applyPopupToggle('dereverbEnabled', $event)" />
        <ParamSlider :slider="dereverbSlider" @change="nodeState[dereverbSlider.key] = $event" />
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #live><AecDiagCard :adv="adv" /></template>
      <template #echo>
        <ParamChoice label="Cancel Speakers Feedback Loop" help="aec_loop" :text="cancelLoop ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="cancelLoop"
          @change="applyPopupToggle('cancelSpeakerLoop', $event)" />
        <AecReferenceCard label="Speaker Loopback Endpoint" :device="refDev" @change="nodeState.refDevice = $event" />
        <ParamSlider :slider="strengthSlider" @change="handleAecStrengthInput($event)" />
        <ParamSlider :slider="tailSlider" @change="nodeState[tailSlider.key] = $event" />
        <ParamChoice label="Delay Alignment Mode" help="aec_delay" :text="delayMode === 'auto' ? 'Auto (GCC-PHAT)' : 'Manual'"
          :options="[{ value: 'auto', label: 'Auto' }, { value: 'manual', label: 'Manual' }]" :value="delayMode"
          @change="applyPopupToggle('delayMode', $event)" />
        <ParamSlider :slider="manualDelaySlider" @change="nodeState[manualDelaySlider.key] = $event" />
      </template>
      <template #suppression>
        <ParamSlider v-for="slider in suppressionSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        <ParamChoice class="ra-param-card--wide" label="Divergence Guard" help="aec_guard" :text="divGuard ? 'Active' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="divGuard"
          @change="applyPopupToggle('divergenceGuard', $event)" />
      </template>
      <template #reverb>
        <ParamChoice label="Room Echo / Dereverb" help="aec_dereverb" :text="dereverbOn ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="dereverbOn"
          @change="applyPopupToggle('dereverbEnabled', $event)" />
        <ParamSlider :slider="dereverbSlider" @change="nodeState[dereverbSlider.key] = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-aec-rt60', label: 'Room RT60 Decay', help: 'aec_rt60', value: settings.roomRt60Ms,
          ...AecUiConstants.ROOM_RT60_SLIDER, text: `${settings.roomRt60Ms} ms`
        }" @change="nodeState.roomRt60Ms = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-aec-early', label: 'Early Reflection Protection', help: 'aec_early',
          value: settings.earlyReflectMs, ...AecUiConstants.EARLY_REFLECT_SLIDER,
          text: `${settings.earlyReflectMs} ms`
        }" @change="nodeState.earlyReflectMs = $event" />
      </template>
    </SubTabs>
  </div>
</template>
