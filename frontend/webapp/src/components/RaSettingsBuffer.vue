<script setup lang="ts">
import { computed } from 'vue';
import { BUFFER_SIZE_OPTIONS, bufferOptionFor, bufferSizeToIndex, indexToBufferSize } from '../constants/bufferSizePresets';
import { settingsDraft, setSettingsDraftBuffer } from '../workstation/settingsEdit';

const bufferSliderIndex = computed(() => bufferSizeToIndex(settingsDraft.buffer));
const activeBufferOption = computed(() => bufferOptionFor(settingsDraft.buffer));

/** The slider picks a buffer size. */
function onBufferSliderInput(ev: Event): void {
  setSettingsDraftBuffer(indexToBufferSize(parseInt((ev.target as HTMLInputElement).value, 10)));
}

/** A button picks a buffer size. */
function selectBufferPreset(samples: number): void {
  setSettingsDraftBuffer(String(samples));
}
</script>

<template>
  <div class="ra-field">
    <div class="ra-buffer__header">
      <label class="ra-field__label" for="ra-cfg-buffer">Buffer Size (Latency)</label>
      <span class="ra-buffer__badge">
        {{ activeBufferOption.samples }} samples · {{ activeBufferOption.latencyMs }} · {{ activeBufferOption.tier }}
      </span>
    </div>
    <div class="ra-buffer__slider">
      <input
        id="ra-cfg-buffer"
        type="range"
        class="ra-buffer__range"
        :min="0"
        :max="BUFFER_SIZE_OPTIONS.length - 1"
        step="1"
        :value="bufferSliderIndex"
        :aria-valuetext="`${activeBufferOption.samples} samples (${activeBufferOption.latencyMs})`"
        @input="onBufferSliderInput"
      >
      <div class="ra-buffer__ticks">
        <button
          v-for="(opt, idx) in BUFFER_SIZE_OPTIONS"
          :key="opt.samples"
          type="button"
          class="ra-buffer__tick"
          :class="{ 'is-active': idx === bufferSliderIndex }"
          :aria-pressed="idx === bufferSliderIndex"
          @click="selectBufferPreset(opt.samples)"
        >{{ opt.samples }}</button>
      </div>
    </div>
    <div class="ra-buffer__desc">
      <div class="ra-buffer__desc-row">
        <span class="ra-buffer__desc-tag ra-buffer__desc-tag--pro">Choose when:</span>
        <span>{{ activeBufferOption.chooseWhen }}</span>
      </div>
      <div class="ra-buffer__desc-row">
        <span class="ra-buffer__desc-tag ra-buffer__desc-tag--con">Avoid when:</span>
        <span>{{ activeBufferOption.avoidWhen }}</span>
      </div>
    </div>
    <div v-if="settingsDraft.bufferAutoMatched" class="ra-buffer__auto-note">
      ⚡ {{ settingsDraft.bufferAutoNote }}
    </div>
  </div>
</template>
