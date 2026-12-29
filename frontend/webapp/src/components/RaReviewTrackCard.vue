<script setup lang="ts">
// One of the two recorded tracks: its waveform, levels and WAV file. A click on the waveform or an arrow key moves both tracks.
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { clampNumber } from '../../../shared/src/types/common';
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants';
import { comparePlayer } from '../review/comparePlayer';
import { AVERAGE_TEXT, LOUDEST_TEXT, ReviewConstants } from '../review/ReviewConstants';
import { formatTime } from '../review/reviewFormat';
import { review, reviewCanvases } from '../review/reviewState';
import type { ReviewTrack } from '../types/review';
import { numberText } from '../workstation/minusSign';

const props = defineProps<{
  track: ReviewTrack; name: string; isHeard: boolean; url?: string; peakDb?: number; rmsDb?: number;
}>();
const info = ReviewConstants.TRACKS[props.track];
const canvas = ref<HTMLCanvasElement | null>(null);
/** A level of the track in dBFS. */
const dbfs = (value: number | undefined): string => numberText(Number(value ?? LevelMeterUiConstants.NO_LEVEL_DBFS), { unit: 'dBFS' });
/** Position of the play line in percent; the style sheet keeps its time inside the picture. */
const progress = (): string => `${review.durationSec > 0 ? (review.positionSec / review.durationSec) * 100 : 0}%`;
const watcher = new ResizeObserver(() => comparePlayer.drawWaveforms());

/** Move both tracks to the clicked place. */
function onSeek(ev: MouseEvent): void {
  const rect = (ev.currentTarget as HTMLCanvasElement).getBoundingClientRect();
  if (rect.width > 0) comparePlayer.seekTo(clampNumber((ev.clientX - rect.left) / rect.width, 0, 1) * comparePlayer.getDurationSec());
}

/** The place each key moves to; both tracks move together. */
const SEEK_KEYS: Record<string, () => number> = {
  ArrowLeft: () => review.positionSec - ReviewConstants.SEEK_STEP_SEC,
  ArrowRight: () => review.positionSec + ReviewConstants.SEEK_STEP_SEC,
  Home: () => 0,
  End: () => comparePlayer.getDurationSec(),
};

/** Move in the take with the arrow keys, Home and End. */
function onSeekKey(ev: KeyboardEvent): void {
  const place = SEEK_KEYS[ev.key];
  if (!place) return;
  ev.preventDefault();
  comparePlayer.seekTo(place());
}

onMounted(() => {
  reviewCanvases[props.track] = canvas.value;
  if (canvas.value) watcher.observe(canvas.value);
});
onBeforeUnmount(() => {
  watcher.disconnect();
  reviewCanvases[props.track] = null;
});
</script>

<template>
  <article :id="`ra-card-track-${info.letter}`" class="ra-track" :class="{ [`is-listening-${info.letter}`]: isHeard }">
    <div class="ra-track__header">
      <div class="ra-track__title">
        <span class="ra-track__badge" :class="`ra-track__badge--${info.letter}`"><span class="ra-compact-word">TRACK </span>{{ info.letter.toUpperCase() }}</span>
        <span :id="info.titleId" class="ra-track__name" :title="name">{{ name }}</span>
      </div>
      <a
        :id="`ra-dl-${track}`"
        class="ra-track__download"
        :class="{ 'is-disabled': !url }"
        :href="url || undefined"
        :download="url ? '' : undefined"
        :aria-disabled="!url ? 'true' : undefined"
        :aria-label="`Download ${name} WAV`"
        title="Download WAV"
      >⬇<span class="ra-compact-word"> WAV</span></a>
    </div>
    <div :id="`ra-wrap-${track}`" class="ra-track__wave">
      <canvas
        :id="`ra-wave-${track}`"
        ref="canvas"
        tabindex="0"
        role="slider"
        :aria-label="`Position in ${name}`"
        :aria-valuemin="0"
        :aria-valuemax="Math.round(review.durationSec)"
        :aria-valuenow="Math.round(review.positionSec)"
        :aria-valuetext="`${formatTime(review.positionSec)} of ${formatTime(review.durationSec)}`"
        @click="onSeek"
        @keydown="onSeekKey"
      ></canvas>
      <p v-if="review.soundProblem" class="ra-track__wave-problem" :role="track === ReviewConstants.TRACK_A ? 'alert' : undefined">{{ review.soundProblem }}</p>
      <span :id="info.timeId" class="ra-track__time ra-track__time--now" :style="{ '--ra-wave-at': progress() }">{{ formatTime(review.positionSec) }}</span>
      <span class="ra-track__time ra-track__time--total">{{ formatTime(review.durationSec) }}</span>
    </div>
    <div class="ra-track__footer">
      <span>{{ LOUDEST_TEXT }}: <b :id="`ra-stat-${track}-peak`">{{ dbfs(peakDb) }}</b></span>
      <span>{{ AVERAGE_TEXT }}: <b :id="`ra-stat-${track}-rms`">{{ dbfs(rmsDb) }}</b></span>
    </div>
  </article>
</template>
