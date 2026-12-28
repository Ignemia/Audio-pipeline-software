// Shared formatting helpers for the live readouts of the node popups.
import { CompressorUiConstants, SILENCE_TEXT } from '../constants/dspUiConstants.ts';
import { withMinusSign } from './minusSign.ts';

export type Metrics = Record<string, unknown>;

export function nodeCustomMetrics(telem: Record<string, unknown> | null, nodeId: string): Metrics | null {
  if (!telem) return null;
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  const node = map[nodeId];
  return node && node.custom_metrics ? (node.custom_metrics as Metrics) : null;
}

// Null until telemetry exists; a node without metrics gives an empty object.
export function compMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem) return null;
  return nodeCustomMetrics(telem, 'comp') ?? {};
}

export function dbText(value: unknown, suffix: string): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return `-- ${suffix}`;
  return `${value.toFixed(1)} ${suffix}`;
}

export function lufsText(value: unknown): string {
  if (typeof value !== 'number' || !Number.isFinite(value)) return CompressorUiConstants.LUFS_NO_READING_TEXT;
  if (value <= CompressorUiConstants.LUFS_SILENCE_GATE) return SILENCE_TEXT;
  return withMinusSign(`${value.toFixed(1)} LUFS`);
}

// Same rule for the limiter when it reports no custom metrics.
export function limiterMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem) return null;
  return nodeCustomMetrics(telem, 'limiter') ?? {};
}
