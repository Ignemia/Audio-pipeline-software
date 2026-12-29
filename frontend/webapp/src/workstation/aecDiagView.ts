// What the live card of the echo cancellation shows.
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import { num } from './apiValues.ts';
import { aecMetrics, dbText, isEchoIdle } from './liveTelemetry.ts';
import type { Metrics, TelemetryPacket } from './telemetryPacket.ts';

const NO_READING = '--';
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
function delayText(metrics: Metrics): string {
  const lock = metrics[AecUiConstants.TELEM_DELAY_LOCKED] ? 'LOCKED' : 'SEARCHING';
  return `${num(metrics[AecUiConstants.TELEM_DELAY_MS], 0).toFixed(1)} ms · ${lock}`;
}

/** What the canceller does with the speaker sound; it has nothing to do while there is none. */
function cancellerView(metrics: Metrics): Pick<AecDiagView, 'delay' | 'erle' | 'doubleTalk' | 'doubleTalkClass'> {
  if (isEchoIdle(metrics)) {
    return { delay: 'Idle (no speaker signal)', erle: '-- (Idle)', doubleTalk: 'STANDBY (NO SPEAKER REF)', doubleTalkClass: '' };
  }
  const isProtecting = Boolean(metrics[AecUiConstants.TELEM_DTD_ACTIVE]);
  return {
    delay: delayText(metrics),
    erle: `${num(metrics[AecUiConstants.TELEM_ERLE_DB], 0).toFixed(1)} dB`,
    doubleTalk: isProtecting ? 'VOICE PROTECTED (DOUBLE-TALK)' : 'ADAPTING FILTER',
    doubleTalkClass: isProtecting ? WARNING : ACTIVE,
  };
}

/** The card for this packet; dashes and unlit lamps when the echo cancellation measured nothing. */
export function aecDiagView(telem: TelemetryPacket | null): AecDiagView {
  const metrics = aecMetrics(telem);
  if (!metrics) return UNMEASURED;
  const isLoopActive = Boolean(metrics[AecUiConstants.TELEM_LOOPBACK_ACTIVE]);
  const howlBins = num(metrics[AecUiConstants.TELEM_HOWL_BINS], 0);
  return {
    loop: `${num(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS], -120.0).toFixed(1)} dBFS`,
    loopLed: isLoopActive ? 'LOOP ACTIVE' : 'LOOP IDLE',
    loopClass: isLoopActive ? ACTIVE : '',
    ...cancellerView(metrics),
    howl: howlBins > 0 ? `NOTCHING (${howlBins})` : 'CLEAR',
    howlClass: howlBins > 0 ? WARNING : ACTIVE,
    dereverb: `-${num(metrics[AecUiConstants.TELEM_DEREVERB_DB], 0).toFixed(1)} dB`,
  };
}
