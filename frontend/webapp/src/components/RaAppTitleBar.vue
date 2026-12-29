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
  <div id="ra-window-titlebar" class="ra-title-bar">
    <div class="ra-title-bar__left">
      <span class="ra-title-bar__dot"></span>
      <span class="ra-title-bar__name">{{ APP_NAME }}</span>
      <span v-if="isTestEnv" id="ra-win-dim-pill" class="ra-title-bar__size">{{ windowSize.width }} × {{ windowSize.height }}</span>
    </div>
    <div class="ra-title-bar__controls">
      <button
        v-for="button in WINDOW_BUTTONS" :key="button.id" class="ra-title-bar__btn" :class="`ra-title-bar__btn--${button.id}`"
        :title="button.title" @click="button.press()"
      ><svg viewBox="0 0 12 12" aria-hidden="true"><path :d="button.icon"></path></svg></button>
    </div>
  </div>
</template>
