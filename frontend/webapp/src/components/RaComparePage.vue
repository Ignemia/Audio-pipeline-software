<script setup lang="ts">
// Compare: listen to a recording before and after the filters. Its keys work only while it is open, and leaving stops the sound.
import { onBeforeUnmount, onMounted, watch } from 'vue';
import { parseAppHash, takeIdOf } from '../constants/appTabs';
import { onReviewFocusin, onReviewKeydown } from '../review/reviewKeys';
import { review } from '../review/reviewState';
import { leaveCompare, refreshTakes } from '../review/takeLibrary';
import { useListener } from '../workstation/listener';
import { isDialogOpen } from '../workstation/openDialogs';
import { showRecordingCount } from '../workstation/abRecording';
import { shareSpeakers } from '../workstation/wsTransport';
import RaReviewSidebar from './RaReviewSidebar.vue';
import RaReviewWorkspace from './RaReviewWorkspace.vue';

const KEYS = [
  { key: 'Space', does: 'Play/Pause' }, { key: 'A', does: 'Raw' }, { key: 'B', does: 'Filter' }, { key: 'T', does: 'Toggle A/B' }, { key: 'L', does: 'Loop' },
];
/** Show the recording the address asks for, when it names Compare. */
function openTakeOfAddress(): void {
  const { hash } = window.location;
  if (parseAppHash(hash) === 'compare') void refreshTakes(takeIdOf(hash));
}

/** Under an open dialog the keys belong to the dialog. */
function onKeydown(ev: KeyboardEvent): void {
  if (!isDialogOpen()) onReviewKeydown(ev);
}

// At once, because leaving the page ends the playback and the watcher together.
watch(() => review.isPlaying, (isPlaying) => void shareSpeakers(isPlaying), { flush: 'sync' });
watch(() => review.takes, (takes) => showRecordingCount(takes.length));

useListener(window, 'keydown', onKeydown);
useListener(window, 'focusin', onReviewFocusin);
useListener(window, 'hashchange', openTakeOfAddress);
onMounted(openTakeOfAddress);
onBeforeUnmount(leaveCompare);
</script>

<template>
  <main id="ra-review-root" class="ra-compare">
    <header class="ra-compare__bar">
      <span class="ra-compare__tag">Compare before and after</span>
      <div class="ra-compare__shortcuts">
        <span v-for="shortcut in KEYS" :key="shortcut.key"><span class="ra-compare__key">{{ shortcut.key }}</span> {{ shortcut.does }}</span>
      </div>
    </header>
    <div class="ra-compare__layout">
      <RaReviewSidebar />
      <RaReviewWorkspace />
    </div>
  </main>
</template>
