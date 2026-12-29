// Shared readers and formatting helpers for the live readouts of the cards and node popups.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { LevelMeterUiConstants, SILENCE_TEXT } from '../constants/levelMeterUiConstants.ts';
import { num } from './apiValues.ts';
import { numberText, withMinusSign } from './minusSign.ts';
import type { Metrics, TelemetryPacket } from './telemetryPacket.ts';

/** The own values of a node in this packet; null without them. */
export function nodeCustomMetrics(telem: TelemetryPacket | null, nodeId: string): Metrics | null {
  return telem?.node_metrics?.[nodeId]?.custom_metrics ?? null;
}

/** The ends of the pipeline, which have level meters. */
export type LevelSide = 'input' | 'output';

/** One level of an end: the node's own value, else the packet's, else the floor for none. */
function sideDbfs(telem: TelemetryPacket | null, side: LevelSide, kind: 'peak' | 'rms'): number {
  const overallDb = num(telem?.[`${side}_${kind}_dbfs`], LevelMeterUiConstants.NO_LEVEL_DBFS);
  return num(telem?.node_metrics?.[side]?.[`${kind}_dbfs`], overallDb);
}

/** The peak level of the input or output. */
export function peakDbfs(telem: TelemetryPacket | null, side: LevelSide): number {
  return sideDbfs(telem, side, 'peak');
}

/** The average (RMS) level of the input or output. */
export function rmsDbfs(telem: TelemetryPacket | null, side: LevelSide): number {
  return sideDbfs(telem, side, 'rms');
}

/** How much of a level bar that starts at `floorDb` a level fills, from 0 to 100. */
export function levelPercent(db: number, floorDb = LevelMeterUiConstants.FLOOR_DBFS): number {
  return clampNumber(((db - floorDb) / -floorDb) * 100, 0, 100);
}

/** DC offset and headroom of an input or output; dashes when the node reports none. */
export function ioTexts(dcOffset: number | null, headroomDb: number | null): { dc: string; headroom: string } {
  const dc = dcOffset === null ? '--' : numberText(dcOffset, { digits: 6 });
  return { dc, headroom: dbText(headroomDb, 'dB') };
}

/** A level with its unit, or dashes without a number. */
export function dbText(value: number | null, suffix: string): string {
  return value === null ? `-- ${suffix}` : numberText(value, { unit: suffix });
}

/** A loudness as text; silence and no reading have their own words. */
export function lufsText(value: number | null): string {
  if (value === null) return CompressorUiConstants.LUFS_NO_READING_TEXT;
  if (value <= CompressorUiConstants.LUFS_SILENCE_GATE) return SILENCE_TEXT;
  return withMinusSign(`${value.toFixed(1)} LUFS`);
}
