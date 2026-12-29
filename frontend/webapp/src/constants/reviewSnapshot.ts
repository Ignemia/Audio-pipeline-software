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
  input: [{ param: 'trim', rowId: 'ra-stat-input-trim', prefix: 'Gain ' }],
  anc_input: [{ param: 'trim', rowId: 'ra-stat-ancin-trim', prefix: 'Trim ' }],
  anc_filter: [{ param: 'depthDb', rowId: 'ra-stat-anc-depth' }],
  gate: [{ param: 'thresh', rowId: 'ra-stat-gate-thresh' }, { param: 'release', rowId: 'ra-stat-gate-rel' }],
  speech_gate: [{ param: 'backend', rowId: 'ra-stat-sgate-backend' }, { param: 'lookaheadMs', rowId: 'ra-stat-sgate-lookahead' }],
  hpf: [{ param: 'cutoff', rowId: 'ra-stat-hpf-cutoff' }, { param: 'slope', rowId: 'ra-stat-hpf-slope' }],
  comp: [{ param: 'thresh', rowId: 'ra-stat-comp-thresh' }, { param: 'makeup', rowId: 'ra-stat-comp-makeup' }],
  limiter: [{ param: 'ceiling', rowId: 'ra-stat-lim-ceil' }, { param: 'release', rowId: 'ra-stat-lim-rel' }],
  output: [{ param: 'gain', rowId: 'ra-stat-out-gain', prefix: 'Gain ' }],
};
