<script setup lang="ts">
// Tools for testing the app. A normal user never sees them.
import { computed } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import { WIN_BOUNDS } from '../constants/pipelineDefaults';
import { TEST_ENVIRONMENT_NAME } from '../constants/testEnvironment';
import type { HardwareTier } from '../types/pipeline';
import { appFacts } from '../workstation/appFacts';
import { openAppTab } from '../workstation/useAppTab';
import { simulatedTier, simulateNextTier, simulateTier } from '../workstation/hardwareTier';
import { setWindowSize } from '../workstation/windowLayout';
import { globalState, windowSize } from '../workstation/wsState';
import RaChoiceRow from './RaChoiceRow.vue';

const SIZES = [
  { id: 'ra-btn-size-720', width: WIN_BOUNDS.MIN_W, height: WIN_BOUNDS.MIN_H },
  { id: 'ra-btn-size-1200', width: WIN_BOUNDS.DEFAULT_W, height: WIN_BOUNDS.DEFAULT_H },
  { id: 'ra-btn-size-1600', width: WIN_BOUNDS.MAX_W, height: WIN_BOUNDS.MAX_H },
];
const TIERS: { id: string; tier: HardwareTier; label: string; title: string }[] = [
  { id: 'ra-btn-hw-budget', tier: 'budget', label: 'Budget PC', title: 'Simulate a budget PC (Intel i3, low-power laptop, integrated graphics)' },
  { id: 'ra-btn-hw-mid', tier: 'mid', label: 'Mid-Tier PC', title: 'Simulate a mid-tier PC (Ryzen 5, Core i5)' },
  { id: 'ra-btn-hw-high', tier: 'high', label: 'High-Tier Rig', title: 'Simulate a high-tier PC (Ryzen 7/9, Core i7/i9)' },
];

const SIZE_CHOICES = SIZES.map((size) => ({ value: size.id, id: size.id, label: `${size.width} × ${size.height}` }));
const TIER_CHOICES = TIERS.map(({ id, tier, label, title }) => ({ value: tier, id, label, title }));

const activeSize = computed((): string | null =>
  SIZES.find((size) => windowSize.width === size.width && windowSize.height === size.height)?.id ?? null);

/** Give the window one of the listed sizes. */
function pickSize(id: string): void {
  const size = SIZES.find((entry) => entry.id === id);
  if (size) setWindowSize(size.width, size.height);
}
const tierLabel = computed(() => TIERS.find((option) => option.tier === simulatedTier.value)?.label ?? 'This PC');
const presetLabel = computed(() => OVERARCHING_PRESETS[globalState.activeOverarching]?.label ?? OVERARCHING_PRESETS.close_balanced.label);
const envLabel = computed(() => appFacts.environment.label || TEST_ENVIRONMENT_NAME);
</script>

<template>
  <header class="ra-test-bar" aria-label="Test environment">
    <span id="ra-top-bar-env-pill" class="ra-test-bar__env" title="Only filters that are really implemented can be used.">
      <span id="ra-top-bar-env-label">{{ envLabel }}</span>
    </span>
    <RaChoiceRow class="ra-choice-row" aria-label="Window size" :options="SIZE_CHOICES" :value="activeSize" @change="pickSize" />
    <span id="ra-ribbon-dim-badge" class="ra-test-bar__size" title="Drag the edges or corners of the window to resize it">{{ windowSize.width }} × {{ windowSize.height }} px</span>
    <RaChoiceRow class="ra-choice-row" aria-label="Simulated PC" title="Shows the hints another PC would get. Nothing is saved, and noise removal keeps using your real parts. Click again for this PC."
      :options="TIER_CHOICES" :value="simulatedTier" @change="simulateTier" />
    <button id="ra-top-bar-hw-pill" type="button" class="ra-test-bar__btn" title="Click for the next simulated PC" @click="simulateNextTier()">
      <span id="ra-top-bar-hw-label">PC: {{ tierLabel }}</span>
    </button>
    <button type="button" class="ra-test-bar__btn" title="Change the preset in the settings" @click="openAppTab('settings')">
      Preset: <b id="ra-top-bar-preset-label">{{ presetLabel }}</b>
    </button>
    <button id="ra-top-bar-mode-btn" type="button" class="ra-test-bar__btn" title="Change the detail level in the settings" @click="openAppTab('settings')">
      Mode: <b id="ra-top-bar-mode-label">{{ globalState.appMode === 'adv' ? 'Advanced' : 'Basic' }}</b>
    </button>
  </header>
</template>
