<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { sharedHttpClient } from '@shared/api/HttpClient';
import { workstationApi } from './api/workstationApi';
import { ReviewAudioEngine } from './audio/ReviewAudioEngine';
import ReviewSidebar from './components/ReviewSidebar.vue';
import ReviewWorkspace from './components/ReviewWorkspace.vue';
import type { RecordingTake, TrackSide } from './types/review';

const takes = ref<RecordingTake[]>([]);
const selectedTake = ref<RecordingTake | null>(null);
const rawBuffer = ref<AudioBuffer | null>(null);
const procBuffer = ref<AudioBuffer | null>(null);
const playing = ref(false);
const loop = ref(false);
const activeSide = ref<TrackSide>('B');
const volume = ref(0.9);
const currentTimeSec = ref(0);
const durationSec = ref(0);

const engine = new ReviewAudioEngine(() => {
  playing.value = false;
  currentTimeSec.value = 0;
});

let rafTimer = 0;

function tickTime(): void {
  if (playing.value) {
    currentTimeSec.value = engine.getCurrentTimeSec();
    rafTimer = requestAnimationFrame(tickTime);
  }
}

async function refreshTakes(): Promise<void> {
  try {
    const res = await workstationApi.listRecordings();
    takes.value = res.data?.recordings ?? [];
    if (!selectedTake.value && takes.value.length > 0) {
      await selectTake(takes.value[0].recording_id);
    }
  } catch {
    takes.value = [];
  }
}

async function selectTake(id: string): Promise<void> {
  const found = takes.value.find((t) => t.recording_id === id) ?? null;
  selectedTake.value = found;
  engine.stop();
  playing.value = false;
  currentTimeSec.value = 0;
  if (!found) return;

  const rawUrl = found.raw_url || `/api/recordings/${id}/audio/raw`;
  const procUrl = found.processed_url || `/api/recordings/${id}/audio/processed`;
  try {
    const [rawBlob, procBlob] = await Promise.all([
      sharedHttpClient.getBlob(rawUrl),
      sharedHttpClient.getBlob(procUrl),
    ]);
    const loaded = await engine.loadBuffers(await rawBlob.arrayBuffer(), await procBlob.arrayBuffer());
    rawBuffer.value = loaded.raw;
    procBuffer.value = loaded.proc;
    durationSec.value = engine.getDurationSec();
    engine.setSide(activeSide.value);
  } catch {
    rawBuffer.value = null;
    procBuffer.value = null;
  }
}

async function togglePlay(): Promise<void> {
  if (playing.value) {
    engine.pause();
    playing.value = false;
  } else {
    await engine.play();
    playing.value = true;
    rafTimer = requestAnimationFrame(tickTime);
  }
}

function handleStop(): void {
  engine.stop();
  playing.value = false;
  currentTimeSec.value = 0;
}

function handleToggleLoop(): void {
  loop.value = !loop.value;
  engine.setLoop(loop.value);
}

function handleSetSide(side: TrackSide): void {
  activeSide.value = side;
  engine.setSide(side);
}

function handleSetVolume(val: number): void {
  volume.value = val;
  engine.setVolume(val);
}

async function handleSeek(ratio: number): Promise<void> {
  const target = Math.max(0, Math.min(1, ratio)) * durationSec.value;
  currentTimeSec.value = target;
  if (playing.value) await engine.play(target);
}

onMounted(() => {
  void refreshTakes();
});

onBeforeUnmount(() => {
  if (rafTimer) cancelAnimationFrame(rafTimer);
  engine.stop();
});
</script>

<template>
  <div class="ra-app-root ra-review-page">
    <header class="ra-review-topbar">
      <div class="ra-flex-row">
        <span class="ra-header__logo-dot" />
        <strong>ResonantAudio</strong>
        <span class="ra-pill is-ok">A/B Filter Review</span>
      </div>
      <a href="index.html" class="ra-btn ra-btn--sm">Back to Pipeline</a>
    </header>

    <div class="ra-review-shell">
      <ReviewSidebar :takes="takes" :selected-id="selectedTake?.recording_id ?? null" @refresh="refreshTakes" @select="selectTake" />
      <ReviewWorkspace
        :take="selectedTake"
        :raw-buffer="rawBuffer"
        :proc-buffer="procBuffer"
        :playing="playing"
        :loop="loop"
        :active-side="activeSide"
        :volume="volume"
        :current-time-sec="currentTimeSec"
        :duration-sec="durationSec"
        @toggle-play="togglePlay"
        @stop="handleStop"
        @toggle-loop="handleToggleLoop"
        @set-side="handleSetSide"
        @set-volume="handleSetVolume"
        @seek="handleSeek"
      />
    </div>
  </div>
</template>
