// How the size of the app window changes the layout.
import { computed } from 'vue';
import { COMPACT_BELOW, COMPACT_CANVAS_SCALE, COMPARE_NARROW_BELOW, TIGHT_DIALOG_BELOW, TIGHT_STATS_BELOW } from '../constants/windowLayout';
import { windowSize } from './wsState';

export const isCompact = computed(() => windowSize.width < COMPACT_BELOW.width || windowSize.height < COMPACT_BELOW.height);

/** A node dialog is tight earlier than the rest of the app: in a small window, and in a fairly low one. */
export const isTightDialog = computed(() => isCompact.value || windowSize.height < TIGHT_DIALOG_BELOW);

/** The Stats tiles are tight in a small window, and also in a wide one that is too low for their rows. */
export const isTightStats = computed(() => isCompact.value || windowSize.height < TIGHT_STATS_BELOW);

/** Compare shows its numbers in three columns and shortens its track heads. */
export const isNarrowCompare = computed(() => windowSize.width < COMPARE_NARROW_BELOW);

/** Screen distance for one unit of a saved card place; the whole default graph fits the smallest window. */
export const canvasScale = computed(() => (isCompact.value ? COMPACT_CANVAS_SCALE : { x: 1, y: 1 }));
