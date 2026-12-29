// What the live card of the echo cancellation shows.
import { dbText } from './liveTelemetry.ts';
import { numberText } from './minusSign.ts';
import { aecReading, type AecReading } from './nodeReadings.ts';
import type { TelemetryPacket } from './telemetryPacket.ts';

const NO_READING = '--';
/** The level of a speaker sound that is not reported. */
const NO_LOOPBACK_DBFS = -120;
/** The looks of a lamp: working, and warning. */
const ACTIVE = 'is-active';
const WARNING = 'is-warn';

/** The readings as text, and the class of each lamp. */
export interface AecDiagView {
  loop: string;
  loopLed: string;
  loopClass: string;
  delay: string;
  erle: string;
  doubleTalk: string;
  doubleTalkClass: string;
  howl: string;
  howlClass: string;
  dereverb: string;
}

const UNMEASURED: AecDiagView = {
  loop: dbText(null, 'dBFS'), loopLed: 'NO READING', loopClass: '', delay: NO_READING, erle: dbText(null, 'dB'),
  doubleTalk: NO_READING, doubleTalkClass: '', howl: NO_READING, howlClass: '', dereverb: dbText(null, 'dB'),
};

/** The delay the canceller works with. */
function delayText(reading: AecReading): string {
  const lock = reading.isDelayLocked ? 'LOCKED' : 'SEARCHING';
  return `${(reading.delayMs ?? 0).toFixed(1)} ms · ${lock}`;
}

/** What the canceller does with the speaker sound; it has nothing to do while there is none. */
function cancellerView(reading: AecReading): Pick<AecDiagView, 'delay' | 'erle' | 'doubleTalk' | 'doubleTalkClass'> {
  if (reading.isIdle) {
    return { delay: 'Idle (no speaker signal)', erle: '-- (Idle)', doubleTalk: 'STANDBY (NO SPEAKER REF)', doubleTalkClass: '' };
  }
  const isProtecting = reading.isDoubleTalk;
  return {
    delay: delayText(reading),
    erle: numberText(reading.erleDb ?? 0, { unit: 'dB' }),
    doubleTalk: isProtecting ? 'VOICE PROTECTED (DOUBLE-TALK)' : 'ADAPTING FILTER',
    doubleTalkClass: isProtecting ? WARNING : ACTIVE,
  };
}

/** The card for this packet; dashes and unlit lamps when the echo cancellation measured nothing. */
export function aecDiagView(telem: TelemetryPacket | null): AecDiagView {
  const reading = aecReading(telem);
  if (!reading) return UNMEASURED;
  const { isLoopbackActive, howlBins } = reading;
  return {
    loop: numberText(reading.loopbackDbfs ?? NO_LOOPBACK_DBFS, { unit: 'dBFS' }),
    loopLed: isLoopbackActive ? 'LOOP ACTIVE' : 'LOOP IDLE',
    loopClass: isLoopbackActive ? ACTIVE : '',
    ...cancellerView(reading),
    howl: howlBins > 0 ? `NOTCHING (${howlBins})` : 'CLEAR',
    howlClass: howlBins > 0 ? WARNING : ACTIVE,
    dereverb: numberText(-(reading.dereverbDb ?? 0), { unit: 'dB' }),
  };
}
