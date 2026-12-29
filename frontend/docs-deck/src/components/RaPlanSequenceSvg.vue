<script setup lang="ts">
import { computed } from 'vue';
import type { PlanSequence } from '../types/plan';

const props = defineProps<{
  sequence: PlanSequence;
}>();

const LANE_W = 200;
const TOP = 46;
const STEP = 46;

const laneX = computed(() => {
  const map = new Map<string, number>();
  props.sequence.participants.forEach((participant, lane) => {
    map.set(participant, 30 + lane * LANE_W + LANE_W / 2);
  });
  return map;
});

const width = computed(() => 60 + props.sequence.participants.length * LANE_W);
const height = computed(() => TOP + (props.sequence.messages.length + 1) * STEP);

/** What a screen reader says for a message: its number, who sends it to whom, the text and the note. */
function spokenMessage(msg: PlanSequence['messages'][number], index: number): string {
  const receiver = msg.from === msg.to ? 'itself' : msg.to;
  const note = msg.note ? ` (${msg.note})` : '';
  return `${index + 1}: ${msg.from} to ${receiver}: ${msg.text}${note}`;
}

const rows = computed(() =>
  props.sequence.messages.map((msg, i) => {
    const x1 = laneX.value.get(msg.from) ?? 0;
    const x2 = laneX.value.get(msg.to) ?? 0;
    const y = TOP + 24 + i * STEP;
    const self = x1 === x2;
    // the arrow head stops 4 px before the line it points at
    const arrowEndX = x2 > x1 ? x2 - 4 : x2 + 4;
    // a message to oneself is a loop: 40 px out, 14 px down and back to 2 px before the line
    const d = self ? `M${x1},${y} h40 v14 h-38` : `M${x1},${y} H${arrowEndX}`;
    const textX = self ? x1 + 46 : Math.min(x1, x2) + 8;
    return { msg, d, textX, y, self, spoken: spokenMessage(msg, i) };
  })
);
</script>

<template>
  <div class="ra-plan-diagram">
    <svg :viewBox="`0 0 ${width} ${height}`" :width="width" :height="height" role="group" :aria-label="`Sequence: ${sequence.title}`">
      <defs>
        <marker id="ra-plan-seq-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
          <path d="M0,0 L10,5 L0,10 Z" class="ra-plan-marker-solid" />
        </marker>
      </defs>
      <g v-for="participant in sequence.participants" :key="participant">
        <rect :x="(laneX.get(participant) ?? 0) - LANE_W / 2 + 8" y="6" :width="LANE_W - 16" height="28" rx="5" class="ra-plan-lane__head" />
        <text :x="laneX.get(participant) ?? 0" y="24" text-anchor="middle" class="ra-plan-box__meta">{{ participant }}</text>
        <line :x1="laneX.get(participant) ?? 0" y1="34" :x2="laneX.get(participant) ?? 0" :y2="height - 6" class="ra-plan-lifeline" />
      </g>
      <!-- each message is one picture with a name, so that its text is not read a second time -->
      <g v-for="(row, i) in rows" :key="i" class="ra-plan-msg" role="img" :aria-label="row.spoken">
        <path :d="row.d" marker-end="url(#ra-plan-seq-arrow)" />
        <text :x="row.textX" :y="row.y - 6" class="ra-plan-msg__text">{{ i + 1 }}. {{ row.msg.text }}</text>
        <text v-if="row.msg.note" :x="row.textX" :y="row.y + (row.self ? 28 : 14)" class="ra-plan-edge__label">{{ row.msg.note }}</text>
      </g>
    </svg>
  </div>
</template>
