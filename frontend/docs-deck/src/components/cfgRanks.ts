import type { CfgMethodDoc } from '../types/deck';

export interface CfgEdge {
  source: number;
  target: number;
  label: string;
}

export interface CfgRanks {
  /** The arrows to a later step, and those back to a loop. */
  forward: CfgEdge[];
  back: CfgEdge[];
  /** Row of each step: its longest way from the start, so that it stands below all before it. */
  rowOf: Map<number, number>;
  /** The longest way from each step to an end or back to a loop. */
  depthOf: Map<number, number>;
}

/**
 * The order of the steps from top to bottom. The steps are numbered in the order of the code, so
 * only an arrow back to a loop leads to the same or a smaller number.
 */
export function rankCfg(cfg: CfgMethodDoc): CfgRanks {
  const known = new Set(cfg.nodes.map(([id]) => id));
  const edges = cfg.edges
    .filter(([source, target]) => known.has(source) && known.has(target))
    .map(([source, target, label]) => ({ source, target, label }));
  const forward = edges
    .filter((edge) => edge.target > edge.source)
    .sort((first, second) => first.source - second.source || first.target - second.target);
  const rowOf = new Map(cfg.nodes.map(([id]) => [id, 0]));
  for (const { source, target } of forward) {
    rowOf.set(target, Math.max(rowOf.get(target)!, rowOf.get(source)! + 1));
  }
  const back = edges.filter((edge) => edge.target <= edge.source);
  const depthOf = new Map(cfg.nodes.map(([id]) => [id, 0]));
  for (const { source } of back) depthOf.set(source, 1);
  for (const { source, target } of [...forward].reverse()) {
    depthOf.set(source, Math.max(depthOf.get(source)!, depthOf.get(target)! + 1));
  }
  return { forward, back, rowOf, depthOf };
}
