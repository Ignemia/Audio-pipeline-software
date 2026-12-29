<script setup lang="ts">
import { computed } from 'vue';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { NodeId, NodeMeta, NodePosition } from '../types/pipeline';
import type { CardRow, CardView } from '../workstation/nodeCardStats';
import type { NodeFaultState } from '../workstation/dspHealthSummary';
import type { PinId } from '../types/pipeline';
import type { DockSide, PinDock } from '../workstation/wireGeometry';
import { pinTitle, pinsForLayout } from '../workstation/wireGeometry';
import { nodeElementId } from '../workstation/wsState';

const props = defineProps<{
  meta: NodeMeta;
  view: CardView;
  position: NodePosition;
  hidden: boolean;
  locked: boolean;
  monitored: boolean;
  selected: boolean;
  bypassed: boolean;
  dragging: boolean;
  faultState: NodeFaultState;
  faultBadge: string;
  faultTooltip: string;
  docks: Partial<Record<PinId, PinDock>>;
  /** Input pins a wire ends at. */
  wired: PinId[];
  activePin: PinId | null;
  hoverPin: PinId | null;
}>();

const emit = defineEmits<{
  (e: 'open', shiftKey: boolean): void;
  (e: 'toggle-monitor', id: NodeId): void;
  (e: 'pin-down', pin: PinId, ev: PointerEvent): void;
}>();

/** Characters that fit one row in the normal size. */
const LONG_ROW = 24;
/** Rows a card has room for; a long value of a card with fewer rows breaks into a second line. The styles cap it. */
const CARD_ROWS = 3;
/** A badge with more characters is set tighter, so that the name of the node stays whole. */
const WIDE_BADGE = 8;
/** Only one with more characters than this is smaller than other texts, and only in the small window. */
const LONGEST_BADGE = 10;

const pins = computed(() => pinsForLayout(props.meta.pins));

/** How a row shows a value that is too long for one line. */
function valueClasses(row: CardRow): Record<string, boolean> {
  const shown = row.label.length + row.value.length;
  const isLong = shown + (row.extra?.length ?? 0) > LONG_ROW;
  const hasFreeRow = props.view.rows.length < CARD_ROWS;
  return { 'is-long': isLong && !hasFreeRow, 'is-long-by-extra': isLong && shown <= LONG_ROW, 'is-wrapped': isLong && hasFreeRow };
}

/** How a badge is set: the longer its text, the tighter. */
function badgeClasses(text: string): Record<string, boolean> {
  return { 'is-wide': text.length > WIDE_BADGE, 'is-longest': text.length > LONGEST_BADGE };
}

/** The side a pin sits on: where its wire docks it, else inputs left and the output right. */
function pinSide(pin: PinId): DockSide {
  const dock = props.docks[pin];
  if (dock) return dock.side;
  return pin === 'pin-out' ? 'right' : 'left';
}

/** The classes of one pin: its kind, the side it sits on and what is happening to it. */
function pinClasses(pin: PinId): Record<string, boolean> {
  const isIn = pin !== 'pin-out';
  return {
    'ra-pin--in': isIn,
    'ra-pin--main': pin === 'pin-in-main',
    'ra-pin--anc': pin === 'pin-in-anc',
    'ra-pin--out': pin === 'pin-out',
    [`ra-pin--dock-${pinSide(pin)}`]: true,
    'is-active': props.activePin === pin,
    'is-target-hover': props.hoverPin === pin,
  };
}

const monitorTitle = computed(() => {
  if (props.locked) return LOCKED_NODE_TEXT.card;
  return props.monitored
    ? 'Applied to monitor — Click to exclude from the monitor'
    : 'Not applied to monitor — Click to include in the monitor';
});

// The level bar is uncovered from the left as the sound gets louder.
const meterFillStyle = computed((): Record<string, string> | undefined => {
  const meter = props.view.meter;
  if (!meter || meter.kind !== 'level') return undefined;
  return { clipPath: `inset(0 ${(100 - meter.percent).toFixed(1)}% 0 0)` };
});

const meterTitle = computed((): string => {
  const meter = props.view.meter;
  if (!meter) return '';
  if (meter.kind === 'level') return 'Live peak level';
  if (meter.open === null) return 'Gate state: no data';
  return meter.open ? 'Gate open' : 'Gate closed';
});

/** A click on the card, Enter or Space, with Shift or without. */
function onCardOpen(ev: MouseEvent | KeyboardEvent): void {
  emit('open', ev.shiftKey);
}
</script>

<template>
  <div
    :id="nodeElementId(meta.id)"
    class="ra-node"
    :class="{
      'ra-node--two-in': meta.pins === 'two-in',
      'is-hidden': hidden,
      'is-locked': locked,
      'is-selected': selected,
      'is-bypassed': bypassed,
      'is-dragging': dragging,
      'is-faulted': faultState !== 'ok',
      'is-fault-bypassed': faultState === 'bypassed',
    }"
    :data-name="meta.title"
    :data-node-id="meta.id"
    :style="{ left: `${position.x}px`, top: `${position.y}px` }"
    tabindex="0"
    role="group"
    :aria-label="meta.title"
    aria-description="Enter opens the settings. With Shift the filter goes into or out of the monitor. The menu key or Shift+F10 opens a menu to connect the filter and more."
    @click="onCardOpen"
    @keydown.enter.self="onCardOpen"
    @keydown.space.self.prevent="onCardOpen"
  >
    <div
      v-for="pin in pins"
      :key="pin"
      class="ra-pin"
      :class="pinClasses(pin)"
      :data-pin="pin"
      :title="pinTitle(meta.id, pin, wired.includes(pin))"
      :style="docks[pin]?.style"
      @pointerdown="emit('pin-down', pin, $event)"
      @click.stop
    />
    <div class="ra-node__header" :class="`ra-node__header--${meta.category}`">
      <div class="ra-node__title-group">
        <button
          type="button"
          class="ra-monitor-btn"
          :class="{ 'is-monitored': monitored && !locked, 'is-locked': locked }"
          :id="`ra-mon-btn-${meta.id}`.replace(/_/g, '-')"
          :data-node="meta.id"
          :aria-pressed="monitored && !locked ? 'true' : 'false'"
          :title="monitorTitle"
          @pointerdown.stop
          @click.stop="emit('toggle-monitor', meta.id)"
        >
          <svg class="ra-monitor-btn__icon" viewBox="0 0 12 12" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round" aria-hidden="true">
            <path d="M1.4 7.3V5.6a4.6 4.6 0 0 1 9.2 0v1.7"></path>
            <path class="ra-monitor-btn__cups" d="M1.4 6.7h2v4h-.6A1.4 1.4 0 0 1 1.4 9.3ZM10.6 6.7h-2v4h.6a1.4 1.4 0 0 0 1.4-1.4Z"></path>
          </svg>
        </button>
        <span class="ra-node__title">{{ meta.title }}</span>
      </div>
      <span v-if="locked" class="ra-badge--locked">LOCKED</span>
      <span v-else-if="faultState !== 'ok'" class="ra-badge--fault" :class="[`is-${faultState}`, badgeClasses(faultBadge)]" :title="faultTooltip">{{ faultBadge }}</span>
      <span
        v-show="!locked && faultState === 'ok'"
        :id="view.badgeId"
        class="ra-badge"
        :class="[view.badgeClass, badgeClasses(view.badge)]"
        :style="view.badgeColor ? { color: view.badgeColor } : undefined"
      >{{ view.badge }}</span>
    </div>
    <div class="ra-node__body">
      <div v-for="row in view.rows" :key="row.label" class="ra-node__row">
        <span>{{ row.label }}</span><span
          :id="row.id"
          class="ra-node__value"
          :class="valueClasses(row)"
          :title="`${row.value}${row.extra ?? ''}`"
          :style="row.color ? { color: row.color } : undefined"
        ><span class="ra-node__value-text">{{ row.value }}<span v-if="row.extra" class="ra-node__value-extra">{{ row.extra }}</span></span></span>
      </div>
    </div>
    <div
      v-if="view.meter"
      class="ra-node__meter"
      :class="{
        'ra-node__meter--level': view.meter.kind === 'level',
        'ra-node__meter--gate': view.meter.kind === 'gate',
        'is-open': view.meter.kind === 'gate' && view.meter.open === true,
        'is-closed': view.meter.kind === 'gate' && view.meter.open === false,
      }"
      :title="meterTitle"
    >
      <div class="ra-node__meter-fill" :style="meterFillStyle"></div>
    </div>
  </div>
</template>
