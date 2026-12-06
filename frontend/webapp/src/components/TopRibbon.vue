<script setup lang="ts">
import { computed } from 'vue';
import { WIN_BOUNDS } from '../constants/pipelineDefaults';
import { setHardwareTier, setWindowSize } from '../workstation/wsGraph';
import { globalState, windowSize } from '../workstation/wsState';

const dimBadge = computed(() => {
  const w = windowSize.width;
  const h = windowSize.height;
  let suffix = '';
  if (w === WIN_BOUNDS.MIN_W && h === WIN_BOUNDS.MIN_H) suffix = ' (Min)';
  else if (w === WIN_BOUNDS.MAX_W && h === WIN_BOUNDS.MAX_H) suffix = ' (Max)';
  return `${w} × ${h} px${suffix}`;
});

const isSize = (w: number, h: number): boolean => windowSize.width === w && windowSize.height === h;
</script>

<template>
  <header class="ra-desktop-ribbon">
    <div class="ra-ribbon-left">
      <span class="ra-ribbon-icon">🖥️</span>
      <span class="ra-ribbon-title">Desktop Window Simulator</span>
    </div>

    <div class="ra-ribbon-center">
      <span class="ra-ribbon-label">Window Size:</span>
      <button id="btn-size-720" class="ra-ribbon-size-btn" :class="{ 'is-active': isSize(720, 480) }" @click="setWindowSize(720, 480)">720 × 480 (Min)</button>
      <button id="btn-size-1200" class="ra-ribbon-size-btn" :class="{ 'is-active': isSize(1200, 800) }" @click="setWindowSize(1200, 800)">1200 × 800
        (Default)</button>
      <button id="btn-size-1600" class="ra-ribbon-size-btn" :class="{ 'is-active': isSize(1600, 900) }" @click="setWindowSize(1600, 900)">1600 × 900 (Max)</button>
    </div>

    <div class="ra-ribbon-hw-group">
      <span class="ra-ribbon-label" title="Simulate client computer hardware to test how AI Denoise and latency hints adapt">Simulated PC
        Setup:</span>
      <button id="btn-hw-budget" class="ra-ribbon-hw-btn" :class="{ 'is-active': globalState.hardwareTier === 'budget' }" @click="setHardwareTier('budget')"
        title="Simulate Budget / Low-Spec PC (Intel i3 / Low-power laptop / iGPU - RNNoise Recommended, DeepFilterNet CPU warning)">⚡
        Budget PC</button>
      <button id="btn-hw-mid" class="ra-ribbon-hw-btn" :class="{ 'is-active': globalState.hardwareTier === 'mid' }" @click="setHardwareTier('mid')"
        title="Simulate Mid-Tier PC (Ryzen 5 / Core i5 - Balanced quality & performance)">⚖️ Mid-Tier PC</button>
      <button id="btn-hw-high" class="ra-ribbon-hw-btn" :class="{ 'is-active': globalState.hardwareTier === 'high' }" @click="setHardwareTier('high')"
        title="Simulate High-Tier Rig (Ryzen 7/9 / Core i7/i9 - DeepFilterNet 48kHz studio audio recommended)">🚀
        High-Tier Rig</button>
    </div>

    <div class="ra-ribbon-right">
      <span id="ribbon-dim-badge" class="ra-ribbon-dim-badge">{{ dimBadge }}</span>
      <span class="ra-ribbon-hint">↔ ↕ Drag edges or corners to resize</span>
    </div>
  </header>
</template>
