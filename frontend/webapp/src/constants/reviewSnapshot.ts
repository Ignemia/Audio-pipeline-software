// What the settings card of a node in Compare says.
import type { NodeId } from '../types/pipeline.ts';

export const NOT_ACTIVE_TEXT = 'Not active';
export const DEFAULT_SNAPSHOT_TEXT = 'Default passthrough';
export const SNAPSHOT_SEPARATOR = ' · ';

/** One value of a node's graph card: the saved parameter it needs, the id of its card row and a word before it. */
export interface SnapshotCardRow {
  param: string;
  rowId: string;
  prefix?: string;
}

// The nodes whose two main values the graph card already words.
export const SNAPSHOT_CARD_ROWS: Partial<Record<NodeId, SnapshotCardRow[]>> = {
  input: [{ param: 'trim', rowId: 'stat-input-trim', prefix: 'Gain ' }],
  anc_input: [{ param: 'trim', rowId: 'stat-ancin-trim', prefix: 'Trim ' }],
  anc_filter: [{ param: 'depthDb', rowId: 'stat-anc-depth' }],
  gate: [{ param: 'thresh', rowId: 'stat-gate-thresh' }, { param: 'release', rowId: 'stat-gate-rel' }],
  speech_gate: [{ param: 'backend', rowId: 'stat-sgate-backend' }, { param: 'lookaheadMs', rowId: 'stat-sgate-lookahead' }],
  hpf: [{ param: 'cutoff', rowId: 'stat-hpf-cutoff' }, { param: 'slope', rowId: 'stat-hpf-slope' }],
  comp: [{ param: 'thresh', rowId: 'stat-comp-thresh' }, { param: 'makeup', rowId: 'stat-comp-makeup' }],
  limiter: [{ param: 'ceiling', rowId: 'stat-lim-ceil' }, { param: 'release', rowId: 'stat-lim-rel' }],
  output: [{ param: 'gain', rowId: 'stat-out-gain', prefix: 'Gain ' }],
};
