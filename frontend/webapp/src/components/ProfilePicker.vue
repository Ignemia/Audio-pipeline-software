<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { LOW_QUALITY_MIC_HINT } from '../constants/micConstants';
import { isLowQualityMic } from '../workstation/micOptions';
import { applyProfile, closeProfiles, profileStore } from '../workstation/profilesStore';
import { NO_STREAM_HINT, OBS_DELAY_HINT } from '../workstation/statsView';
import { voiceDelayText } from '../workstation/statusBarTexts';
import { outputRouting } from '../workstation/wsOutputRouting';
import { bridge, globalState } from '../workstation/wsState';
import DialogCloseButton from './DialogCloseButton.vue';

const chosen = ref('');
const earbuds = ref(false);
const profile = computed(() => profileStore.profiles.find((item) => item.id === chosen.value) ?? null);
const isDone = computed(() => Boolean(profile.value) && profileStore.current === chosen.value);
const micHint = computed(() => isLowQualityMic(bridge.inputDevices.find((dev) => dev.name === globalState.mic)));

const dialog = ref<HTMLElement | null>(null);

watch(() => profileStore.open, (open) => {
  if (!open) return;
  chosen.value = profileStore.current;
  void nextTick(() => dialog.value?.focus()); // keyboard users start inside the dialog
});
</script>

<template>
  <div id="profile-modal" class="ra-modal-overlay" :class="{ 'is-open': profileStore.open }">
    <div ref="dialog" class="ra-modal-window" role="dialog" aria-modal="true" aria-labelledby="ra-profile-title" tabindex="-1">
      <div class="ra-modal-header">
        <div id="ra-profile-title" class="ra-modal-title">What do you mostly do?</div>
        <DialogCloseButton title="Keep my settings" @click="closeProfiles()" />
      </div>
      <div class="ra-modal-body ra-profile-body">
        <div class="ra-form-hint">Your answer sets up the whole chain. It replaces the nodes and their settings; your sound devices and noise removal model stay. You can change everything later.</div>
        <div class="ra-workstation-mode-grid">
          <div
            v-for="item in profileStore.profiles"
            :id="`card-profile-${item.id}`"
            :key="item.id"
            class="ra-workstation-mode-card"
            :class="{ 'is-active': chosen === item.id }"
            role="button"
            tabindex="0"
            :aria-pressed="chosen === item.id"
            @click="chosen = item.id"
            @keydown.enter="chosen = item.id"
            @keydown.space.prevent="chosen = item.id"
          >
            <div class="ra-mode-card-header">
              <span class="ra-mode-card-title">{{ item.title }}</span>
              <span class="ra-mode-card-radio"><span class="ra-mode-card-radio-inner"></span></span>
            </div>
            <div class="ra-form-hint">{{ item.text }}</div>
          </div>
        </div>
        <label v-if="profile?.asks_for_earbuds" class="ra-form-label ra-check-row">
          <input id="chk-profile-earbuds" v-model="earbuds" type="checkbox">
          <span>I use earbuds or headphones, so no echo has to be removed</span>
        </label>
        <div v-if="micHint" id="profile-mic-hint" class="ra-aec-loop-warning"><span>{{ LOW_QUALITY_MIC_HINT }}</span></div>
        <div v-if="isDone && bridge.voiceDelayMs > 0" id="profile-delay" class="ra-form-hint">
          Your voice now comes {{ voiceDelayText(bridge.voiceDelayMs) }} later. {{ OBS_DELAY_HINT }}
          <template v-if="outputRouting.master?.state !== 'streaming'">{{ NO_STREAM_HINT }}</template>
        </div>
      </div>
      <div class="ra-modal-footer">
        <button id="btn-profile-keep" class="ra-btn-secondary" @click="closeProfiles()">{{ isDone ? 'Close' : 'Keep my settings' }}</button>
        <button id="btn-profile-apply" class="ra-btn-primary" :disabled="!profile || profileStore.busy" @click="applyProfile(chosen, earbuds)">Set up my microphone</button>
      </div>
    </div>
  </div>
</template>
