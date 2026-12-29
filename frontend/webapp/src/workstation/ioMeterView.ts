// What the live level meter of the input and output dialogs shows.
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants.ts';
import { dbText, ioTexts, levelPercent, nodeCustomMetrics, peakDbfs, rmsDbfs, type LevelSide } from './liveTelemetry.ts';
import { readIo, type IoReading } from './nodeReadings.ts';
import type { TelemetryPacket } from './telemetryPacket.ts';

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
function lampOf(reading: IoReading, peakDb: number): { led: string; ledClass: string } {
  if (reading.isClipping || peakDb >= LevelMeterUiConstants.CLIP_PEAK_DBFS) {
    const { clippedSamples } = reading;
    return { led: clippedSamples > 0 ? `CLIPPING (${clippedSamples})` : 'CLIPPING', ledClass: 'is-clip' };
  }
  return reading.isCapEngaged ? { led: 'CAP ENGAGED', ledClass: 'is-warn' } : { led: 'SAFE', ledClass: 'is-active' };
}

/** The meter for this packet; dashes and an unlit lamp without one. */
export function ioMeterView(telem: TelemetryPacket | null, side: LevelSide): IoMeterView {
  if (!telem) {
    const noLevel = dbText(null, 'dBFS');
    return { peak: noLevel, rms: noLevel, width: '', led: 'NO READING', ledClass: '', ...ioTexts(null, null) };
  }
  const reading = readIo(nodeCustomMetrics(telem, side) ?? {});
  const peakDb = peakDbfs(telem, side);
  return {
    peak: dbText(peakDb, 'dBFS'),
    rms: dbText(rmsDbfs(telem, side), 'dBFS'),
    width: `${levelPercent(peakDb).toFixed(1)}%`,
    ...lampOf(reading, peakDb),
    ...ioTexts(reading.dcOffset, reading.headroomDb),
  };
}
