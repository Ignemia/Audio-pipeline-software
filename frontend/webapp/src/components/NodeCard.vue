<script setup lang="ts">
import { computed } from 'vue';
import type { NodeId, NodeMeta, NodePosition } from '../types/pipeline';
import type { CardView } from '../workstation/nodeCardStats';
import type { NodeFaultState } from '../workstation/dspHealthSummary';
import type { PinClass, PinDock } from '../workstation/wireGeometry';
import { pinsForLayout } from '../workstation/wireGeometry';

const props = defineProps<{
  meta: NodeMeta;
  view: CardView;
  position: NodePosition;
  hidden: boolean;
  locked: boolean;
  monitored: boolean;
  selected: boolean;
  multiSelected: boolean;
  bypassed: boolean;
  dragging: boolean;
  faultState: NodeFaultState;
  faultBadge: string;
  faultTooltip: string;
  docks: Partial<Record<PinClass, PinDock>>;
  activePin: PinClass | null;
  hoverPin: PinClass | null;
}>();

const emit = defineEmits<{
  (e: 'open', shiftKey: boolean): void;
  (e: 'toggle-monitor', id: NodeId): void;
  (e: 'remove'): void;
  (e: 'pin-down', pin: PinClass, ev: PointerEvent): void;
}>();

const PIN_TITLES: Record<string, Partial<Record<PinClass, string>>> = {
  anc_input: { 'pin-out': 'Ambient Reference Audio Stream' },
  anc_filter: {
    'pin-in-main': 'Input 1: Main Vocal Stream',
    'pin-in-anc': 'Input 2: ANC Ambient Mic Reference',
    'pin-out': 'Output: Subtracted Clean Vocal Stream',
  },
};

const pins = computed(() => pinsForLayout(props.meta.pins));

function pinClasses(pin: PinClass): Record<string, boolean> {
  const dock = props.docks[pin];
  const isIn = pin !== 'pin-out';
  return {
    'ra-pin-in': pin === 'pin-in' || pin === 'pin-in-main' || pin === 'pin-in-anc',
    'ra-pin-in-main': pin === 'pin-in-main',
    'ra-pin-in-anc': pin === 'pin-in-anc',
    'ra-pin-out': pin === 'pin-out',
    'ra-pin-shape-square': isIn,
    'ra-pin-shape-circle': !isIn,
    [`ra-pin-dock-${dock ? dock.side : isIn ? 'left' : 'right'}`]: true,
    'ra-pin-active': props.activePin === pin,
    'ra-pin-target-hover': props.hoverPin === pin,
  };
}

const monitorTitle = computed(() => {
  if (props.locked) return 'Locked in Implemented-Only Test Env';
  return props.monitored
    ? 'Applied to monitor — Click to exclude from general monitor'
    : 'Not applied to monitor — Click to include in general monitor';
});

// Level bars reveal a fixed green-yellow-red gradient from the left, so colour tracks loudness.
const meterFillStyle = computed((): Record<string, string> | undefined => {
  const m = props.view.meter;
  if (!m || m.kind !== 'level') return undefined;
  return { clipPath: `inset(0 ${(100 - m.percent).toFixed(1)}% 0 0)` };
});

const meterTitle = computed((): string => {
  const m = props.view.meter;
  if (!m) return '';
  if (m.kind === 'level') return 'Live peak level';
  if (m.open === null) return 'Gate state: no data';
  return m.open ? 'Gate open' : 'Gate closed';
});

function onCardClick(ev: MouseEvent): void {
  emit('open', ev.shiftKey);
}
</script>

<template>
  <div
    :id="meta.domId"
    class="ra-audio-node"
    :class="{
      'ra-node-two-in': meta.pins === 'two-in',
      'is-hidden': hidden,
      'ra-node-locked': locked,
      'is-selected': selected,
      'ra-multi-selected': multiSelected,
      'is-bypassed': bypassed,
      'is-dragging': dragging,
      'ra-node-faulted': faultState !== 'ok',
      'ra-node-fault-bypassed': faultState === 'bypassed',
      'has-meter': Boolean(view.meter),
    }"
    :data-name="meta.title"
    :data-node-id="meta.id"
    :style="{ left: `${position.x}px`, top: `${position.y}px` }"
    @click="onCardClick"
  >
    <div
      v-for="pin in pins"
      :key="pin"
      class="ra-pin"
      :class="pinClasses(pin)"
      :data-pin="pin"
      :title="PIN_TITLES[meta.id]?.[pin]"
      :style="docks[pin]?.style"
      @pointerdown="emit('pin-down', pin, $event)"
    />
    <button
      type="button"
      class="ra-node-monitor-btn"
      :class="{ 'is-monitored': monitored && !locked, 'is-locked': locked }"
      :id="`mon-btn-${meta.id}`.replace(/_/g, '-')"
      :data-node="meta.id"
      :aria-pressed="monitored && !locked ? 'true' : 'false'"
      :title="monitorTitle"
      @pointerdown.stop
      @click.stop="emit('toggle-monitor', meta.id)"
    >
      <svg class="ra-hp-icon" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor"
        stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M3 18v-6a9 9 0 0 1 18 0v6"></path>
        <path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"></path>
        <line class="ra-hp-slash" x1="3" y1="3" x2="21" y2="21"></line>
      </svg>
    </button>
    <button v-if="meta.removable" type="button" class="ra-node-remove-btn" :title="meta.removeTitle" @click.stop="emit('remove')">×</button>
    <div class="ra-node-header">
      <div class="ra-node-title-group">
        <span class="ra-node-icon-dot" :class="`ra-${meta.dot}`"></span>
        <span>{{ meta.cardTitle }}</span>
      </div>
      <span
        class="ra-node-badge"
        :class="view.badgeClass"
        :id="view.badgeId"
        :style="view.badgeColor ? { color: view.badgeColor } : undefined"
      >{{ view.badge }}</span>
      <span v-if="locked" class="ra-node-locked-badge">LOCKED</span>
      <span v-if="faultState !== 'ok'" class="ra-node-fault-badge" :class="`is-${faultState}`" :title="faultTooltip">{{ faultBadge }}</span>
    </div>
    <div class="ra-node-body">
      <div v-for="row in view.rows" :key="row.label" class="ra-node-param-row">
        <span>{{ row.label }}</span><span class="ra-node-param-val" :id="row.id" :style="row.color ? { color: row.color } : undefined">{{ row.value }}</span>
      </div>
    </div>
    <div
      v-if="view.meter"
      class="ra-node-meter"
      :class="{
        'ra-node-meter--level': view.meter.kind === 'level',
        'ra-node-meter--gate': view.meter.kind === 'gate',
        'is-open': view.meter.kind === 'gate' && view.meter.open === true,
        'is-closed': view.meter.kind === 'gate' && view.meter.open === false,
      }"
      :title="meterTitle"
    >
      <div class="ra-node-meter__fill" :style="meterFillStyle"></div>
    </div>
  </div>
</template>
