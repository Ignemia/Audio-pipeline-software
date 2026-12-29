// Plot mapping, backend response and handle slopes of the equalizer popup. No curve is computed here.
import { EQ_MAX_DB, EQ_MAX_HZ, EQ_MIN_HZ } from '../constants/eqLimits.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';
import { logRatio, logValue } from './logScale.ts';

export const MAX_SLOPE_DB_PER_OCT = 96;

const HALF_HEIGHT_USED = 0.42;
/** Decibels from the plot's top edge to its bottom edge; the curve and the spectrum share this scale. */
export const PLOT_SPAN_DB = EQ_MAX_DB / HALF_HEIGHT_USED;
export const PLOT_MARGIN = 12;

/** The drawn and the actual curve of the equalizer, as the app answers. */
export interface EqResponse {
  freqs: number[];
  target: number[];
  actual: number[];
  removed: { lowHz: number; highHz: number }[];
}

/** Place of a frequency on the log axis: 0 at the lowest, 1 at the highest. */
export function hzToRatio(hz: number): number {
  return logRatio(hz, EQ_MIN_HZ, EQ_MAX_HZ);
}

/** The frequency at a place of the log axis. */
export function ratioToHz(ratio: number): number {
  return logValue(ratio, EQ_MIN_HZ, EQ_MAX_HZ);
}

/** Horizontal position on the plot's log axis; the curve and the spectrum share it. */
export function xOfHz(hz: number, width: number): number {
  return PLOT_MARGIN + hzToRatio(hz) * (width - 2 * PLOT_MARGIN);
}

/** Height of a gain on the plot, 0 dB in the middle. */
export function dbToY(db: number, height: number): number {
  return height / 2 - (db / PLOT_SPAN_DB) * height;
}

/** The gain at a height of the plot. */
export function yToDb(y: number, height: number): number {
  return ((height / 2 - y) / height) * PLOT_SPAN_DB;
}

/** Baseline of a gain line's label; in a low plot the top one would lose its upper half without the lower bound. */
export function gainLabelY(db: number, height: number, textHeight: number): number {
  return Math.max(textHeight, dbToY(db, height) - 2); // no label stands higher than its own height
}

/** True for a list of finite numbers only. */
const isFiniteList = (value: unknown): value is number[] =>
  Array.isArray(value) && value.every((item) => typeof item === 'number' && Number.isFinite(item));

/** The `response` object of the eq node state, or null when it is absent or inconsistent. */
export function parseResponse(data: unknown): EqResponse | null {
  const raw = data as Record<string, unknown> | null | undefined;
  if (!raw || typeof raw !== 'object') return null;
  const { freqs_hz: freqs, target_db: target, response_db: actual, removed } = raw;
  if (!isFiniteList(freqs) || !isFiniteList(target) || !isFiniteList(actual) || !Array.isArray(removed)) return null;
  if (target.length !== freqs.length || actual.length !== freqs.length || freqs.some((hz) => hz <= 0)) return null;
  const ranges: { lowHz: number; highHz: number }[] = [];
  for (const item of removed) {
    if (!item || typeof item !== 'object') return null;
    const range = item as Record<string, unknown>;
    if (typeof range.low_hz !== 'number' || typeof range.high_hz !== 'number') return null;
    if (!Number.isFinite(range.low_hz) || !Number.isFinite(range.high_hz)) return null;
    ranges.push({ lowHz: range.low_hz, highHz: range.high_hz });
  }
  return { freqs, target, actual, removed: ranges };
}

/** Value of a response line at any frequency, linear on the log axis; position is 0 to 1 between two points. */
function lineAt(freqs: number[], values: number[], hz: number): number {
  let i = 1;
  while (i < freqs.length - 1 && freqs[i] < hz) i++;
  const denom = Math.log(freqs[i] / freqs[i - 1]);
  if (!Number.isFinite(denom) || denom === 0) return values[i - 1] ?? 0;
  const position = Math.log(hz / freqs[i - 1]) / denom;
  return values[i - 1] + clampNumber(position, 0, 1) * (values[i] - values[i - 1]);
}

/** Slope of the drawn line at a point, in dB per octave. */
export function slopeAt(response: EqResponse | null, hz: number): number {
  if (!response || response.freqs.length < 2) return 0;
  const step = 0.05;
  const up = lineAt(response.freqs, response.target, hz * Math.pow(2, step));
  const down = lineAt(response.freqs, response.target, hz * Math.pow(2, -step));
  return (up - down) / (2 * step);
}

/** Slope of the line from a point to a dragged handle end. */
export function slopeFromPointer(hz: number, db: number, pointerHz: number, pointerDb: number): number {
  const minOctaves = 0.05;
  let octaves = Math.log2(pointerHz / hz);
  if (Math.abs(octaves) < minOctaves) octaves = octaves < 0 ? -minOctaves : minOctaves;
  return clampNumber((pointerDb - db) / octaves, -MAX_SLOPE_DB_PER_OCT, MAX_SLOPE_DB_PER_OCT);
}

const HANDLE_OCTAVES = 0.3;
/** A dragged handle stays at least this ratio away from its point, so its slope stays finite. */
export const HANDLE_MIN_HZ_RATIO = 1.03;
const NEIGHBOUR_SHARE = 0.4;
const EDGE_PX = 5;
const GRAB_PX = 14;

/**
 * End of a tangent handle. It stays short of the neighbouring point, so both can be grabbed,
 * and inside the plot, so a steep one can be grabbed again.
 */
export function handleEnd(
  freqs: number[], index: number, db: number, slope: number, side: number, height: number
): { hz: number; db: number } {
  const hz = freqs[index];
  if (height <= 2 * EDGE_PX || !Number.isFinite(slope)) return { hz, db };
  const beside = freqs[index + side];
  const gap = beside === undefined ? Infinity : Math.abs(Math.log2(beside / hz));
  let octaves = Math.min(HANDLE_OCTAVES, NEIGHBOUR_SHARE * gap);
  const rise = side * slope * octaves;
  const room = Math.max(0, rise > 0 ? yToDb(EDGE_PX, height) - db : db - yToDb(height - EDGE_PX, height));
  if (Math.abs(rise) > room) octaves *= room / Math.abs(rise);
  return { hz: hz * Math.pow(2, side * octaves), db: db + side * slope * octaves };
}

/** The closest item within reach of the pointer; on a tie the earlier list wins. */
export function nearestItem<T extends { x: number; y: number }>(items: T[], x: number, y: number): T | null {
  let best: T | null = null;
  let distance = GRAB_PX;
  for (const item of items) {
    const away = Math.hypot(x - item.x, y - item.y);
    if (away < distance) {
      distance = away;
      best = item;
    }
  }
  return best;
}

/** Mouse pointer over a point or handle: it shows the directions a drag can move it. */
export function plotCursor(free: { gain: boolean; frequency: boolean }, grabbing: boolean): string {
  if (free.gain && free.frequency) return grabbing ? 'grabbing' : 'grab';
  if (free.gain) return 'ns-resize';
  return free.frequency ? 'ew-resize' : 'not-allowed';
}

/** The slope lists with one point set by hand. */
export function withSlope(
  count: number, slopes: number[], manual: number[], index: number, slope: number
): { slopes: number[]; slopeManual: number[] } {
  const next = Array.from({ length: count }, (_, i) => slopes[i] ?? 0);
  const flags = Array.from({ length: count }, (_, i) => manual[i] ?? 0);
  next[index] = slope;
  flags[index] = 1;
  return { slopes: next, slopeManual: flags };
}
