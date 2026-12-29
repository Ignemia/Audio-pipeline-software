// What is monitored until the user picks something else.
import type { AuditionState } from '../types/pipeline';

export const MASTER_AUDITION_LABEL = 'Master Output';
export const MASTER_AUDITION: Readonly<AuditionState> = { mode: 'output', selected_node_ids: ['output'] };
