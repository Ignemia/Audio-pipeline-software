<script setup lang="ts">
import { computed } from 'vue';
import { SYSTEM_SPEAKERS_TEXT } from '../constants/monitorOutput';
import { audioDevices } from '../workstation/audioDevices';
import { connection } from '../workstation/connection';
import { unlistedReason, withSavedDevice } from '../workstation/deviceOptions';
import { micListValue, micOptionsFor } from '../workstation/micOptions';
import { settingsDraft, monitorChoiceOf, onSelectGlobalMic } from '../workstation/settingsEdit';
import { grantMonitorOutputLabels, monitorOutput } from '../workstation/wsMonitorOutput';
import { outputRouting } from '../workstation/wsOutputRouting';

const micOptions = computed(() => micOptionsFor(audioDevices.inputDevices, settingsDraft.mic, outputRouting.devicesRead, settingsDraft.micSystem));
const selectedMic = computed(() => micListValue(audioDevices.inputDevices, settingsDraft.mic, settingsDraft.micSystem));
const browserMonitorOptions = computed(() => {
  const opts = [{ value: monitorChoiceOf(false, ''), label: `This page (${SYSTEM_SPEAKERS_TEXT})` }];
  if (monitorOutput.routingSupported) for (const device of monitorOutput.devices) opts.push({ value: monitorChoiceOf(false, device.label), label: device.label });
  const saved = settingsDraft.monitorChoice;
  if (saved.target !== 'browser') return opts;
  return withSavedDevice(opts, saved, monitorOutput.labelsHidden ? 'names hidden' : 'not connected');
});
const serverMonitorOptions = computed(() => {
  const opts = [{ value: monitorChoiceOf(true, ''), label: 'Default output device' }];
  for (const device of outputRouting.serverOutputs) if (!device.is_virtual) opts.push({ value: monitorChoiceOf(true, device.name), label: device.name });
  const saved = settingsDraft.monitorChoice;
  return saved.target === 'hardware' ? withSavedDevice(opts, saved, unlistedReason(outputRouting.devicesRead)) : opts;
});
const isServerChoice = computed(() => settingsDraft.monitorChoice.target === 'hardware');

/** Take the picked microphone into the settings. */
function onMicChange(ev: Event): void {
  onSelectGlobalMic((ev.target as HTMLSelectElement).value);
}
</script>

<template>
  <div class="ra-field">
    <label class="ra-field__label" for="ra-cfg-mic">Microphone</label>
    <select v-select-face id="ra-cfg-mic" class="ra-select" :value="selectedMic" @change="onMicChange">
      <option v-for="option in micOptions" :key="option.value" :value="option.value">{{ option.label }}</option>
    </select>
  </div>
  <div class="ra-field">
    <label class="ra-field__label" for="ra-cfg-phones">Where You Hear Yourself</label>
    <select v-select-face id="ra-cfg-phones" v-model="settingsDraft.monitorChoice" class="ra-select">
      <optgroup label="Through this browser page">
        <option v-for="option in browserMonitorOptions" :key="option.value.device" :value="option.value">{{ option.label }}</option>
      </optgroup>
      <optgroup v-if="connection.online" label="Directly from the app (no browser needed)">
        <option v-for="option in serverMonitorOptions" :key="option.value.device" :value="option.value">{{ option.label }}</option>
      </optgroup>
    </select>
    <div v-if="isServerChoice" class="ra-hint">
      The app plays the monitor straight into this device, with lower latency and no browser tab needed.
      The headphones button in the graph view still switches it on and off.
    </div>
    <div v-else-if="!monitorOutput.routingSupported" class="ra-hint">
      Choosing another device needs Chrome or Edge. This browser plays on {{ SYSTEM_SPEAKERS_TEXT }}.
    </div>
    <div v-else-if="monitorOutput.labelsHidden" class="ra-hint">
      The browser hides device names until this page has microphone permission. The app still captures your mic;
      the page only asks so it can list outputs.
      <button type="button" class="ra-btn ra-btn--secondary" @click="grantMonitorOutputLabels()">Show device names</button>
    </div>
  </div>
</template>
