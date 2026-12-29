// The meter lane of the limiter card.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';

/** A level as a place on the meter lane, held inside its ends. */
export function dbToMeterPct(db: number): number {
  const span = LimiterUiConstants.METER_MAX_DB - LimiterUiConstants.METER_MIN_DB;
  const raw = ((db - LimiterUiConstants.METER_MIN_DB) / span) * 100.0;
  return clampNumber(raw, LimiterUiConstants.METER_MIN_PCT, LimiterUiConstants.METER_MAX_PCT);
}
