<script setup lang="ts">
// The equalizer's two display switches in the header of its dialog. Choices of this browser, not node
// settings, so neither previewed nor saved with the node.
import { spectrumPrefs, toggleShowSpectrum, toggleViewAb } from '../workstation/spectrumPrefs';
</script>

<template>
  <div class="ra-mode-switch-wrap">
    <button id="ra-eq-spectrum-btn" type="button" class="ra-mode-switch-btn" :class="{ 'is-active': spectrumPrefs.showSpectrum }"
      :aria-pressed="spectrumPrefs.showSpectrum" title="Show your live voice spectrum behind the curve" @click="toggleShowSpectrum()">Spectrum</button>
    <button id="ra-eq-view-ab-btn" type="button" class="ra-mode-switch-btn" :class="{ 'is-active': spectrumPrefs.viewAb }"
      :aria-pressed="spectrumPrefs.viewAb" :disabled="!spectrumPrefs.showSpectrum"
      title="Show the level before the equalizer too" @click="toggleViewAb()">View A/B</button>
  </div>
</template>
