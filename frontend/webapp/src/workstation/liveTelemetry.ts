// Shared readers and formatting helpers for the live readouts of the cards and node popups.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { LevelMeterUiConstants, SILENCE_TEXT } from '../constants/levelMeterUiConstants.ts';
import { GATE_TELEMETRY, IO_TELEMETRY } from '../constants/telemetryKeys.ts';
import { num, numOrNull, record } from './apiValues.ts';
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

/** The ends of the pipeline, which have level meters. */
export type LevelSide = 'input' | 'output';

/** One level of an end: the node's own value, else the packet's, else the floor for none. */
function sideDbfs(telem: Record<string, unknown> | null, side: LevelSide, kind: 'peak' | 'rms'): number {
  const overallDb = num(telem?.[`${side}_${kind}_dbfs`], LevelMeterUiConstants.NO_LEVEL_DBFS);
  return num(record(record(telem?.node_metrics)[side])[`${kind}_dbfs`], overallDb);
}

/** The peak level of the input or output. */
export function peakDbfs(telem: Record<string, unknown> | null, side: LevelSide): number {
  return sideDbfs(telem, side, 'peak');
}

/** The average (RMS) level of the input or output. */
export function rmsDbfs(telem: Record<string, unknown> | null, side: LevelSide): number {
  return sideDbfs(telem, side, 'rms');
}

/** How much of a level bar that starts at `floorDb` a level fills, from 0 to 100. */
export function levelPercent(db: number, floorDb = LevelMeterUiConstants.FLOOR_DBFS): number {
  return clampNumber(((db - floorDb) / -floorDb) * 100, 0, 100);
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

/** The values of a gate that runs. */
type GateMetrics = Metrics & Record<typeof GATE_TELEMETRY.state, string> & Record<typeof GATE_TELEMETRY.inputEnvDbfs, number>;

/** What the gate measured; null when the packet holds nothing from a gate that runs. */
export function gateMetrics(telem: Record<string, unknown> | null): GateMetrics | null {
  if (!telem || isBypassed(telem, 'gate')) return null;
  const metrics = nodeCustomMetrics(telem, 'gate');
  if (typeof metrics?.[GATE_TELEMETRY.state] !== 'string' || numOrNull(metrics[GATE_TELEMETRY.inputEnvDbfs]) === null) return null;
  return metrics as GateMetrics;
}

/** DC offset and headroom of an input or output; dashes when the node reports none. */
export function ioReadings(custom: Metrics): { dc: string; headroom: string } {
  const offset = custom[IO_TELEMETRY.dcOffset];
  const dc = typeof offset === 'number' ? offset.toFixed(6) : '--';
  return { dc, headroom: dbText(custom[IO_TELEMETRY.headroomDb], 'dB') };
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

/** What the echo cancellation measured; null when the packet holds nothing from one that runs. */
export function aecMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem || isBypassed(telem, 'aec')) return null;
  const metrics = nodeCustomMetrics(telem, 'aec');
  return metrics && Object.keys(metrics).length > 0 ? metrics : null;
}

/** Same rule for the limiter when it reports no custom metrics. */
export function limiterMetrics(telem: Record<string, unknown> | null): Metrics | null {
  if (!telem || isBypassed(telem, 'limiter')) return null;
  return nodeCustomMetrics(telem, 'limiter') ?? {};
}
