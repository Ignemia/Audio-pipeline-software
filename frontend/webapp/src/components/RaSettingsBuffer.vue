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
  <div class="ra-form-group">
    <div class="ra-buf-header">
      <label class="ra-form-label" for="ra-cfg-buffer">Buffer Size (Latency)</label>
      <span class="ra-buf-badge">
        {{ activeBufferOption.samples }} samples · {{ activeBufferOption.latencyMs }} · {{ activeBufferOption.tier }}
      </span>
    </div>
    <div class="ra-buf-slider-wrap">
      <input
        id="ra-cfg-buffer"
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
    <div v-if="settingsDraft.bufferAutoMatched" class="ra-buf-auto-note">
      ⚡ {{ settingsDraft.bufferAutoNote }}
    </div>
  </div>
</template>
