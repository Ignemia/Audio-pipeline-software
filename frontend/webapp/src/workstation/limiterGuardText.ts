// What the badge of the limiter's Basic view says.
import { numberText } from './minusSign.ts';

/** What the view knows about the limiter now. */
export interface LimiterGuardState {
  isBypassed: boolean;
  isMeasured: boolean;
  isLimiting: boolean;
  gainReductionDb: number;
}

/** The words of the badge: only a measured level is called below the ceiling. */
export function limiterGuardText(state: LimiterGuardState): string {
  if (state.isBypassed) return 'Limiter is off';
  if (!state.isMeasured) return 'No reading';
  return state.isLimiting ? `Scream Blocked (${numberText(-state.gainReductionDb, { unit: 'dB' })})` : 'Below the ceiling';
}
