<script setup lang="ts">
import { computed } from 'vue';
import { MONITOR_DEFAULT_LABEL } from '../constants/monitorOutput';
import { withSavedDevice } from '../workstation/deviceOptions';
import { micOptionsFor } from '../workstation/micOptions';
import { settingsDraft, monitorChoiceOf, onSelectGlobalMic } from '../workstation/settingsEdit';
import { grantMonitorOutputLabels, monitorOutput } from '../workstation/wsMonitorOutput';
import { outputRouting } from '../workstation/wsOutputRouting';
import { bridge } from '../workstation/wsState';

const micOptions = computed(() => {
  const opts = micOptionsFor(bridge.inputDevices);
  return bridge.inputDevices.length > 0 ? withSavedDevice(opts, settingsDraft.mic) : opts;
});
const browserMonitorOptions = computed(() => {
  const opts = [{ value: monitorChoiceOf(false, MONITOR_DEFAULT_LABEL), label: 'Browser Page Output (Active OS Output Device)' }];
  if (monitorOutput.routingSupported) for (const d of monitorOutput.devices) opts.push({ value: monitorChoiceOf(false, d.label), label: d.label });
  const saved = settingsDraft.monitorChoice;
  if (saved.target !== 'browser') return opts;
  return withSavedDevice(opts, saved, monitorOutput.labelsHidden ? 'names hidden' : 'not connected');
});
const serverMonitorOptions = computed(() => {
  const opts = [{ value: monitorChoiceOf(true, ''), label: 'Server default output device' }];
  for (const d of outputRouting.serverOutputs) if (!d.is_virtual) opts.push({ value: monitorChoiceOf(true, d.name), label: d.name });
  const saved = settingsDraft.monitorChoice;
  return saved.target === 'hardware' ? withSavedDevice(opts, saved) : opts;
});
const isServerChoice = computed(() => settingsDraft.monitorChoice.target === 'hardware');

/** Take the picked microphone into the settings. */
function onMicChange(ev: Event): void {
  onSelectGlobalMic((ev.target as HTMLSelectElement).value);
}
</script>

<template>
  <div class="ra-form-group">
    <label class="ra-form-label" for="cfg-mic">Microphone Hardware Input</label>
    <select v-select-face id="cfg-mic" class="ra-form-select" :value="settingsDraft.mic" @change="onMicChange">
      <option v-for="o in micOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
    </select>
  </div>
  <div class="ra-form-group">
    <label class="ra-form-label" for="cfg-phones">Monitor Output Target</label>
    <select v-select-face id="cfg-phones" v-model="settingsDraft.monitorChoice" class="ra-form-select">
      <optgroup label="Through this browser page">
        <option v-for="o in browserMonitorOptions" :key="o.value.device" :value="o.value">{{ o.label }}</option>
      </optgroup>
      <optgroup v-if="bridge.online" label="Directly from the server (no browser needed)">
        <option v-for="o in serverMonitorOptions" :key="o.value.device" :value="o.value">{{ o.label }}</option>
      </optgroup>
    </select>
    <div v-if="isServerChoice" class="ra-form-hint">
      The server plays the monitor straight into this device, with lower latency and no browser tab needed.
      The headphones button in the graph view still switches it on and off.
    </div>
    <div v-else-if="!monitorOutput.routingSupported" class="ra-form-hint">
      Choosing a monitor device needs Chrome or Edge. This browser plays the monitor on the OS default output.
    </div>
    <div v-else-if="monitorOutput.labelsHidden" class="ra-form-hint">
      The browser hides device names until this page has microphone permission. The server still captures your mic;
      the page only asks so it can list outputs.
      <button type="button" class="ra-btn-secondary" @click="grantMonitorOutputLabels()">Show device names</button>
    </div>
  </div>
</template>
