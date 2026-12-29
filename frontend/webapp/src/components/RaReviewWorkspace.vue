<script setup lang="ts">
// The chosen take: play both tracks in step, switch between them and see what was measured.
// In a small window the sound and the details are two tabs, so nothing has to scroll.
import { computed, ref } from 'vue';
import { PLAYBACK_VOLUME_SLIDER } from '../constants/audioConstants';
import { TEST_ENVIRONMENT_TAG } from '../constants/testEnvironment';
import { NO_RECORDINGS_TEXT } from '../constants/toastConstants';
import { comparePlayer } from '../review/comparePlayer';
import { ReviewConstants } from '../review/ReviewConstants';
import { isTestTake } from '../review/reviewFormat';
import { review } from '../review/reviewState';
import { missingTakeReason } from '../review/takeLibrary';
import { heardNameOf } from '../workstation/auditionLabel';
import { tabPanelAttrs } from '../workstation/tabStep';
import { isNarrowCompare, isSplitCompare } from '../workstation/windowLayout';
import { hashOf } from '../constants/appTabs';
import RaChoiceRow from './RaChoiceRow.vue';
import RaReviewDetails from './RaReviewDetails.vue';
import RaReviewTrackCard from './RaReviewTrackCard.vue';
import RaTabRow, { type TabItem } from './RaTabRow.vue';

type ReviewPart = 'sound' | 'details';
const PARTS: readonly TabItem<ReviewPart>[] = [
  { id: 'sound', label: 'Sound', elementId: 'ra-review-tab-sound', controls: 'ra-review-panel-transport ra-review-panel-tracks' },
  { id: 'details', label: 'Details', elementId: 'ra-review-tab-details', controls: 'ra-review-panel-kpi ra-review-panel-snapshot' },
];
const part = ref<ReviewPart>('sound');
const take = computed(() => review.selectedTake);
const missing = computed(() => missingTakeReason());
const isA = computed(() => review.activeTrack === ReviewConstants.TRACK_A);
/** What was heard while the take was recorded, named as in the status bar. */
const heard = computed(() => heardNameOf(take.value?.audition_mode, take.value?.selected_node_ids, take.value?.audition_label));
const target = computed(() => heard.value || 'Monitored Sound');
const trackBName = computed(() => `${heard.value || 'Monitored Sound'}${take.value && isTestTake(take.value) ? ` · [${TEST_ENVIRONMENT_TAG}]` : ''}`);
const trackChoices = computed(() => [
  { value: ReviewConstants.TRACK_A, label: 'A · Raw Mic Input', id: 'ra-btn-listen-a', activeClass: 'is-active-a' },
  { value: ReviewConstants.TRACK_B, label: `B · ${target.value}`, id: 'ra-btn-listen-b', title: target.value, activeClass: 'is-active-b' },
]);
/** True while the part is on the page. */
const shows = (id: ReviewPart): boolean => !isSplitCompare.value || part.value === id;
/** The attributes of a part that is shown as a tab panel; its tab names it. */
const panelOf = (id: ReviewPart): Record<string, string> =>
  tabPanelAttrs(isSplitCompare.value, PARTS.find((entry) => entry.id === id)?.elementId ?? '');
</script>

<template>
  <div id="ra-workspace" class="ra-compare__workspace" :class="{ 'is-narrow': isNarrowCompare, 'is-split': isSplitCompare }">
    <div v-if="!take" id="ra-empty-state" class="ra-compare__empty">
      <h2 v-if="missing === 'loading'">Loading Recordings…</h2>
      <template v-else-if="missing === 'unreachable'">
        <h2>Recordings Not Available</h2>
        <p>{{ NO_RECORDINGS_TEXT }}</p>
      </template>
      <template v-else>
        <h2>No Recordings Yet</h2>
        <p>
          In the graph, press the headphones on a filter's card to take that filter out of what you hear, or to add
          it again. Then press the round <b>Record</b> button. The
          <b>Raw Microphone Input</b> and your <b>Selected Monitor Output</b> are recorded at the same time, and you can
          compare them side by side here.
        </p>
        <a class="ra-nav-btn" :href="hashOf('graph')">Open Graph view →</a>
      </template>
    </div>

    <div v-else id="ra-review-content" class="ra-compare__content">
      <RaTabRow v-if="isSplitCompare" class="ra-subtabs__row" :tabs="PARTS" :active="part" tab-class="ra-subtabs__tab" @select="part = $event" />

      <section v-show="shows('sound')" id="ra-review-panel-transport" class="ra-transport" v-bind="panelOf('sound')">
        <div class="ra-transport__controls">
          <button id="ra-btn-play" type="button" class="ra-transport__btn ra-transport__btn--primary" @click="comparePlayer.togglePlay()">
            <svg aria-hidden="true" width="10" height="10" viewBox="0 0 10 10" fill="currentColor"><path :d="review.isPlaying ? 'M2 1h2v8H2zM6 1h2v8H6z' : 'M2 1l7 4-7 4z'"></path></svg><span>{{ review.isPlaying ? 'Pause' : 'Play' }}</span>
          </button>
          <button id="ra-btn-stop" type="button" class="ra-transport__btn" @click="comparePlayer.stop(true)">
            <svg aria-hidden="true" width="10" height="10" viewBox="0 0 10 10" fill="currentColor"><path d="M1.5 1.5h7v7h-7z"></path></svg><span>Stop</span>
          </button>
          <button id="ra-btn-loop" type="button" class="ra-transport__btn" :class="{ 'is-on': review.isLooping }" :aria-pressed="review.isLooping" @click="comparePlayer.toggleLoop()">
            <svg aria-hidden="true" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3l4 4-4 4M3 11V9a2 2 0 0 1 2-2h16M7 21l-4-4 4-4M21 13v2a2 2 0 0 1-2 2H3"></path></svg><span>Loop: {{ review.isLooping ? 'ON' : 'OFF' }}</span>
          </button>
        </div>

        <RaChoiceRow class="ra-transport__ab" aria-label="Track you hear" button-class="ra-transport__ab-btn" :options="trackChoices"
          :value="review.activeTrack" @change="comparePlayer.setActiveTrack($event)" />

        <label class="ra-transport__volume">
          <span>Volume</span>
          <input id="ra-vol-slider" type="range" v-bind="PLAYBACK_VOLUME_SLIDER" :value="review.volume" title="Volume of the playback" aria-label="Volume of the playback" @input="comparePlayer.setVolume(($event.target as HTMLInputElement).value)">
        </label>
      </section>

      <section v-show="shows('sound')" id="ra-review-panel-tracks" class="ra-compare__tracks" v-bind="panelOf('sound')">
        <RaReviewTrackCard track="raw" name="Raw Microphone Input" :is-heard="isA" :url="take.raw_audio_url" :peak-db="take.raw_peak_dbfs" :rms-db="take.raw_rms_dbfs" />
        <RaReviewTrackCard track="proc" :name="trackBName" :is-heard="!isA" :url="take.processed_audio_url" :peak-db="take.proc_peak_dbfs" :rms-db="take.proc_rms_dbfs" />
      </section>

      <RaReviewDetails v-if="shows('details')" :take="take" :panel="panelOf('details')" />
    </div>
  </div>
</template>
