// Shared formatting helpers for the live readouts of the node popups.
import { AecUiConstants, CompressorUiConstants, SILENCE_TEXT } from '../constants/dspUiConstants.ts';
import { withMinusSign } from './minusSign.ts';

/** The values one node reports. */
export type Metrics = Record<string, unknown>;

/** The own values of a node in this packet; null without them. */
export function nodeCustomMetrics(telem: Record<string, unknown> | null, nodeId: string): Metrics | null {
  if (!telem) return null;
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  const node = map[nodeId];
  return node && node.custom_metrics ? (node.custom_metrics as Metrics) : null;
}

/** True while the echo canceller has no speaker sound to work against. */
export function isEchoIdle(metrics: Metrics): boolean {
  return !metrics[AecUiConstants.TELEM_LOOPBACK_ACTIVE] || metrics[AecUiConstants.TELEM_STATE] === AecUiConstants.STATE_IDLE;
}

/** True when the node was skipped in this packet; its metrics are those of its last block. */
function isBypassed(telem: Record<string, unknown>, nodeId: string): boolean {
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  return map[nodeId]?.is_bypassed === true;
}

/** Null without telemetry or with a bypassed node; a node without metrics gives an empty object. */
export function compMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem || isBypassed(telem, 'comp')) return null;
  return nodeCustomMetrics(telem, 'comp') ?? {};
}

/** A level with its unit, or dashes without a number. */
export function dbText(value: unknown, suffix: string): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return `-- ${suffix}`;
  return `${value.toFixed(1)} ${suffix}`;
}

/** A loudness as text; silence and no reading have their own words. */
export function lufsText(value: unknown): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return CompressorUiConstants.LUFS_NO_READING_TEXT;
  if (value <= CompressorUiConstants.LUFS_SILENCE_GATE) return SILENCE_TEXT;
  return withMinusSign(`${value.toFixed(1)} LUFS`);
}

/** Same rule for the limiter when it reports no custom metrics. */
export function limiterMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem || isBypassed(telem, 'limiter')) return null;
  return nodeCustomMetrics(telem, 'limiter') ?? {};
}
