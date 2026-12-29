<script setup lang="ts">
// The title bar of the window: its name and the three size buttons.
import { APP_NAME } from '../constants/appInfo';
import { WIN_BOUNDS } from '../constants/pipelineDefaults';
import { setWindowSize, toggleMaxWindow } from '../workstation/windowLayout';
import { windowSize } from '../workstation/wsState';

// The test environment also shows the size of the window.
defineProps<{ isTestEnv: boolean }>();

/** The three buttons of the title bar, each with its drawing. */
const WINDOW_BUTTONS = [
  {
    id: 'min', icon: 'M2 6h8', title: `Minimize to Min (${WIN_BOUNDS.MIN_W}x${WIN_BOUNDS.MIN_H})`,
    /** Shrink the window to its smallest size. */
    press: () => setWindowSize(WIN_BOUNDS.MIN_W, WIN_BOUNDS.MIN_H),
  },
  {
    id: 'max', icon: 'M2 2h8v8H2z',
    title: `Toggle Max (${WIN_BOUNDS.MAX_W}x${WIN_BOUNDS.MAX_H}) / Default (${WIN_BOUNDS.DEFAULT_W}x${WIN_BOUNDS.DEFAULT_H})`,
    /** Switch between the largest and the default size. */
    press: () => toggleMaxWindow(),
  },
  {
    id: 'close', icon: 'M2 2l8 8M10 2l-8 8', title: `Reset to Default (${WIN_BOUNDS.DEFAULT_W}x${WIN_BOUNDS.DEFAULT_H})`,
    /** Go back to the default size. */
    press: () => setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H),
  },
];
</script>

<template>
  <div id="ra-window-titlebar" class="ra-window-titlebar">
    <div class="ra-win-title-left">
      <span class="ra-win-app-dot"></span>
      <span class="ra-win-app-title">{{ APP_NAME }}</span>
      <span v-if="isTestEnv" id="ra-win-dim-pill" class="ra-win-dim-pill">{{ windowSize.width }} × {{ windowSize.height }}</span>
    </div>
    <div class="ra-win-controls">
      <button
        v-for="button in WINDOW_BUTTONS" :key="button.id" class="ra-win-btn" :class="`ra-win-btn-${button.id}`"
        :title="button.title" @click="button.press()"
      ><svg viewBox="0 0 12 12" aria-hidden="true"><path :d="button.icon"></path></svg></button>
    </div>
  </div>
</template>
