<script setup lang="ts">
import { recording, recordLabel, toggleRecord } from '../workstation/abRecording';
import { monitorButton, toggleMonitor } from '../workstation/wsTransport';

</script>

<template>
  <div class="ra-graph__actions">
    <button
      id="ra-btn-live-monitor"
      type="button"
      class="ra-round-btn ra-round-btn--monitor"
      :class="monitorButton.cls"
      :aria-label="`Monitor: ${monitorButton.label}`"
      title="Monitor: hear the selected sound on your output device"
      @click="toggleMonitor()"
    >
      <span v-show="monitorButton.hasLabel" id="ra-live-monitor-label" class="ra-round-btn__label">{{ monitorButton.label }}</span>
      <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
        <path d="M3 18v-6a9 9 0 0 1 18 0v6"></path>
        <path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"></path>
      </svg>
    </button>
    <button
      id="ra-btn-live-record"
      type="button"
      class="ra-round-btn"
      :class="{ 'is-recording': recording.isRecording }"
      :aria-label="recordLabel"
      title="Record the raw microphone and the selected sound side by side"
      @click="toggleRecord()"
    >
      <span v-show="recording.isRecording" id="ra-live-record-label" class="ra-round-btn__label">{{ recordLabel }}</span>
      <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="9.5" stroke="currentColor" stroke-width="1.9"></circle>
        <circle cx="12" cy="12" r="4.5" class="ra-round-btn__rec"></circle>
      </svg>
    </button>
  </div>
</template>
