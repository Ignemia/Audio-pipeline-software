// What the live level meter of the input and output dialogs shows.
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants.ts';
import { IO_TELEMETRY } from '../constants/telemetryKeys.ts';
import { dbText, ioReadings, levelPercent, nodeCustomMetrics, peakDbfs, rmsDbfs, type LevelSide } from './liveTelemetry.ts';
import type { Metrics, TelemetryPacket } from './telemetryPacket.ts';

/** The readings of the meter as text, and the look of its lamp. */
export interface IoMeterView {
  peak: string;
  rms: string;
  width: string;
  led: string;
  ledClass: string;
  dc: string;
  headroom: string;
}

/** The lamp for these readings: clipping first, then the volume cap. */
function lampOf(custom: Metrics, peakDb: number): { led: string; ledClass: string } {
  if (custom[IO_TELEMETRY.isClipping] || peakDb >= LevelMeterUiConstants.CLIP_PEAK_DBFS) {
    const clipped = Number(custom[IO_TELEMETRY.clippedSamples] || 0);
    return { led: clipped > 0 ? `CLIPPING (${clipped})` : 'CLIPPING', ledClass: 'is-clip' };
  }
  return custom[IO_TELEMETRY.isCapEngaged] ? { led: 'CAP ENGAGED', ledClass: 'is-warn' } : { led: 'SAFE', ledClass: 'is-active' };
}

/** The meter for this packet; dashes and an unlit lamp without one. */
export function ioMeterView(telem: TelemetryPacket | null, side: LevelSide): IoMeterView {
  if (!telem) {
    const noLevel = dbText(null, 'dBFS');
    return { peak: noLevel, rms: noLevel, width: '', led: 'NO READING', ledClass: '', ...ioReadings({}) };
  }
  const custom = nodeCustomMetrics(telem, side) ?? {};
  const peakDb = peakDbfs(telem, side);
  return {
    peak: dbText(peakDb, 'dBFS'),
    rms: dbText(rmsDbfs(telem, side), 'dBFS'),
    width: `${levelPercent(peakDb).toFixed(1)}%`,
    ...lampOf(custom, peakDb),
    ...ioReadings(custom),
  };
}
