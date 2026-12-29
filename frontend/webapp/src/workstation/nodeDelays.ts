// How much each filter adds to the delay of the voice: read from the app's state and put into words.
import type { NodeId } from '../types/pipeline';
import { list, num, text } from './apiValues.ts';

/** The delay of one filter, in milliseconds. */
export interface NodeDelay {
  nodeId: NodeId;
  /** What the filter needs to look ahead. */
  ownMs: number;
  /** Waiting until enough sound has come in. */
  waitingMs: number;
  computingMs: number;
  totalMs: number;
  /** False while no sound runs: the numbers are then only what the filters report. */
  isMeasured: boolean;
}

const FINE_BELOW_MS = 9.95;
const NONE_BELOW_MS = 0.05;

/** Read the list of the app; empty when it sends none. */
export function readNodeDelays(raw: unknown): NodeDelay[] {
  return list(raw)
    .map((row) => ({
      nodeId: text(row.node_id) as NodeId,
      ownMs: num(row.own_ms),
      waitingMs: num(row.waiting_ms),
      computingMs: num(row.computing_ms),
      totalMs: num(row.total_ms),
      isMeasured: row.is_measured === true,
    }))
    .filter((row) => Boolean(row.nodeId));
}

/** A time as a short number: one decimal below ten, none above. */
export function shortMs(valueMs: number): string {
  if (valueMs < NONE_BELOW_MS) return '0';
  return valueMs < FINE_BELOW_MS ? String(Number(valueMs.toFixed(1))) : String(Math.round(valueMs));
}

/** The delay of one filter with its unit; "about" stands in front of what was not measured. */
export function nodeDelayText({ totalMs, isMeasured }: NodeDelay): string {
  const isExact = isMeasured || totalMs < NONE_BELOW_MS;
  return `${isExact ? '' : 'about '}${shortMs(totalMs)} ms`;
}

/** What the delay of one filter consists of. */
export function delayPartsText({ ownMs, waitingMs, computingMs }: NodeDelay): string {
  return `${shortMs(ownMs)} own · ${shortMs(waitingMs)} waiting · ${shortMs(computingMs)} computing`;
}

/** The filters with the longest delay first. */
export function longestFirst(rows: readonly NodeDelay[]): NodeDelay[] {
  return [...rows].sort((first, second) => second.totalMs - first.totalMs);
}

/** All delays together. */
export function sumOfDelays(rows: readonly NodeDelay[]): number {
  return rows.reduce((sum, row) => sum + row.totalMs, 0);
}
