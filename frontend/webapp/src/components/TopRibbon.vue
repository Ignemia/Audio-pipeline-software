<script setup lang="ts">
import type { HardwareTier } from '../types/pipeline';

defineProps<{
  winWidth: number;
  winHeight: number;
  hardwareTier: HardwareTier;
  dimensionsLabel: string;
}>();

const emit = defineEmits<{
  (e: 'set-size', w: number, h: number): void;
  (e: 'set-tier', tier: HardwareTier): void;
}>();
</script>

<template>
  <header class="ra-ribbon">
    <div class="ra-ribbon__left">
      <span>🖥️</span>
      <span class="ra-ribbon__title">Desktop Window Simulator</span>
    </div>

    <div class="ra-ribbon__group">
      <span class="ra-ribbon__label">Window Size:</span>
      <button
        id="btn-size-720"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': winWidth === 720 && winHeight === 480 }"
        @click="emit('set-size', 720, 480)"
      >
        720 × 480 (Min)
      </button>
      <button
        id="btn-size-1200"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': winWidth === 1200 && winHeight === 800 }"
        @click="emit('set-size', 1200, 800)"
      >
        1200 × 800 (Default)
      </button>
      <button
        id="btn-size-1600"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': winWidth === 1600 && winHeight === 900 }"
        @click="emit('set-size', 1600, 900)"
      >
        1600 × 900 (Max)
      </button>
    </div>

    <div class="ra-ribbon__group">
      <span class="ra-ribbon__label">Simulated PC Setup:</span>
      <button
        id="btn-hw-budget"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': hardwareTier === 'budget' }"
        @click="emit('set-tier', 'budget')"
      >
        ⚡ Budget PC
      </button>
      <button
        id="btn-hw-mid"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': hardwareTier === 'mid' }"
        @click="emit('set-tier', 'mid')"
      >
        ⚖️ Mid-Tier PC
      </button>
      <button
        id="btn-hw-high"
        type="button"
        class="ra-ribbon__btn"
        :class="{ 'is-active': hardwareTier === 'high' }"
        @click="emit('set-tier', 'high')"
      >
        🚀 High-Tier Rig
      </button>
    </div>

    <div class="ra-ribbon__group">
      <span id="ribbon-dim-badge" class="ra-ribbon__dim-badge">{{ dimensionsLabel }}</span>
      <span class="ra-ribbon__hint">↔ ↕ Drag edges or corners to resize</span>
    </div>
  </header>
</template>
