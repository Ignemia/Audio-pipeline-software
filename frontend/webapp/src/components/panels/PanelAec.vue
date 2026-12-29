<script setup lang="ts">
import { computed } from 'vue';
import { AecMacroUiConstants } from '../../constants/aecMacroUiConstants';
import { AecUiConstants } from '../../constants/aecUiConstants';
import { DEFAULT_SPEAKER_ID } from '../../constants/pipelineDefaults';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { deviceText } from '../../workstation/deviceText';
import { applyPopupToggle, handleAecStrengthInput } from '../../workstation/wsPopup';
import { bridge } from '../../workstation/wsState';
import { syncLoopbackDevice } from '../../workstation/wsSync';
import AecDiagCard from './AecDiagCard.vue';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import { nodeSlider } from './sliderSpec';
import SubTabs from './SubTabs.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();

const cancelLoop = computed(() => props.nodeState.cancelSpeakerLoop !== false);
const dereverbOn = computed(() => Boolean(props.nodeState.dereverbEnabled));
const delayMode = computed(() => (props.nodeState.delayMode === 'manual' ? 'manual' : 'auto'));
const divGuard = computed(() => props.nodeState.divergenceGuard !== false);
const refDev = computed(() => (typeof props.nodeState.refDevice === 'string' && props.nodeState.refDevice ? props.nodeState.refDevice : DEFAULT_SPEAKER_ID));

const refOptions = computed(() =>
  bridge.playbackOutputs.map((dev) => {
    const id = String(dev.endpoint_id || '');
    return { id, label: deviceText(String(dev.name || id), Number(dev.sample_rate), dev.is_default) };
  })
);

/** Take the picked speaker as the reference of the echo canceller. */
function onRefDevice(ev: Event): void {
  const v = inputValue(ev);
  props.nodeState.refDevice = v;
  void syncLoopbackDevice(v, Boolean(props.nodeState.cancelSpeakerLoop));
}

/** A time in milliseconds with its unit. */
const formatMs = (value: number): string => `${value} ms`;

const tailSlider = computed(() => nodeSlider(
  props.nodeState,
  {
    id: 'val-aec-tail',
    label: 'Adaptive Tail Length',
    help: 'aec_tail',
    key: 'tailMs',
    ...AecUiConstants.TAIL_SLIDER,
  },
  128,
  formatMs,
));
const manualDelaySlider = computed(() => nodeSlider(
  props.nodeState,
  {
    id: 'val-aec-manual-delay',
    label: 'Manual Delay Offset',
    help: 'aec_delay',
    key: 'manualDelayMs',
    ...AecUiConstants.MANUAL_DELAY_SLIDER,
  },
  0,
  formatMs,
));
const suppressionSliders = computed(() => [
  nodeSlider(
    props.nodeState,
    {
      id: 'val-aec-step',
      label: 'PBFDAF Step Size (μ)',
      help: 'aec_step',
      key: 'stepSize',
      ...AecUiConstants.STEP_SIZE_SLIDER,
    },
    0.45,
    (value) => value.toFixed(2),
  ),
  nodeSlider(
    props.nodeState,
    {
      id: 'val-aec-dtd',
      label: 'Double-Talk Sensitivity',
      help: 'aec_dtd',
      key: 'dtdSensitivity',
      ...AecUiConstants.DTD_SLIDER,
    },
    0.55,
    (value) => value.toFixed(2),
  ),
  nodeSlider(
    props.nodeState,
    {
      id: 'val-aec-res',
      label: 'Residual Echo Suppression',
      help: 'aec_res',
      key: 'resDepthDb',
      ...AecUiConstants.RES_DEPTH_SLIDER,
    },
    18,
    (value) => `${value} dB`,
  ),
  nodeSlider(
    props.nodeState,
    {
      id: 'val-aec-floor',
      label: 'Spectral Gain Floor',
      help: 'aec_floor',
      key: 'gainFloorDb',
      ...AecUiConstants.GAIN_FLOOR_SLIDER,
    },
    -24,
    (value) => `${value} dBFS`,
  ),
]);
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <div v-if="cancelLoop && bridge.monitorEnabled" id="aec-loop-warning" class="ra-aec-loop-warning">
      <span><strong>Heads up:</strong> Live Browser Monitor routes your mic to Windows speakers, which WASAPI loopback hears as echo. Use headphones or A/B Recording to test speaker AEC cleanly.</span>
    </div>
    <SubTabs :type="type" :adv="adv">
      <template #live><AecDiagCard /></template>
      <template #echo>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Cancel Speakers Feedback Loop</span><HelpBtn help-key="aec_loop" /></span>
            <span class="ra-param-val">{{ cancelLoop ? 'Loopback AEC Active' : 'Speaker Loop Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Cancel Speakers Feedback Loop">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': cancelLoop }" :aria-pressed="cancelLoop" @click="applyPopupToggle('cancelSpeakerLoop', true)">ON — Cancel Speaker Echo</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !cancelLoop }" :aria-pressed="!cancelLoop" @click="applyPopupToggle('cancelSpeakerLoop', false)">OFF — Headphones Only</button>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Speaker Loopback Reference Device</span><HelpBtn help-key="aec_ref_device" /></span>
          </div>
          <select v-select-face aria-label="Speaker Loopback Reference Device" id="aec-ref-device-select" class="ra-form-select ra-aec-ref-select" @change="onRefDevice">
            <option :value="DEFAULT_SPEAKER_ID" :selected="refDev === DEFAULT_SPEAKER_ID">Windows Default Playback Speakers (Auto)</option>
            <option v-for="o in refOptions" :key="o.id" :value="o.id" :selected="refDev === o.id">{{ o.label }}</option>
          </select>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>AEC Cancellation Strength</span><HelpBtn help-key="aec_strength" /></span>
            <span id="val-aec-strength" class="ra-param-val">{{ num(nodeState.aecStrength, AecMacroUiConstants.DEFAULT_STRENGTH_PCT) }}%</span>
          </div>
          <input type="range" aria-label="AEC Cancellation Strength" class="ra-param-slider" v-bind="AecUiConstants.STRENGTH_SLIDER" :value="num(nodeState.aecStrength, AecMacroUiConstants.DEFAULT_STRENGTH_PCT)" @input="handleAecStrengthInput(inputValue($event))">
        </div>
      </template>
      <template #reverb>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Room Echo / Dereverb</span><HelpBtn help-key="aec_dereverb" /></span>
            <span class="ra-param-val">{{ dereverbOn ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Room Echo / Dereverb">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': dereverbOn }" :aria-pressed="dereverbOn" @click="applyPopupToggle('dereverbEnabled', true)">On (Dry Room)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !dereverbOn }" :aria-pressed="!dereverbOn" @click="applyPopupToggle('dereverbEnabled', false)">Off</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Dereverb Strength</span><HelpBtn help-key="aec_dereverb" /></span>
            <span id="val-aec-dereverb-str" class="ra-param-val">{{ num(nodeState.dereverbStrength, 45) }}%</span>
          </div>
          <input type="range" aria-label="Dereverb Strength" class="ra-param-slider" v-bind="AecUiConstants.STRENGTH_SLIDER" :value="num(nodeState.dereverbStrength, 45)" @input="nodeState.dereverbStrength = parseFloat(inputValue($event))">
        </div>
      </template>
    </SubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><AecDiagCard /></template>
      <template #echo>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Cancel Speakers Feedback Loop</span><HelpBtn help-key="aec_loop" /></span>
            <span class="ra-param-val">{{ cancelLoop ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Cancel Speakers Feedback Loop">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': cancelLoop }" :aria-pressed="cancelLoop" @click="applyPopupToggle('cancelSpeakerLoop', true)">On</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !cancelLoop }" :aria-pressed="!cancelLoop" @click="applyPopupToggle('cancelSpeakerLoop', false)">Off</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Speaker Loopback Endpoint</span><HelpBtn help-key="aec_ref_device" /></span>
          </div>
          <select v-select-face aria-label="Speaker Loopback Endpoint" id="aec-ref-device-select" class="ra-form-select ra-aec-ref-select" @change="onRefDevice">
            <option :value="DEFAULT_SPEAKER_ID" :selected="refDev === DEFAULT_SPEAKER_ID">Windows Default Playback Speakers (Auto)</option>
            <option v-for="o in refOptions" :key="o.id" :value="o.id" :selected="refDev === o.id">{{ o.label }}</option>
          </select>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>AEC Cancellation Strength</span><HelpBtn help-key="aec_strength" /></span>
            <span id="val-aec-strength" class="ra-param-val">{{ num(nodeState.aecStrength, AecMacroUiConstants.DEFAULT_STRENGTH_PCT) }}%</span>
          </div>
          <input type="range" aria-label="AEC Cancellation Strength" class="ra-param-slider" v-bind="AecUiConstants.STRENGTH_SLIDER" :value="num(nodeState.aecStrength, AecMacroUiConstants.DEFAULT_STRENGTH_PCT)" @input="nodeState.aecStrength = parseFloat(inputValue($event))">
        </div>
        <ParamSlider :slider="tailSlider" @change="nodeState[tailSlider.key] = $event" />
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Delay Alignment Mode</span><HelpBtn help-key="aec_delay" /></span>
            <span class="ra-param-val">{{ delayMode === 'auto' ? 'Auto (GCC-PHAT)' : 'Manual' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Delay Alignment Mode">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': delayMode === 'auto' }" :aria-pressed="delayMode === 'auto'" @click="applyPopupToggle('delayMode', 'auto')">Auto</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': delayMode === 'manual' }" :aria-pressed="delayMode === 'manual'" @click="applyPopupToggle('delayMode', 'manual')">Manual</button>
          </div>
        </div>
        <ParamSlider :slider="manualDelaySlider" @change="nodeState[manualDelaySlider.key] = $event" />
      </template>
      <template #suppression>
        <ParamSlider v-for="slider in suppressionSliders" :key="slider.id" :slider="slider" @change="nodeState[slider.key] = $event" />
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Divergence Guard</span><HelpBtn help-key="aec_guard" /></span>
            <span class="ra-param-val">{{ divGuard ? 'Active' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Divergence Guard">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': divGuard }" :aria-pressed="divGuard" @click="applyPopupToggle('divergenceGuard', true)">On</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !divGuard }" :aria-pressed="!divGuard" @click="applyPopupToggle('divergenceGuard', false)">Off</button>
          </div>
        </div>
      </template>
      <template #reverb>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Room Echo / Dereverb</span><HelpBtn help-key="aec_dereverb" /></span>
            <span class="ra-param-val">{{ dereverbOn ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Room Echo / Dereverb">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': dereverbOn }" :aria-pressed="dereverbOn" @click="applyPopupToggle('dereverbEnabled', true)">On</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !dereverbOn }" :aria-pressed="!dereverbOn" @click="applyPopupToggle('dereverbEnabled', false)">Off</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Dereverb Strength</span><HelpBtn help-key="aec_dereverb" /></span>
            <span id="val-aec-dereverb-str" class="ra-param-val">{{ num(nodeState.dereverbStrength, 45) }}%</span>
          </div>
          <input type="range" aria-label="Dereverb Strength" class="ra-param-slider" v-bind="AecUiConstants.STRENGTH_SLIDER" :value="num(nodeState.dereverbStrength, 45)" @input="nodeState.dereverbStrength = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Room RT60 Decay</span><HelpBtn help-key="aec_rt60" /></span>
            <span id="val-aec-rt60" class="ra-param-val">{{ num(nodeState.roomRt60Ms, 450) }} ms</span>
          </div>
          <input type="range" aria-label="Room RT60 Decay" class="ra-param-slider" v-bind="AecUiConstants.ROOM_RT60_SLIDER" :value="num(nodeState.roomRt60Ms, 450)" @input="nodeState.roomRt60Ms = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Early Reflection Protection</span><HelpBtn help-key="aec_early" /></span>
            <span id="val-aec-early" class="ra-param-val">{{ num(nodeState.earlyReflectMs, 32) }} ms</span>
          </div>
          <input type="range" aria-label="Early Reflection Protection" class="ra-param-slider" v-bind="AecUiConstants.EARLY_REFLECT_SLIDER" :value="num(nodeState.earlyReflectMs, 32)" @input="nodeState.earlyReflectMs = parseFloat(inputValue($event))">
        </div>
      </template>
    </SubTabs>
  </div>
</template>
