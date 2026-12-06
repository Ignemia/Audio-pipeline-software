<script setup lang="ts">
import { computed, ref } from 'vue';
import { RaModal } from '@shared/index';
import { OVERARCHING_PRESETS } from '../constants/presets';
import type { AudioDeviceItem, GlobalState, SettingsImportReport } from '../types/pipeline';

const props = defineProps<{
  open: boolean;
  globalState: GlobalState;
  inputDevices: AudioDeviceItem[];
  playbackOutputs: AudioDeviceItem[];
  online: boolean;
  importReport: SettingsImportReport | null;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'apply-preset', key: string): void;
  (e: 'save-snapshot'): void;
  (e: 'reset-all'): void;
  (e: 'export-settings'): void;
  (e: 'import-file', file: File): void;
  (e: 'close-report'): void;
}>();

const fileInputRef = ref<HTMLInputElement | null>(null);
const selectedPreset = ref(props.globalState.activeOverarching);
const presetSummary = computed(() => OVERARCHING_PRESETS[selectedPreset.value]?.summary ?? '');

function triggerImport(): void {
  fileInputRef.value?.click();
}

function onFileChange(ev: Event): void {
  const input = ev.target as HTMLInputElement;
  const f = input.files?.[0];
  if (f) emit('import-file', f);
  input.value = '';
}
</script>

<template>
  <RaModal :open="open" title="Global Setup & Profile Presets" modal-id="global-modal" @close="emit('close')">
    <div class="ra-ctrl-stack">
      <div class="ra-ctrl-grid">
        <div id="card-mode-basic" class="ra-ctrl-card" @click="globalState.appMode = 'basic'">
          <div class="ra-ctrl-row"><strong>Basic Mode</strong><span class="ra-pill" :class="{ 'is-accent': globalState.appMode === 'basic' }">{{ globalState.appMode === 'basic' ? 'ACTIVE' : '' }}</span></div>
          <p class="ra-text-dim">Macro sliders focused on real-world voice clarity and simplicity.</p>
        </div>
        <div id="card-mode-adv" class="ra-ctrl-card" @click="globalState.appMode = 'adv'">
          <div class="ra-ctrl-row"><strong>Advanced Mode</strong><span class="ra-pill" :class="{ 'is-accent': globalState.appMode === 'adv' }">{{ globalState.appMode === 'adv' ? 'ACTIVE' : '' }}</span></div>
          <p class="ra-text-dim">Exposes full DSP time constants, Q factors, and sidechain filters.</p>
        </div>
      </div>

      <div class="ra-ctrl-card">
        <label for="global-overarching-select">Overarching Pipeline Preset</label>
        <select id="global-overarching-select" v-model="selectedPreset" class="ra-field-input" @change="emit('apply-preset', selectedPreset)">
          <option v-for="(p, k) in OVERARCHING_PRESETS" :key="k" :value="k">{{ p.label }}</option>
        </select>
        <p id="overarching-summary" class="ra-text-dim">{{ presetSummary }}</p>
      </div>

      <div class="ra-ctrl-card">
        <div class="ra-ctrl-grid">
          <div>
            <label for="cfg-mic">Input Microphone</label>
            <select id="cfg-mic" v-model="globalState.mic" class="ra-field-input">
              <option v-if="inputDevices.length === 0" :value="globalState.mic">{{ globalState.mic }}</option>
              <option v-for="d in inputDevices" :key="d.index" :value="d.name">{{ d.name }}</option>
            </select>
          </div>
          <div>
            <label for="cfg-phones">Monitor Headphones</label>
            <select id="cfg-phones" v-model="globalState.phones" class="ra-field-input">
              <option v-if="playbackOutputs.length === 0" :value="globalState.phones">{{ globalState.phones }}</option>
              <option v-for="d in playbackOutputs" :key="d.index" :value="d.name">{{ d.name }}</option>
            </select>
          </div>
          <div>
            <label for="cfg-buffer">Block Size (samples)</label>
            <select id="cfg-buffer" v-model="globalState.buffer" class="ra-field-input">
              <option value="64">64 (1.3 ms)</option>
              <option value="128">128 (2.7 ms)</option>
              <option value="256">256 (5.3 ms)</option>
              <option value="512">512 (10.7 ms)</option>
            </select>
          </div>
        </div>
      </div>

      <div class="ra-ctrl-card">
        <div class="ra-ctrl-row">
          <span id="settings-storage-path" class="ra-text-dim">Local JSON config store · Auto-migrated schema</span>
          <div class="ra-flex-row">
            <button id="btn-export-settings" type="button" class="ra-btn ra-btn--sm" :disabled="!online" @click="emit('export-settings')">Export JSON</button>
            <button id="btn-import-settings" type="button" class="ra-btn ra-btn--sm" :disabled="!online" @click="triggerImport">Import JSON</button>
            <button type="button" class="ra-btn ra-btn--sm ra-btn--danger" :disabled="!online" @click="emit('reset-all')">Factory Reset</button>
            <input id="settings-import-input" ref="fileInputRef" type="file" accept=".json" style="display: none" @change="onFileChange" />
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <button type="button" class="ra-btn" @click="emit('close')">Close</button>
      <button type="button" class="ra-btn ra-btn--primary" @click="emit('save-snapshot'); emit('close')">Apply & Persist</button>
    </template>
  </RaModal>

  <RaModal :open="Boolean(importReport)" title="Settings Import Report" modal-id="import-report-modal" @close="emit('close-report')">
    <div v-if="importReport" class="ra-ctrl-stack">
      <p id="import-report-summary">{{ importReport.summary }}</p>
      <ul id="import-report-notes"><li v-for="(n, idx) in importReport.notes" :key="idx">{{ n }}</li></ul>
      <div id="import-report-groups" />
    </div>
    <template #footer>
      <button type="button" class="ra-btn ra-btn--primary" @click="emit('close-report')">Done</button>
    </template>
  </RaModal>
</template>
