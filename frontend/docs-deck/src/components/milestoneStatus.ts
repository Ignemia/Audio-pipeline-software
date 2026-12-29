import type { PillTone } from '@shared/index';
import type { MilestoneStatus } from '../types/deck';

/** The colour and the wording of each milestone status, in the order of the filter buttons. */
export const MILESTONE_STATUS: Readonly<Record<MilestoneStatus, { tone: PillTone; label: string }>> = {
  done: { tone: 'ok', label: 'Done' },
  in_progress: { tone: 'warn', label: 'Partial / Review' },
  pending: { tone: 'neutral', label: 'Pending' },
};
