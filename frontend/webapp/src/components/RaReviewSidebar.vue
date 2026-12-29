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
const heardOf = (t: RecordingTake): string => heardNameOf(t.audition_mode, t.selected_node_ids, t.audition_label);
</script>

<template>
  <aside class="ra-sidebar">
    <div class="ra-sidebar-header">
      <span class="ra-sidebar-title">Saved Takes (<span id="ra-sidebar-count">{{ review.takes.length }}</span>)</span>
      <button id="ra-btn-refresh-takes" type="button" class="ra-nav-btn" title="Refresh" aria-label="Refresh" @click="refreshTakes()">↻<span class="ra-compact-word"> Refresh</span></button>
    </div>
    <div id="ra-takes-list" class="ra-takes-list">
      <div v-if="review.loadError" class="ra-takes-error">{{ NO_RECORDINGS_TEXT }}</div>
      <template v-else>
        <div v-if="review.deleteProblem" class="ra-takes-error" role="alert">{{ review.deleteProblem }}</div>
        <div
          v-for="t in review.takes"
          :key="t.recording_id"
          class="ra-take-card"
          :class="{ 'is-active': review.selectedTake?.recording_id === t.recording_id }"
          :title="micNameOf(t)"
        >
          <!-- a mouse click keeps the focus where it was, so Space still plays afterwards -->
          <button
            type="button"
            class="ra-take-select"
            :aria-pressed="review.selectedTake?.recording_id === t.recording_id"
            @mousedown.prevent
            @click="selectTake(t)"
            @keydown.space.stop
          >
            <span class="ra-take-label" :title="heardOf(t)">{{ heardOf(t) || t.recording_id }}</span>
            <span class="ra-take-meta">
              <span>{{ formatTime(Number(t.duration_sec ?? 0)) }}</span>
              <span>{{ formatSampleRate(t.sample_rate) }}</span>
            </span>
            <span class="ra-take-time">{{ formatCreated(t.created_iso) || t.recording_id }}</span>
            <span v-if="isTestTake(t)" class="ra-take-env-badge">{{ TEST_ENVIRONMENT_TAG }}</span>
          </button>
          <RaConfirmButton class="ra-take-delete-btn" label="×" question="Delete?" title="Delete this recording and both its sound files" spoken-label="Delete recording" @confirm="deleteTake(t.recording_id)" />
        </div>
      </template>
    </div>
  </aside>
</template>
