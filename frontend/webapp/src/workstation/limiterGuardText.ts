// What the badge of the limiter's Basic view says.
import { numberText } from './minusSign.ts';

/** What the view knows about the limiter now. */
export interface LimiterGuardState {
  isBypassed: boolean;
  isMeasured: boolean;
  isLimiting: boolean;
  gainReductionDb: number;
}

/** The words of the badge: only a measured level is called below the ceiling, and only a shown reduction "blocked". */
export function limiterGuardText(state: LimiterGuardState): string {
  if (state.isBypassed) return 'Limiter is off';
  if (!state.isMeasured) return 'No reading';
  if (!state.isLimiting) return 'Below the ceiling';
  if (Number(state.gainReductionDb.toFixed(1)) === 0) return 'At the ceiling'; // nothing to name
  return `Scream Blocked (${numberText(-state.gainReductionDb, { unit: 'dB' })})`;
}
