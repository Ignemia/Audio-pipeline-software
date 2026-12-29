<script setup lang="ts">
import { computed } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import { shownGameWarning } from '../workstation/settingsDraft';
import { askForUsage } from '../workstation/profilesStore';
import { settingsDraft, onSelectGlobalOverarching, setGameWarning } from '../workstation/settingsEdit';
import { globalState } from '../workstation/wsState';

const OVERARCHING_OPTIONS = Object.entries(OVERARCHING_PRESETS).map(([value, preset]) => ({ value, label: preset.label }));

const summary = computed(() => OVERARCHING_PRESETS[settingsDraft.overarching]?.summary ?? '');
</script>

<template>
  <div class="ra-settings__group">
    <div class="ra-settings__title">Set Up Everything at Once</div>
    <div class="ra-profile-card">
      <select v-select-face id="ra-global-overarching-select" class="ra-profile-card__select" aria-label="Application preset" :value="settingsDraft.overarching" @change="onSelectGlobalOverarching(($event.target as HTMLSelectElement).value)">
        <option v-for="option in OVERARCHING_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
      </select>
      <div id="ra-overarching-summary" class="ra-profile-card__summary">{{ summary }}</div>
    </div>
    <button id="ra-btn-open-profiles" type="button" class="ra-btn ra-btn--secondary ra-align-start" @click="askForUsage()">Set up for what I do…</button>
    <hr class="ra-settings__line">
    <div class="ra-settings__title">Gaming</div>
    <label class="ra-field__label ra-check-row">
      <input id="ra-chk-game-warning" type="checkbox" :checked="shownGameWarning(settingsDraft.gameWarning, globalState.gameWarning)" @change="setGameWarning(($event.target as HTMLInputElement).checked)">
      <span>Warn me when a game starts while a demanding noise removal model is loaded</span>
    </label>
  </div>
</template>
