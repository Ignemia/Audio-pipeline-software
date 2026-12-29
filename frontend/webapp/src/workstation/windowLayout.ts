// The size of the app window: how it is set and how it changes the layout.
import { computed } from 'vue';
import { clampNumber } from '../../../shared/src/types/common.ts';
import {
  COMPACT_BELOW,
  COMPACT_CANVAS_SCALE,
  COMPARE_NARROW_BELOW,
  SPLIT_COMPARE_BELOW,
  TIGHT_DIALOG_BELOW,
  TIGHT_STATS_BELOW,
} from '../constants/windowLayout';
import { WIN_BOUNDS } from '../constants/pipelineDefaults';
import { connection } from './connection';
import { windowSize } from './wsState';
import { syncLayout } from './settingsSave';

export const isCompact = computed(() => windowSize.width < COMPACT_BELOW.width || windowSize.height < COMPACT_BELOW.height);

/** A node dialog is tight earlier than the rest of the app: in a small window, and in a fairly low one. */
export const isTightDialog = computed(() => isCompact.value || windowSize.height < TIGHT_DIALOG_BELOW);

/** The Stats tiles are tight in a small window, and also in a wide one that is too low for their rows. */
export const isTightStats = computed(() => isCompact.value || windowSize.height < TIGHT_STATS_BELOW);

/** Compare shows its numbers in three columns and shortens its track heads. */
export const isNarrowCompare = computed(() => windowSize.width < COMPARE_NARROW_BELOW);

/** Compare splits Sound and Details into two tabs in a small window and below 790 px of height. */
export const isSplitCompare = computed(() => isCompact.value || windowSize.height < SPLIT_COMPARE_BELOW);

/** Screen distance for one unit of a saved card place; the whole default graph fits the smallest window. */
export const canvasScale = computed(() => (isCompact.value ? COMPACT_CANVAS_SCALE : { x: 1, y: 1 }));

/** Take a window size, kept within its limits. */
export function showWindowSize(w: number, h: number): void {
  windowSize.width = clampNumber(Math.round(w), WIN_BOUNDS.MIN_W, WIN_BOUNDS.MAX_W);
  windowSize.height = clampNumber(Math.round(h), WIN_BOUNDS.MIN_H, WIN_BOUNDS.MAX_H);
}

/** Save the window size as it is now; nothing while the saved values are being loaded. */
export function saveWindowSize(): void {
  if (!connection.isHydrating) void syncLayout({ ui: { width: windowSize.width, height: windowSize.height } });
}

/** A window size the user chose: take it and save it. */
export function setWindowSize(w: number, h: number): void {
  showWindowSize(w, h);
  saveWindowSize();
}

/** Switch between the largest and the usual window size. */
export function toggleMaxWindow(): void {
  if (windowSize.width === WIN_BOUNDS.MAX_W && windowSize.height === WIN_BOUNDS.MAX_H) setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
  else setWindowSize(WIN_BOUNDS.MAX_W, WIN_BOUNDS.MAX_H);
}
