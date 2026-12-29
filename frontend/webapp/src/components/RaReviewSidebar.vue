<script setup lang="ts">
// The saved takes of Compare.
import { TEST_ENVIRONMENT_TAG } from '../constants/testEnvironment';
import { formatCreated, formatTime, isTestTake, micNameOf } from '../review/reviewFormat';
import { review } from '../review/reviewState';
import { deleteTake, refreshTakes, selectTake } from '../review/takeLibrary';
import { heardNameOf } from '../workstation/auditionLabel';
import { formatSampleRate } from '../workstation/deviceText';
import { NO_RECORDINGS_TEXT } from '../constants/toastConstants';
import RaConfirmButton from './RaConfirmButton.vue';
import type { RecordingTake } from '../types/review';
/** What was heard while a take was recorded, named as in the status bar. */
const heardOf = (take: RecordingTake): string => heardNameOf(take.audition_mode, take.selected_node_ids, take.audition_label);
</script>

<template>
  <aside class="ra-takes">
    <div class="ra-takes__header">
      <span class="ra-takes__title">Saved Takes (<span id="ra-sidebar-count">{{ review.takes.length }}</span>)</span>
      <button id="ra-btn-refresh-takes" type="button" class="ra-nav-btn" title="Refresh" aria-label="Refresh" @click="refreshTakes()">↻<span class="ra-compact-word"> Refresh</span></button>
    </div>
    <div id="ra-takes-list" class="ra-takes__list">
      <div v-if="review.loadError" class="ra-takes__error">{{ NO_RECORDINGS_TEXT }}</div>
      <template v-else>
        <div v-if="review.deleteProblem" class="ra-takes__error" role="alert">{{ review.deleteProblem }}</div>
        <div
          v-for="take in review.takes"
          :key="take.recording_id"
          class="ra-take"
          :class="{ 'is-active': review.selectedTake?.recording_id === take.recording_id }"
          :title="micNameOf(take)"
        >
          <!-- a mouse click keeps the focus where it was, so Space still plays afterwards -->
          <button
            type="button"
            class="ra-take__select"
            :aria-pressed="review.selectedTake?.recording_id === take.recording_id"
            @mousedown.prevent
            @click="selectTake(take)"
            @keydown.space.stop
          >
            <span class="ra-take__label" :title="heardOf(take)">{{ heardOf(take) || take.recording_id }}</span>
            <span class="ra-take__meta">
              <span>{{ formatTime(Number(take.duration_sec ?? 0)) }}</span>
              <span>{{ formatSampleRate(take.sample_rate) }}</span>
            </span>
            <span class="ra-take__time">{{ formatCreated(take.created_iso) || take.recording_id }}</span>
            <span v-if="isTestTake(take)" class="ra-take__env">{{ TEST_ENVIRONMENT_TAG }}</span>
          </button>
          <RaConfirmButton class="ra-take__delete" label="×" question="Delete?" title="Delete this recording and both its sound files" spoken-label="Delete recording" @confirm="deleteTake(take.recording_id)" />
        </div>
      </template>
    </div>
  </aside>
</template>
