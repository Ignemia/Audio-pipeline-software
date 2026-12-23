<script setup lang="ts">
import { TOAST_NORMAL_MS } from '../constants/toastConstants';
import { computed, ref } from 'vue';
import {
  BUFFER_SIZE_OPTIONS,
  bufferOptionFor,
  bufferSizeToIndex,
  indexToBufferSize,
} from '../constants/bufferSizePresets';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import {
  applyGlobalPopup,
  cancelGlobalPopup,
  globalTemp,
  MONITOR_BROWSER_PREFIX,
  MONITOR_SERVER_PREFIX,
  onSelectGlobalMic,
  onSelectGlobalOverarching,
  selectGlobalMode,
  setGameWarning,
  setGlobalTempBuffer,
} from '../workstation/wsGlobalPopup';
import { globalState } from '../workstation/wsState';
import { showToast } from '../workstation/wsBridge';
import { exportSettings, importSettingsFile, SettingsTransferConstants } from '../workstation/wsSettingsTransfer';
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import { micOptionsFor } from '../workstation/micOptions';
import { grantMonitorOutputLabels, monitorOutput } from '../workstation/wsMonitorOutput';
import { outputRouting } from '../workstation/wsOutputRouting';
import { openProfiles } from '../workstation/profilesApi';
import { bridge, ui } from '../workstation/wsState';
import { resetAllSettings } from '../workstation/wsSync';

const OVERARCHING_OPTIONS = [
  { value: 'close_balanced', label: '🎙️ Mic Closer to Face · Balanced Room' },
  { value: 'close_noisy', label: '🔊 Mic Closer to Face · Noisy Room / Mechanical Keyboard' },
  { value: 'close_construction', label: '🪟 Mic Closer to Face · Construction Behind Closed Window' },
  { value: 'far_quiet', label: '📏 Mic Further from Face (30–50 cm) · Quiet Room' },
  { value: 'far_noisy', label: '🚗 Mic Further from Face (30–50 cm) · Noisy / Street Traffic' },
  { value: 'broadcast_pro', label: '📻 Pro Broadcast Studio · Warm & Crisp Dynamic Control' },
  { value: 'custom', label: '✨ Custom (Per-Node Tweaked)' },
];

const fileInputRef = ref<HTMLInputElement | null>(null);

const micOptions = computed(() => micOptionsFor(bridge.inputDevices));
const B = MONITOR_BROWSER_PREFIX;
const S = MONITOR_SERVER_PREFIX;
const browserMonitorOptions = computed(() => {
  const opts = [{ value: B + MonitorOutputDeviceCatalog.DEFAULT_LABEL, label: 'Browser Page Output (Active OS Output Device)' }];
  if (monitorOutput.routingSupported) for (const d of monitorOutput.devices) opts.push({ value: B + d.label, label: d.label });
  const saved = globalTemp.monitorChoice;
  if (saved.startsWith(B) && !opts.some((o) => o.value === saved)) {
    const name = saved.slice(B.length);
    opts.push({ value: saved, label: `${name} (${monitorOutput.labelsHidden ? 'names hidden' : 'not connected'})` });
  }
  return opts;
});
const serverMonitorOptions = computed(() => {
  const opts = [{ value: S, label: 'Server default output device' }];
  for (const d of outputRouting.serverOutputs) if (!d.is_virtual) opts.push({ value: S + d.name, label: d.name });
  const saved = globalTemp.monitorChoice;
  if (saved.startsWith(S) && !opts.some((o) => o.value === saved)) {
    opts.push({ value: saved, label: `${saved.slice(S.length)} (not connected)` });
  }
  return opts;
});
const isServerChoice = computed(() => globalTemp.monitorChoice.startsWith(S));
const bufferSliderIndex = computed(() => bufferSizeToIndex(globalTemp.buffer));
const activeBufferOption = computed(() => bufferOptionFor(globalTemp.buffer));
const summary = computed(() => OVERARCHING_PRESETS[globalTemp.overarching]?.summary ?? '');
const transferTitle = computed(() => (bridge.online ? SettingsTransferConstants.EXPORT_HINT : SettingsTransferConstants.OFFLINE_HINT));

function onBufferSliderInput(ev: Event): void {
  const idx = parseInt((ev.target as HTMLInputElement).value, 10);
  setGlobalTempBuffer(indexToBufferSize(idx));
}

function selectBufferPreset(samples: number): void {
  setGlobalTempBuffer(String(samples));
}

function onMicChange(ev: Event): void {
  onSelectGlobalMic((ev.target as HTMLSelectElement).value);
}

/** Close the settings and open the usage question. */
function showProfiles(): void {
  cancelGlobalPopup();
  void openProfiles();
}

function openImport(): void {
  if (!bridge.online) {
    showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', TOAST_NORMAL_MS);
    return;
  }
  if (!fileInputRef.value) return;
  fileInputRef.value.value = '';
  fileInputRef.value.click();
}

function onFileChange(ev: Event): void {
  const input = ev.target as HTMLInputElement;
  const file = input.files && input.files[0];
  input.value = '';
  if (file) void importSettingsFile(file);
}
</script>

<template>
  <div id="global-modal" class="ra-modal-overlay" :class="{ 'is-open': ui.globalOpen }">
    <div class="ra-modal-window">
      <div class="ra-modal-header">
        <div class="ra-modal-title">⚙️ Application Settings</div>
        <button class="ra-btn-secondary" style="padding: 2px 8px; font-size: 13px;" @click="cancelGlobalPopup()">✕</button>
      </div>
      <div class="ra-modal-body">
        <div class="ra-settings-section-title">Workstation Mode</div>
        <div class="ra-workstation-mode-grid">
          <div id="card-mode-basic" class="ra-workstation-mode-card" :class="{ 'is-active': globalTemp.mode !== 'adv' }" @click="selectGlobalMode('basic')">
            <div class="ra-mode-card-header">
              <span class="ra-mode-card-title">🛡️ Basic</span>
              <span class="ra-mode-card-radio"><span class="ra-mode-card-radio-inner"></span></span>
            </div>
          </div>
          <div id="card-mode-adv" class="ra-workstation-mode-card" :class="{ 'is-active': globalTemp.mode === 'adv' }" @click="selectGlobalMode('adv')">
            <div class="ra-mode-card-header">
              <span class="ra-mode-card-title">⚙️ Advanced</span>
              <span class="ra-mode-card-radio"><span class="ra-mode-card-radio-inner"></span></span>
            </div>
          </div>
        </div>

        <hr style="border:none; border-top:1px solid var(--border); margin:4px 0;">

        <div class="ra-settings-section-title">Overarching Application Preset (Configures Entire Pipeline)</div>
        <div class="ra-overarching-preset-card">
          <select id="global-overarching-select" class="ra-overarching-select" :value="globalTemp.overarching" @change="onSelectGlobalOverarching(($event.target as HTMLSelectElement).value)">
            <option v-for="o in OVERARCHING_OPTIONS" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
          <div id="overarching-summary" class="ra-preset-details-summary">{{ summary }}</div>
        </div>
        <button id="btn-open-profiles" class="ra-btn-secondary ra-align-start" @click="showProfiles()">Set up for what I do…</button>

        <hr style="border:none; border-top:1px solid var(--border); margin:4px 0;">

        <div class="ra-settings-section-title">Gaming</div>
        <label class="ra-form-label ra-check-row">
          <input id="chk-game-warning" type="checkbox" :checked="globalState.gameWarning" @change="setGameWarning(($event.target as HTMLInputElement).checked)">
          <span>Warn me when a game starts while a demanding noise removal model is loaded</span>
        </label>

        <hr style="border:none; border-top:1px solid var(--border); margin:4px 0;">

        <div class="ra-settings-section-title">Hardware Audio Endpoints</div>
        <div class="ra-form-group">
          <label class="ra-form-label" for="cfg-mic">Microphone Hardware Input</label>
          <select id="cfg-mic" class="ra-form-select" :value="globalTemp.mic" @change="onMicChange">
            <option v-for="o in micOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
        <div class="ra-form-group">
          <label class="ra-form-label">Monitor Output Target</label>
          <select id="cfg-phones" v-model="globalTemp.monitorChoice" class="ra-form-select">
            <optgroup label="Through this browser page">
              <option v-for="o in browserMonitorOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
            </optgroup>
            <optgroup v-if="bridge.online" label="Directly from the server (no browser needed)">
              <option v-for="o in serverMonitorOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
            </optgroup>
          </select>
          <div v-if="isServerChoice" class="ra-form-hint">
            The server plays the monitor straight into this device, with lower latency and no browser tab needed.
            🎧 Monitor in the top bar still switches it on and off.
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
        <div class="ra-form-group">
          <div class="ra-buf-header">
            <label class="ra-form-label" for="cfg-buffer">Buffer Size (Latency)</label>
            <span class="ra-buf-badge">
              {{ activeBufferOption.samples }} samples · {{ activeBufferOption.latencyMs }} · {{ activeBufferOption.tier }}
            </span>
          </div>
          <div class="ra-buf-slider-wrap">
            <input
              id="cfg-buffer"
              type="range"
              class="ra-buf-range"
              :min="0"
              :max="BUFFER_SIZE_OPTIONS.length - 1"
              step="1"
              :value="bufferSliderIndex"
              :aria-valuetext="`${activeBufferOption.samples} samples (${activeBufferOption.latencyMs})`"
              @input="onBufferSliderInput"
            >
            <div class="ra-buf-ticks">
              <button
                v-for="(opt, idx) in BUFFER_SIZE_OPTIONS"
                :key="opt.samples"
                type="button"
                class="ra-buf-tick"
                :class="{ 'is-active': idx === bufferSliderIndex }"
                @click="selectBufferPreset(opt.samples)"
              >{{ opt.samples }}</button>
            </div>
          </div>
          <div class="ra-buf-desc">
            <div class="ra-buf-desc-row">
              <span class="ra-buf-desc-tag ra-buf-desc-tag--pro">Choose when:</span>
              <span>{{ activeBufferOption.chooseWhen }}</span>
            </div>
            <div class="ra-buf-desc-row">
              <span class="ra-buf-desc-tag ra-buf-desc-tag--con">Avoid when:</span>
              <span>{{ activeBufferOption.avoidWhen }}</span>
            </div>
          </div>
          <div v-if="globalTemp.bufferAutoMatched" class="ra-buf-auto-note">
            ⚡ {{ globalTemp.bufferAutoNote }}
          </div>
        </div>
        <div style="background: rgba(17, 205, 239, 0.1); border: 1px solid rgba(17, 205, 239, 0.3); border-radius: 6px; padding: 10px; font-size: 11px; line-height: 1.45;">
          <b style="color: #11cdef;">✓ IN-BROWSER MONITOR &amp; A/B RECORDER READY</b><br>
          <span style="color: var(--text-muted);">Toggle <b>🎧 Monitor</b> in the top bar to hear live 48 kHz
            audio directly through this browser tab, or use <b>⏺ Rec A/B</b> to capture synchronized Raw Mic vs.
            Filter WAV tracks while you keep listening. To feed Discord, OBS or Zoom, open the
            <b>Output</b> node and pick a virtual input under <b>Stream Into Virtual Input</b>.</span>
        </div>
        <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; margin-top:8px; padding:8px 10px; background:rgba(255,255,255,0.03); border:1px solid var(--border); border-radius:6px; font-size:11px;">
          <div style="min-width:0;">
            <div style="color:var(--text-muted); font-weight:600;">💾 Local Settings Storage</div>
            <div id="settings-storage-path"
              style="color:var(--text-dim); font-family:monospace; font-size:10px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:300px;"
              :title="ui.storagePath === 'Not connected (Mockup Mode)' ? 'Local settings file path' : ui.storagePath">{{ ui.storagePath }}</div>
          </div>
          <div class="ra-settings-io-actions">
            <button id="btn-export-settings" type="button" class="ra-btn-secondary" style="padding:4px 10px; font-size:11px; flex-shrink:0;"
              :disabled="!bridge.online" :title="transferTitle" @click="exportSettings()">↓ Export Settings</button>
            <button id="btn-import-settings" type="button" class="ra-btn-secondary" style="padding:4px 10px; font-size:11px; flex-shrink:0;"
              :disabled="!bridge.online" :title="transferTitle" @click="openImport">↑ Import Settings</button>
            <button type="button" class="ra-btn-secondary" style="padding:4px 10px; font-size:11px; flex-shrink:0;" @click="resetAllSettings()">↺ Reset Defaults</button>
          </div>
        </div>
        <input id="settings-import-input" ref="fileInputRef" type="file" accept=".json,application/json" hidden @change="onFileChange">
      </div>
      <div class="ra-modal-footer">
        <button class="ra-btn-secondary" @click="cancelGlobalPopup()">Cancel</button>
        <button class="ra-btn-primary" @click="applyGlobalPopup()">OK</button>
      </div>
    </div>
  </div>
</template>
