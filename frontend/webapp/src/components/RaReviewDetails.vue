<script setup lang="ts">
// The numbers of a take and the settings it was recorded with.
import { computed } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { APP_SAMPLE_RATE } from '../constants/audioConstants';
import { micNameOf } from '../review/reviewFormat';
import { isNodeOn, snapshotDetails, snapshotText } from '../review/reviewSnapshot';
import type { NodeId } from '../types/pipeline';
import type { RecordingTake } from '../types/review';
import { heardNameOf } from '../workstation/auditionLabel';
import { numberText } from '../workstation/minusSign';

// `panel` holds the tab attributes of both sections while the details are a tab.
const props = defineProps<{ take: RecordingTake; panel?: Record<string, string> }>();
/** A difference in dB with its sign. */
const signed = (value: number | undefined): string => numberText(Number(value ?? 0), { digits: 2, unit: 'dB', signed: true });
/** What was heard while it was recorded, named as in the status bar. */
const heard = computed(() => heardNameOf(props.take.audition_mode, props.take.selected_node_ids, props.take.audition_label));
const micName = computed(() => micNameOf(props.take) || 'Default Microphone');
/** The name of a node, or its id when it has none. */
const titleOf = (nodeId: string): string => NODE_CATALOG_META[nodeId as NodeId]?.title ?? nodeId;

const snapshot = computed(() => {
  const selected = new Set(props.take.selected_node_ids ?? []);
  return Object.entries(props.take.node_params_snapshot ?? {})
    .filter(([key]) => key !== 'user_note')
    .map(([nodeId, info]) => ({
      nodeId,
      title: titleOf(nodeId),
      isSelected: selected.has(nodeId),
      isOn: isNodeOn(info),
      text: snapshotText(nodeId, info),
      details: snapshotDetails(info),
    }));
});
</script>

<template>
  <section id="ra-review-panel-kpi" class="ra-kpi-row" v-bind="panel">
    <div class="ra-kpi-card">
      <div class="ra-kpi-label">Microphone</div>
      <div id="ra-kpi-mic" class="ra-kpi-val ra-kpi-val--mic" :title="micName">{{ micName }}</div>
    </div>
    <div class="ra-kpi-card">
      <div class="ra-kpi-label">Monitored</div>
      <div id="ra-kpi-audition" class="ra-kpi-val ra-kpi-val--target" :title="heard">{{ heard || 'Master Output' }}</div>
    </div>
    <div class="ra-kpi-card" title="Louder or quieter than the microphone at the loudest moment (B minus A)">
      <div class="ra-kpi-label">Loudest Moment</div>
      <div id="ra-kpi-peak-delta" class="ra-kpi-val">{{ signed(take.peak_delta_db) }}</div>
    </div>
    <div class="ra-kpi-card" title="Louder or quieter than the microphone on average (B minus A)">
      <div class="ra-kpi-label">Average Loudness</div>
      <div id="ra-kpi-rms-delta" class="ra-kpi-val">{{ signed(take.rms_delta_db) }}</div>
    </div>
    <div class="ra-kpi-card">
      <div class="ra-kpi-label">Sample Rate</div>
      <div id="ra-kpi-sr" class="ra-kpi-val">{{ Number(take.sample_rate || APP_SAMPLE_RATE).toLocaleString() }} Hz</div>
    </div>
  </section>

  <section id="ra-review-panel-snapshot" class="ra-snapshot-card" v-bind="panel">
    <p v-if="take.notice" class="ra-take-notice" role="note">{{ take.notice }}</p>
    <div class="ra-snapshot-title">Settings Used for This Recording</div>
    <div id="ra-snapshot-grid" class="ra-snapshot-grid">
      <div v-if="snapshot.length === 0" class="ra-snap-params">No settings were saved with this recording.</div>
      <div v-for="n in snapshot" :key="n.nodeId" class="ra-snap-node" :class="{ 'is-selected': n.isSelected }">
        <div class="ra-snap-node-head">
          <span>{{ n.title }}</span>
          <span class="ra-snap-status" :class="{ 'is-off': !n.isOn }">{{ n.isOn ? 'ON' : 'OFF' }}</span>
        </div>
        <div class="ra-snap-params" :title="n.details">{{ n.text }}</div>
      </div>
    </div>
  </section>
</template>
