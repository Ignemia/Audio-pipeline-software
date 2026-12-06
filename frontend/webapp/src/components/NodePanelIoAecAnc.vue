<script setup lang="ts">
import { computed } from 'vue';
import { RaHelpButton } from '@shared/index';
import { PARAM_CLARIFICATIONS } from '../constants/clarifications';
import type { AudioDeviceItem, ConfigMode, NodeBaseState, NodeId } from '../types/pipeline';

const props = defineProps<{
  nodeId: NodeId;
  state: NodeBaseState;
  mode: ConfigMode;
  inputDevices: AudioDeviceItem[];
  playbackOutputs: AudioDeviceItem[];
  loopbackDevices: AudioDeviceItem[];
  echoBurstPlaying: boolean;
  keepAecOnMonitor: boolean;
  telemetry?: Record<string, unknown>;
}>();

const emit = defineEmits<{
  (e: 'param-change'): void;
  (e: 'input-mic-change', name: string): void;
  (e: 'toggle-echo-burst'): void;
  (e: 'sync-loopback', deviceId: string, enabled: boolean): void;
  (e: 'toggle-keep-aec', enabled: boolean): void;
}>();

const erleDb = computed(() => Number(props.telemetry?.erle_db ?? 0).toFixed(1));
const howlDetected = computed(() => Boolean(props.telemetry?.howl_detected));
</script>

<template>
  <div v-if="nodeId === 'input'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <div class="ra-ctrl-row">
        <label for="input-mic-select">Microphone Input</label>
        <select
          id="input-mic-select"
          class="ra-field-input"
          :value="String(state.dev ?? '')"
          @change="state.dev = ($event.target as HTMLSelectElement).value; emit('input-mic-change', String(state.dev)); emit('param-change')"
        >
          <option v-if="inputDevices.length === 0" :value="String(state.dev ?? 'Default Microphone')">{{ state.dev }}</option>
          <option v-for="d in inputDevices" :key="d.index" :value="d.name">{{ d.name }}</option>
        </select>
      </div>
      <div class="ra-ctrl-row">
        <span>Digital Preamp Trim</span>
        <span class="ra-mono">{{ Number(state.trim ?? 0).toFixed(1) }} dB</span>
      </div>
      <input type="range" class="ra-ctrl-slider" min="-18" max="24" step="0.5" :value="Number(state.trim ?? 0)" @input="state.trim = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      <template v-if="mode === 'adv'">
        <label class="ra-ctrl-row"><input type="checkbox" :checked="Boolean(state.dcBlock)" @change="state.dcBlock = ($event.target as HTMLInputElement).checked; emit('param-change')" /> DC Offset Block Filter</label>
        <label class="ra-ctrl-row"><input type="checkbox" :checked="Boolean(state.phaseInvert)" @change="state.phaseInvert = ($event.target as HTMLInputElement).checked; emit('param-change')" /> Invert Polarity (180 deg)</label>
        <div class="ra-ctrl-row"><span>Gain Smooth (ms)</span><span class="ra-mono">{{ state.gainSmoothMs ?? 5 }} ms</span></div>
        <input type="range" class="ra-ctrl-slider" min="1" max="50" step="1" :value="Number(state.gainSmoothMs ?? 5)" @input="state.gainSmoothMs = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      </template>
    </div>
  </div>

  <div v-else-if="nodeId === 'aec'" class="ra-ctrl-stack">
    <div id="aec-diag-howl" class="ra-banner-warn">
      <div class="ra-ctrl-row">
        <span>{{ howlDetected ? 'Feedback risk detected — verify headphones or enable Keep AEC during Solo.' : 'STANDBY (NO SPEAKER REF) — select loopback output or run Echo Test Burst to verify cancellation.' }}</span>
        <label class="ra-ctrl-row"><input type="checkbox" :checked="keepAecOnMonitor" @change="emit('toggle-keep-aec', ($event.target as HTMLInputElement).checked)" /> Keep AEC</label>
      </div>
    </div>

    <div class="ra-ctrl-grid">
      <div class="ra-ctrl-card">
        <div class="ra-ctrl-row">
          <span>Speaker Bleed Cancel <RaHelpButton :item="PARAM_CLARIFICATIONS.cancelSpeakerLoop" /></span>
          <input type="checkbox" :checked="Boolean(state.cancelSpeakerLoop)" @change="state.cancelSpeakerLoop = ($event.target as HTMLInputElement).checked; emit('param-change')" />
        </div>
        <div class="ra-ctrl-row">
          <span>AEC Strength <RaHelpButton :item="PARAM_CLARIFICATIONS.aecStrength" /></span>
          <span class="ra-mono">{{ state.aecStrength ?? 75 }}%</span>
        </div>
        <input type="range" class="ra-ctrl-slider" min="0" max="100" step="1" :value="Number(state.aecStrength ?? 75)" @input="state.aecStrength = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        <div class="ra-ctrl-row">
          <span>Spectral Dereverb <RaHelpButton :item="PARAM_CLARIFICATIONS.dereverbEnabled" /></span>
          <input type="checkbox" :checked="Boolean(state.dereverbEnabled)" @change="state.dereverbEnabled = ($event.target as HTMLInputElement).checked; emit('param-change')" />
        </div>
        <div v-if="state.dereverbEnabled" class="ra-ctrl-row">
          <span>Dereverb Amount</span><span class="ra-mono">{{ state.dereverbStrength ?? 45 }}%</span>
        </div>
        <input v-if="state.dereverbEnabled" type="range" class="ra-ctrl-slider" min="0" max="100" step="1" :value="Number(state.dereverbStrength ?? 45)" @input="state.dereverbStrength = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      </div>

      <div class="ra-ctrl-card">
        <label for="aec-ref-device-select">WASAPI Loopback Reference</label>
        <select id="aec-ref-device-select" class="ra-field-input" :value="String(state.refDevice ?? 'default')" @change="state.refDevice = ($event.target as HTMLSelectElement).value; emit('sync-loopback', String(state.refDevice), Boolean(state.cancelSpeakerLoop)); emit('param-change')">
          <option value="default">System Default Playback</option>
          <option v-for="d in loopbackDevices" :key="d.index" :value="String(d.index)">{{ d.name }}</option>
        </select>
        <div class="ra-ctrl-row"><span>Measured ERLE</span><span class="ra-mono">{{ erleDb }} dB</span></div>
        <button id="btn-aec-echo-burst" type="button" class="ra-btn ra-btn--primary" @click="emit('toggle-echo-burst')">
          {{ echoBurstPlaying ? 'Stop Echo Test Burst' : 'Play Echo Test Burst' }}
        </button>
        <template v-if="mode === 'adv'">
          <div class="ra-ctrl-row"><span>Filter Tail (ms)</span><span class="ra-mono">{{ state.tailMs ?? 128 }} ms</span></div>
          <input type="range" class="ra-ctrl-slider" min="32" max="256" step="16" :value="Number(state.tailMs ?? 128)" @input="state.tailMs = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
          <div class="ra-ctrl-row"><span>DTD Sensitivity</span><span class="ra-mono">{{ Number(state.dtdSensitivity ?? 0.55).toFixed(2) }}</span></div>
          <input type="range" class="ra-ctrl-slider" min="0.1" max="0.95" step="0.05" :value="Number(state.dtdSensitivity ?? 0.55)" @input="state.dtdSensitivity = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        </template>
      </div>
    </div>
  </div>

  <div v-else-if="nodeId === 'anc_input' || nodeId === 'anc_filter'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <template v-if="nodeId === 'anc_input'">
        <div class="ra-ctrl-row"><span>Ref Mic Trim</span><span class="ra-mono">{{ state.trim ?? 0 }} dB</span></div>
        <input type="range" class="ra-ctrl-slider" min="-18" max="18" step="0.5" :value="Number(state.trim ?? 0)" @input="state.trim = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        <div class="ra-ctrl-row"><span>Acoustic Delay Comp</span><span class="ra-mono">{{ state.delayComp ?? 2.5 }} ms</span></div>
        <input type="range" class="ra-ctrl-slider" min="0" max="15" step="0.1" :value="Number(state.delayComp ?? 2.5)" @input="state.delayComp = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      </template>
      <template v-else>
        <div class="ra-ctrl-row"><span>Cancellation Depth</span><span class="ra-mono">{{ state.depthDb ?? -18 }} dB</span></div>
        <input type="range" class="ra-ctrl-slider" min="-36" max="0" step="1" :value="Number(state.depthDb ?? -18)" @input="state.depthDb = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        <div class="ra-ctrl-row"><span>Leakage Protection</span><span class="ra-mono">{{ state.leakProtect ?? 45 }}%</span></div>
        <input type="range" class="ra-ctrl-slider" min="0" max="100" step="1" :value="Number(state.leakProtect ?? 45)" @input="state.leakProtect = parseInt(($event.target as HTMLInputElement).value, 10); emit('param-change')" />
      </template>
    </div>
  </div>

  <div v-else-if="nodeId === 'output'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <div class="ra-ctrl-row"><span>Virtual Output Destination</span><span class="ra-mono">{{ state.dest }}</span></div>
      <select v-if="playbackOutputs.length > 0" class="ra-field-input" :value="String(state.dest ?? '')" @change="state.dest = ($event.target as HTMLSelectElement).value; emit('param-change')">
        <option v-for="d in playbackOutputs" :key="d.index" :value="d.name">{{ d.name }}</option>
      </select>
      <div class="ra-ctrl-row"><span>Master Output Gain</span><span class="ra-mono">{{ Number(state.gain ?? 0).toFixed(1) }} dB</span></div>
      <input type="range" class="ra-ctrl-slider" min="-24" max="12" step="0.5" :value="Number(state.gain ?? 0)" @input="state.gain = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      <div class="ra-ctrl-row"><span>Output Hard Ceiling</span><span class="ra-mono">{{ Number(state.outputCap ?? 0).toFixed(1) }} dBFS</span></div>
      <input type="range" class="ra-ctrl-slider" min="-12" max="0" step="0.1" :value="Number(state.outputCap ?? 0)" @input="state.outputCap = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
    </div>
  </div>
</template>
