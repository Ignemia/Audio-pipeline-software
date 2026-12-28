import type { CfgMethodDoc, CfgNodeKind } from '../types/deck';

export const CFG_NODE_W = 200;
export const CFG_NODE_H = 34;
export const CFG_VIEW_H = 560;
/** How much of a step's text fits into its box; the data holds more. */
export const CFG_LABEL_CHARS = 27;
const COLUMN_STEP = 240;
const ROW_STEP = 68;
const LEFT = 40;
const TOP = 24;
const MIN_W = 680;
const MIN_H = 260;
const BOTTOM_ROOM = 80;
const EDGE_LABEL_GAP = 6;

export interface CfgBox {
  x: number;
  y: number;
  kind: CfgNodeKind;
  label: string;
}

export interface CfgArrow {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  labelX: number;
  labelY: number;
  label: string;
}

export interface CfgPicture {
  nodes: Map<number, CfgBox>;
  arrows: CfgArrow[];
  width: number;
  height: number;
}

/** Row of each node: its shortest distance in arrows from the entry node 0. */
function rowsOf(cfg: CfgMethodDoc): Map<number, number> {
  const children = new Map<number, number[]>();
  for (const [sourceId, targetId] of cfg.edges) {
    children.set(sourceId, [...(children.get(sourceId) ?? []), targetId]);
  }
  const rows = new Map<number, number>([[0, 0]]);
  const queue = [0];
  while (queue.length > 0) {
    const parentId = queue.shift()!;
    const parentRow = rows.get(parentId) ?? 0;
    for (const childId of children.get(parentId) ?? []) {
      if (!rows.has(childId)) {
        rows.set(childId, parentRow + 1);
        queue.push(childId);
      }
    }
  }
  return rows;
}

/** An arrow from under one box to the top of another, with its label beside the middle. */
function arrowBetween(source: CfgBox, target: CfgBox, label: string): CfgArrow {
  const x1 = source.x + CFG_NODE_W / 2;
  const y1 = source.y + CFG_NODE_H;
  const x2 = target.x + CFG_NODE_W / 2;
  const y2 = target.y;
  return { x1, y1, x2, y2, labelX: (x1 + x2) / 2 + EDGE_LABEL_GAP, labelY: (y1 + y2) / 2, label };
}

/** Places the nodes of a control-flow graph in rows and measures the drawing. */
export function layoutCfg(cfg: CfgMethodDoc): CfgPicture {
  const rows = rowsOf(cfg);
  const usedColumns = new Map<number, number>();
  const nodes = new Map<number, CfgBox>();
  let width = MIN_W;
  let height = MIN_H;
  for (const [nodeId, kind, label] of cfg.nodes) {
    const row = rows.get(nodeId) ?? 0;
    const column = usedColumns.get(row) ?? 0;
    usedColumns.set(row, column + 1);
    const box = { x: LEFT + column * COLUMN_STEP, y: TOP + row * ROW_STEP, kind, label };
    nodes.set(nodeId, box);
    width = Math.max(width, box.x + COLUMN_STEP);
    height = Math.max(height, box.y + BOTTOM_ROOM);
  }
  const arrows: CfgArrow[] = [];
  for (const [sourceId, targetId, label] of cfg.edges) {
    const source = nodes.get(sourceId);
    const target = nodes.get(targetId);
    if (source && target) arrows.push(arrowBetween(source, target, label));
  }
  return { nodes, arrows, width, height };
}
