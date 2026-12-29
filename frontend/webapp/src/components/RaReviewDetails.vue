<script setup lang="ts">
// The numbers of a take and the settings it was recorded with.
import { computed } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { APP_SAMPLE_RATE } from '../constants/audioConstants';
import { AVERAGE_TEXT, LOUDEST_TEXT } from '../review/ReviewConstants';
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
  <section id="ra-review-panel-kpi" class="ra-compare__kpis" v-bind="panel">
    <div class="ra-kpi">
      <div class="ra-kpi__label">Microphone</div>
      <div id="ra-kpi-mic" class="ra-kpi__value ra-kpi__value--mic" :title="micName">{{ micName }}</div>
    </div>
    <div class="ra-kpi">
      <div class="ra-kpi__label">Monitored</div>
      <div id="ra-kpi-audition" class="ra-kpi__value ra-kpi__value--target" :title="heard">{{ heard || 'Master Output' }}</div>
    </div>
    <div class="ra-kpi" title="Louder or quieter than the microphone at the loudest moment (B minus A)">
      <div class="ra-kpi__label">{{ LOUDEST_TEXT }}</div>
      <div id="ra-kpi-peak-delta" class="ra-kpi__value">{{ signed(take.peak_delta_db) }}</div>
    </div>
    <div class="ra-kpi" title="Louder or quieter than the microphone on average (B minus A)">
      <div class="ra-kpi__label">{{ AVERAGE_TEXT }}</div>
      <div id="ra-kpi-rms-delta" class="ra-kpi__value">{{ signed(take.rms_delta_db) }}</div>
    </div>
    <div class="ra-kpi">
      <div class="ra-kpi__label">Sample Rate</div>
      <div id="ra-kpi-sr" class="ra-kpi__value">{{ Number(take.sample_rate || APP_SAMPLE_RATE).toLocaleString() }} Hz</div>
    </div>
  </section>

  <section id="ra-review-panel-snapshot" class="ra-snapshot" v-bind="panel">
    <p v-if="take.notice" class="ra-compare__notice" role="note">{{ take.notice }}</p>
    <div class="ra-snapshot__title">Settings Used for This Recording</div>
    <div id="ra-snapshot-grid" class="ra-snapshot__grid">
      <div v-if="snapshot.length === 0" class="ra-snapshot__params">No settings were saved with this recording.</div>
      <div v-for="node in snapshot" :key="node.nodeId" class="ra-snapshot__node" :class="{ 'is-selected': node.isSelected }">
        <div class="ra-snapshot__node-header">
          <span>{{ node.title }}</span>
          <span class="ra-snapshot__status" :class="{ 'is-off': !node.isOn }">{{ node.isOn ? 'ON' : 'OFF' }}</span>
        </div>
        <div class="ra-snapshot__params" :title="node.details">{{ node.text }}</div>
      </div>
    </div>
  </section>
</template>
