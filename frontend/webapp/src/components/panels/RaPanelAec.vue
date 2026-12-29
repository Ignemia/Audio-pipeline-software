<script setup lang="ts">
import { computed } from 'vue';
import { AecUiConstants } from '../../constants/aecUiConstants';
import { DEFAULT_SPEAKER_ID } from '../../constants/pipelineDefaults';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { handleAecStrengthInput, isCancellingEcho } from '../../workstation/aecDialog';
import { applyPopupToggle } from '../../workstation/wsPopup';
import RaAecDiagCard from './RaAecDiagCard.vue';
import RaAecReferenceCard from './RaAecReferenceCard.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import RaSubTabs from './RaSubTabs.vue';
import { liveMonitor } from '../../workstation/wsTransport';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('aec', props.nodeState));

const cancelLoop = computed(() => settings.value.cancelSpeakerLoop);
const isCancelling = computed(() => isCancellingEcho(props.nodeState));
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
    id: 'ra-val-aec-strength',
    label: 'Echo Cancelling Strength',
    help: 'aec_strength',
    key: 'aecStrength',
    ...AecUiConstants.STRENGTH_SLIDER,
  },
  formatPercent,
));
const dereverbSlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'ra-val-aec-dereverb-str',
    label: 'Dereverb Strength',
    help: 'aec_dereverb_strength',
    key: 'dereverbStrength',
    ...AecUiConstants.STRENGTH_SLIDER,
  },
  formatPercent,
));
const tailSlider = computed(() => nodeSlider(
  settings.value,
  {
    id: 'ra-val-aec-tail',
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
    id: 'ra-val-aec-manual-delay',
    label: 'Manual Delay Offset',
    help: 'aec_manual_delay',
    key: 'manualDelayMs',
    ...AecUiConstants.MANUAL_DELAY_SLIDER,
  },
  formatMs,
));
const suppressionSliders = computed(() => [
  nodeSlider(
    settings.value,
    {
      id: 'ra-val-aec-step',
      label: 'Adaptation Step Size',
      help: 'aec_step',
      key: 'stepSize',
      ...AecUiConstants.STEP_SIZE_SLIDER,
    },
    (value) => value.toFixed(2),
  ),
  nodeSlider(
    settings.value,
    {
      id: 'ra-val-aec-dtd',
      label: 'Double-Talk Sensitivity',
      help: 'aec_dtd',
      key: 'dtdSensitivity',
      ...AecUiConstants.DTD_SLIDER,
    },
    (value) => value.toFixed(3),
  ),
  nodeSlider(
    settings.value,
    {
      id: 'ra-val-aec-res',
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
      id: 'ra-val-aec-floor',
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
    <div v-if="cancelLoop && liveMonitor.monitorEnabled" id="ra-aec-loop-warning" class="ra-warning">
      <span><strong>Heads up:</strong> The monitor plays your voice. Through speakers it comes back as echo, so use headphones, or record and listen in Compare.</span>
    </div>
    <RaSubTabs v-if="!adv" :type="type" :adv="adv">
      <template #live><RaAecDiagCard :adv="adv" :is-cancelling="isCancelling" /></template>
      <template #echo>
        <RaParamChoice class="ra-param-card--wide" label="Echo Cancelling" help="aec_loop"
          :text="cancelLoop ? 'On' : 'Off'"
          :options="[{ value: true, label: 'ON — Cancel Speaker Echo' }, { value: false, label: 'OFF — Headphones Only' }]"
          :value="cancelLoop" @change="applyPopupToggle('cancelSpeakerLoop', $event)" />
        <RaAecReferenceCard class="ra-param-card--wide" label="Speakers to listen to" :device="refDev" @change="nodeState.refDevice = $event" />
        <RaParamSlider class="ra-param-card--wide" :slider="strengthSlider" @change="handleAecStrengthInput($event)" />
      </template>
      <template #reverb>
        <RaParamChoice label="Room Echo / Dereverb" help="aec_dereverb" :text="dereverbOn ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Dry Room)' }, { value: false, label: 'Off' }]" :value="dereverbOn"
          @change="applyPopupToggle('dereverbEnabled', $event)" />
        <RaParamSlider :slider="dereverbSlider" @change="nodeState[dereverbSlider.key] = $event" />
      </template>
    </RaSubTabs>
    <RaSubTabs v-else :type="type" :adv="adv">
      <template #live><RaAecDiagCard :adv="adv" :is-cancelling="isCancelling" /></template>
      <template #echo>
        <RaParamChoice label="Echo Cancelling" help="aec_loop" :text="cancelLoop ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="cancelLoop"
          @change="applyPopupToggle('cancelSpeakerLoop', $event)" />
        <RaAecReferenceCard label="Speakers to listen to" :device="refDev" @change="nodeState.refDevice = $event" />
        <RaParamSlider :slider="strengthSlider" @change="handleAecStrengthInput($event)" />
        <RaParamSlider :slider="tailSlider" @change="nodeState[tailSlider.key] = $event" />
        <RaParamChoice label="Delay Alignment Mode" help="aec_delay" :text="delayMode === 'auto' ? 'Auto' : 'Manual'"
          :options="[{ value: 'auto', label: 'Auto' }, { value: 'manual', label: 'Manual' }]" :value="delayMode"
          @change="applyPopupToggle('delayMode', $event)" />
        <RaParamSlider :slider="manualDelaySlider" @change="nodeState[manualDelaySlider.key] = $event" />
      </template>
      <template #suppression>
        <RaParamSlider v-for="slider in suppressionSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        <RaParamChoice class="ra-param-card--wide" label="Divergence Guard" help="aec_guard" :text="divGuard ? 'Active' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="divGuard"
          @change="applyPopupToggle('divergenceGuard', $event)" />
      </template>
      <template #reverb>
        <RaParamChoice label="Room Echo / Dereverb" help="aec_dereverb" :text="dereverbOn ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On' }, { value: false, label: 'Off' }]" :value="dereverbOn"
          @change="applyPopupToggle('dereverbEnabled', $event)" />
        <RaParamSlider :slider="dereverbSlider" @change="nodeState[dereverbSlider.key] = $event" />
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-aec-rt60', label: 'Room RT60 Decay', help: 'aec_rt60', value: settings.roomRt60Ms,
          ...AecUiConstants.ROOM_RT60_SLIDER, text: `${settings.roomRt60Ms} ms`
        }" @change="nodeState.roomRt60Ms = $event" />
        <RaParamSlider class="ra-param-card--wide" :slider="{
          id: 'ra-val-aec-early', label: 'Early Reflection Protection', help: 'aec_early',
          value: settings.earlyReflectMs, ...AecUiConstants.EARLY_REFLECT_SLIDER,
          text: `${settings.earlyReflectMs} ms`
        }" @change="nodeState.earlyReflectMs = $event" />
      </template>
    </RaSubTabs>
  </div>
</template>
