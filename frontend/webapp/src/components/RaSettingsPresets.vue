<script setup lang="ts">
import { computed } from 'vue';
import { EARBUDS_QUESTION } from '../constants/profileText';
import { findProfile, profileOptions, profileText } from '../workstation/profileList';
import { shownGameWarning } from '../workstation/settingsDraft';
import { settingsDraft, onSelectProfile, setGameWarning, shownProfile } from '../workstation/settingsEdit';
import { globalState } from '../workstation/wsState';

const shown = computed(() => shownProfile());
const asksForEarbuds = computed(() => settingsDraft.profile !== null && findProfile(settingsDraft.profile)?.asks_for_earbuds);
</script>

<template>
  <div class="ra-settings__group">
    <div class="ra-settings__title">Set Up Everything at Once</div>
    <div class="ra-profile-card">
      <select v-select-face id="ra-settings-profile-select" class="ra-profile-card__select" aria-label="Ready-made setup" :value="shown" @change="onSelectProfile(($event.target as HTMLSelectElement).value)">
        <option v-for="option in profileOptions()" :key="option.value" :value="option.value">{{ option.label }}</option>
      </select>
      <div id="ra-settings-profile-text" class="ra-profile-card__summary">{{ profileText(shown) }}</div>
      <label v-if="asksForEarbuds" class="ra-field__label ra-check-row">
        <input id="ra-chk-settings-earbuds" v-model="settingsDraft.earbuds" type="checkbox">
        <span>{{ EARBUDS_QUESTION }}</span>
      </label>
    </div>
    <hr class="ra-settings__line">
    <div class="ra-settings__title">Gaming</div>
    <label class="ra-field__label ra-check-row">
      <input id="ra-chk-game-warning" type="checkbox" :checked="shownGameWarning(settingsDraft.gameWarning, globalState.gameWarning)" @change="setGameWarning(($event.target as HTMLInputElement).checked)">
      <span>Warn me when a game starts while a demanding noise removal model is loaded</span>
    </label>
  </div>
</template>
