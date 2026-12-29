<script setup lang="ts">
import { computed } from 'vue';
import { CUSTOM_PRESET_ID, OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import { shownGameWarning } from '../workstation/settingsDraft';
import { askForUsage } from '../workstation/settingsSession';
import { settingsDraft, onSelectGlobalOverarching, setGameWarning } from '../workstation/settingsEdit';
import { globalState } from '../workstation/wsState';

const OVERARCHING_OPTIONS = [
  { value: 'close_balanced', label: '🎙️ Mic Closer to Face · Balanced Room' },
  { value: 'close_noisy', label: '🔊 Mic Closer to Face · Noisy Room / Mechanical Keyboard' },
  { value: 'close_construction', label: '🪟 Mic Closer to Face · Construction Behind Closed Window' },
  { value: 'far_quiet', label: '📏 Mic Further from Face (30–50 cm) · Quiet Room' },
  { value: 'far_noisy', label: '🚗 Mic Further from Face (30–50 cm) · Noisy / Street Traffic' },
  { value: 'broadcast_pro', label: '📻 Pro Broadcast Studio · Warm & Crisp Dynamic Control' },
  { value: CUSTOM_PRESET_ID, label: '✨ Custom (Per-Node Tweaked)' },
];

const summary = computed(() => OVERARCHING_PRESETS[settingsDraft.overarching]?.summary ?? '');
</script>

<template>
  <div class="ra-settings-group">
    <div class="ra-settings-section-title">Overarching Application Preset (Configures Entire Pipeline)</div>
    <div class="ra-overarching-preset-card">
      <select v-select-face id="global-overarching-select" class="ra-overarching-select" aria-label="Application preset" :value="settingsDraft.overarching" @change="onSelectGlobalOverarching(($event.target as HTMLSelectElement).value)">
        <option v-for="o in OVERARCHING_OPTIONS" :key="o.value" :value="o.value">{{ o.label }}</option>
      </select>
      <div id="overarching-summary" class="ra-preset-details-summary">{{ summary }}</div>
    </div>
    <button id="btn-open-profiles" type="button" class="ra-btn-secondary ra-align-start" @click="askForUsage()">Set up for what I do…</button>
    <hr class="ra-settings-line">
    <div class="ra-settings-section-title">Gaming</div>
    <label class="ra-form-label ra-check-row">
      <input id="chk-game-warning" type="checkbox" :checked="shownGameWarning(settingsDraft.gameWarning, globalState.gameWarning)" @change="setGameWarning(($event.target as HTMLInputElement).checked)">
      <span>Warn me when a game starts while a demanding noise removal model is loaded</span>
    </label>
  </div>
</template>
