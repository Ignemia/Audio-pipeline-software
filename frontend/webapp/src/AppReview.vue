<script setup lang="ts">
// Side-by-Side A/B Filter Review page (legacy design/mockup_legacy/review.html + review.js).
import { onBeforeUnmount, onMounted } from 'vue';
import ReviewSidebar from './components/ReviewSidebar.vue';
import ReviewWorkspace from './components/ReviewWorkspace.vue';
import { onReviewKeydown, refreshTakes, renderWaveforms } from './review/reviewController';

onMounted(() => {
  window.addEventListener('keydown', onReviewKeydown);
  window.addEventListener('resize', renderWaveforms);
  void refreshTakes();
});
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onReviewKeydown);
  window.removeEventListener('resize', renderWaveforms);
});
</script>

<template>
  <header class="ra-topbar">
    <div class="ra-topbar-left">
      <div class="ra-brand-mark">
        <span class="ra-brand-square"></span>
        <span>ResonantAudio</span>
      </div>
      <span class="ra-page-tag">Side-by-Side A/B Filter Review</span>
    </div>
    <div class="ra-topbar-right">
      <div class="ra-shortcut-hint">
        <span><span class="ra-kbd">Space</span> Play/Pause</span>
        <span><span class="ra-kbd">A</span> Raw</span>
        <span><span class="ra-kbd">B</span> Filter</span>
        <span><span class="ra-kbd">Tab</span> Toggle A/B</span>
        <span><span class="ra-kbd">L</span> Loop</span>
      </div>
      <a class="ra-nav-btn" href="index.html">← Back to Pipeline</a>
    </div>
  </header>

  <div class="ra-layout">
    <ReviewSidebar />
    <ReviewWorkspace />
  </div>
</template>
