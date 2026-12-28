<script setup lang="ts">
// Tools for testing the app. A normal user never sees them.
import { computed } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import { WIN_BOUNDS } from '../constants/pipelineDefaults';
import type { HardwareTier } from '../types/pipeline';
import { openAppTab } from '../workstation/useAppTab';
import { cycleHardwareTier, setHardwareTier, setWindowSize } from '../workstation/wsGraph';
import { bridge, globalState, windowSize } from '../workstation/wsState';

const SIZES = [
  { id: 'btn-size-720', width: WIN_BOUNDS.MIN_W, height: WIN_BOUNDS.MIN_H },
  { id: 'btn-size-1200', width: WIN_BOUNDS.DEFAULT_W, height: WIN_BOUNDS.DEFAULT_H },
  { id: 'btn-size-1600', width: WIN_BOUNDS.MAX_W, height: WIN_BOUNDS.MAX_H },
];
const TIERS: { id: string; tier: HardwareTier; label: string; title: string }[] = [
  { id: 'btn-hw-budget', tier: 'budget', label: 'Budget PC', title: 'Simulate a budget PC (Intel i3, low-power laptop, integrated graphics)' },
  { id: 'btn-hw-mid', tier: 'mid', label: 'Mid-Tier PC', title: 'Simulate a mid-tier PC (Ryzen 5, Core i5)' },
  { id: 'btn-hw-high', tier: 'high', label: 'High-Tier Rig', title: 'Simulate a high-tier PC (Ryzen 7/9, Core i7/i9)' },
];

const isSize = (width: number, height: number): boolean => windowSize.width === width && windowSize.height === height;
const tierLabel = computed(() => TIERS.find((option) => option.tier === globalState.hardwareTier)?.label ?? 'High-Tier Rig');
const presetLabel = computed(() => OVERARCHING_PRESETS[globalState.activeOverarching]?.label ?? 'Mic Close · Balanced');
const envLabel = computed(() => bridge.environment.label || 'Implemented-Only Test Env');
</script>

<template>
  <header class="ra-test-bar" aria-label="Test environment">
    <span id="top-bar-env-pill" class="ra-test-bar__env" title="Only filters that are really implemented can be used.">
      <span id="top-bar-env-label">{{ envLabel }}</span>
    </span>
    <div class="ra-test-bar__group" role="group" aria-label="Window size">
      <button v-for="size in SIZES" :id="size.id" :key="size.id" type="button" class="ra-test-bar__btn" :class="{ 'is-active': isSize(size.width, size.height) }" @click="setWindowSize(size.width, size.height)">{{ size.width }} × {{ size.height }}</button>
    </div>
    <span id="ribbon-dim-badge" class="ra-test-bar__size" title="Drag the edges or corners of the window to resize it">{{ windowSize.width }} × {{ windowSize.height }} px</span>
    <div class="ra-test-bar__group" role="group" aria-label="Simulated PC" title="Preview how latency hints adapt to other PCs. Noise removal always uses your real graphics card.">
      <button v-for="option in TIERS" :id="option.id" :key="option.id" type="button" class="ra-test-bar__btn" :class="{ 'is-active': globalState.hardwareTier === option.tier }" :title="option.title" @click="setHardwareTier(option.tier)">{{ option.label }}</button>
    </div>
    <button id="top-bar-hw-pill" type="button" class="ra-test-bar__btn" title="Click for the next simulated PC" @click="cycleHardwareTier()">
      <span id="top-bar-hw-label">PC: {{ tierLabel }}</span>
    </button>
    <button type="button" class="ra-test-bar__btn" title="Change the preset in the settings" @click="openAppTab('settings')">
      Preset: <b id="top-bar-preset-label">{{ presetLabel }}</b>
    </button>
    <button id="top-bar-mode-btn" type="button" class="ra-test-bar__btn" title="Change the detail level in the settings" @click="openAppTab('settings')">
      Mode: <b id="top-bar-mode-label">{{ globalState.appMode === 'adv' ? 'Advanced' : 'Basic' }}</b>
    </button>
  </header>
</template>
