// How each phase of the noise gate shows: the badge of its card and the class of the live card in its dialog.
import type { GateState } from '../types/pipeline';

/** What one phase looks like. */
export interface GateStateLook {
  badge: string;
  liveClass: string;
}

export const GATE_STATE_LOOKS: Record<GateState, GateStateLook> = {
  OPEN: { badge: 'OPEN', liveClass: 'is-open' },
  ATTACK: { badge: 'OPEN', liveClass: 'is-open' },
  HOLD: { badge: 'HOLD', liveClass: 'is-hold' },
  RELEASE: { badge: 'GATED', liveClass: 'is-release' },
  CLOSED: { badge: 'GATED', liveClass: 'is-closed' },
};
