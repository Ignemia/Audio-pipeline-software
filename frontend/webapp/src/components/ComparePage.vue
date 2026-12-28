<script setup lang="ts">
// Compare: listen to a recording before and after the filters. Its keys work only while it is open, and leaving stops the sound.
import { onBeforeUnmount, onMounted, watch } from 'vue';
import { parseAppHash, takeIdOf } from '../constants/appTabs';
import { onReviewKeydown, refreshTakes, releaseAudio, review } from '../review/reviewController';
import { useListener } from '../workstation/listener';
import { profileStore } from '../workstation/profilesApi';
import { outputRouting } from '../workstation/wsOutputRouting';
import { bridge, ui } from '../workstation/wsState';
import { shareSpeakers } from '../workstation/wsTransport';
import ReviewSidebar from './ReviewSidebar.vue';
import ReviewWorkspace from './ReviewWorkspace.vue';

const KEYS = [
  { key: 'Space', does: 'Play/Pause' }, { key: 'A', does: 'Raw' }, { key: 'B', does: 'Filter' }, { key: 'Tab', does: 'Toggle A/B' }, { key: 'L', does: 'Loop' },
];
function openTakeOfAddress(): void {
  const { hash } = window.location;
  if (parseAppHash(hash) === 'compare') void refreshTakes(takeIdOf(hash));
}

function onKeydown(ev: KeyboardEvent): void {
  onReviewKeydown(ev, profileStore.open || ui.importReportOpen || outputRouting.addOpen);
}

// At once, because leaving the page ends the playback and the watcher together.
watch(() => review.isPlaying, (isPlaying) => void shareSpeakers(isPlaying), { flush: 'sync' });
watch(() => review.takes, (takes) => (bridge.recCount = takes.length));

useListener(window, 'keydown', onKeydown);
useListener(window, 'hashchange', openTakeOfAddress);
onMounted(openTakeOfAddress);
onBeforeUnmount(releaseAudio);
</script>

<template>
  <main id="ra-review-root" class="ra-compare-page">
    <header class="ra-topbar">
      <span class="ra-page-tag">Compare before and after</span>
      <div class="ra-shortcut-hint">
        <span v-for="shortcut in KEYS" :key="shortcut.key"><span class="ra-kbd">{{ shortcut.key }}</span> {{ shortcut.does }}</span>
      </div>
    </header>
    <div class="ra-layout">
      <ReviewSidebar />
      <ReviewWorkspace />
    </div>
  </main>
</template>
