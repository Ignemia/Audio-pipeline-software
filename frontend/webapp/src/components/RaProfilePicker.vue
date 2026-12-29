<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { EARBUDS_QUESTION, OTHERS_HEAR_HINT } from '../constants/profileText';
import { audioDevices } from '../workstation/audioDevices';
import { isLowQualityMic } from '../workstation/micOptions';
import { findProfile, profileStore } from '../workstation/profileList';
import { applyProfile, skipProfiles } from '../workstation/profilesStore';
import { engineHealth } from '../workstation/statePoll';
import { OBS_DELAY_HINT } from '../workstation/statsView';
import { voiceDelayText } from '../workstation/statusBarTexts';
import { outputRouting } from '../workstation/wsOutputRouting';
import { isTightDialog } from '../workstation/windowLayout';
import { globalState } from '../workstation/wsState';
import RaAppDialog from './RaAppDialog.vue';

const chosen = ref('');
const earbuds = ref(false);
const profile = computed(() => findProfile(chosen.value) ?? null);
const isDone = computed(() => Boolean(profile.value) && profileStore.current === chosen.value);
/** Only then do other programs get the voice with the filters. */
const isStreaming = computed(() => outputRouting.master?.state === 'streaming');
const hasWeakMic = computed(() => isLowQualityMic(audioDevices.inputDevices.find((dev) => dev.name === globalState.mic)));

watch(() => profileStore.open, (open) => {
  if (open) chosen.value = profileStore.current;
});
</script>

<template>
  <RaAppDialog id="ra-profile-modal" class="ra-modal--profile" :class="{ 'is-compact': isTightDialog }" :open="profileStore.open" title-id="ra-profile-title" title="What do you mostly do?"
    window-class="ra-modal__window--wide" close-title="Keep my settings" @close="skipProfiles()">
    <div class="ra-modal__body ra-modal__body--profile">
      <!-- One text at a time, so that every card stays in sight in a small window. -->
      <div v-if="isDone && !isStreaming" id="ra-profile-no-stream" class="ra-hint">{{ OTHERS_HEAR_HINT }}</div>
      <div v-else-if="isDone && engineHealth.voiceDelayMs > 0" id="ra-profile-delay" class="ra-hint">
        Your voice now comes {{ voiceDelayText(engineHealth.voiceDelayMs) }} later. {{ OBS_DELAY_HINT }}
      </div>
      <div v-else class="ra-hint">Your answer sets up everything. It replaces the filters and their settings; your sound devices and noise removal model stay. You can change everything later.</div>
      <div class="ra-mode-cards">
        <div
          v-for="item in profileStore.profiles"
          :id="`ra-card-profile-${item.id}`"
          :key="item.id"
          class="ra-mode-card"
          :class="{ 'is-active': chosen === item.id }"
          role="button"
          tabindex="0"
          :aria-pressed="chosen === item.id"
          @click="chosen = item.id"
          @keydown.enter="chosen = item.id"
          @keydown.space.prevent="chosen = item.id"
        >
          <div class="ra-mode-card__header">
            <span class="ra-mode-card__title">{{ item.title }}</span>
            <span class="ra-mode-card__radio"><span class="ra-mode-card__radio-dot"></span></span>
          </div>
          <div class="ra-hint">{{ item.text }}</div>
        </div>
      </div>
      <div v-if="hasWeakMic" id="ra-profile-mic-hint" class="ra-warning">
        <span>Your microphone <b class="ra-profile-mic" :title="globalState.mic">{{ globalState.mic }}</b> only delivers telephone quality, as Bluetooth headsets do during calls. You can choose another one in Settings.</span>
      </div>
    </div>
    <div class="ra-modal__footer">
      <!-- Below the cards it would be cut off in a small window; the footer never scrolls. -->
      <label v-if="profile?.asks_for_earbuds" class="ra-field__label ra-check-row ra-modal__question">
        <input id="ra-chk-profile-earbuds" v-model="earbuds" type="checkbox">
        <span>{{ EARBUDS_QUESTION }}</span>
      </label>
      <button id="ra-btn-profile-keep" class="ra-btn ra-btn--secondary" @click="skipProfiles()">{{ isDone ? 'Close' : 'Keep my settings' }}</button>
      <button id="ra-btn-profile-apply" class="ra-btn ra-btn--primary" :disabled="!profile || profileStore.busy" @click="applyProfile(chosen, earbuds)">Set up my microphone</button>
    </div>
  </RaAppDialog>
</template>
