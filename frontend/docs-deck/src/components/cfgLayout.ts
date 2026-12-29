import type { CfgMethodDoc, CfgNodeKind } from '../types/deck';
import { wrapText } from './svgGeometry';

export const CFG_NODE_W = 260;
export const CFG_LINE_H = 14;
/** The room of a box above and below the lines of its text. */
const NODE_PAD_H = 24;
export const CFG_VIEW_H = 560;
/** How much of a step's text is written into its box; its tooltip holds all of it. */
const LABEL_CHARS = 36;
const LABEL_LINES = 3;
const COLUMN_STEP = 300;
const ROW_STEP = 110;
const LEFT = 40;
const TOP = 24;
const MIN_W = 680;
const MIN_H = 260;
const BOTTOM_ROOM = 80;
const EDGE_LABEL_GAP = 6;

export interface CfgBox {
  x: number;
  y: number;
  h: number;
  kind: CfgNodeKind;
  /** The whole text of the step, and the lines of it that fit into the box. */
  label: string;
  lines: string[];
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
  const y1 = source.y + source.h;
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
    const lines = wrapText(label, LABEL_CHARS, LABEL_LINES);
    const h = NODE_PAD_H + lines.length * CFG_LINE_H;
    const box = { x: LEFT + column * COLUMN_STEP, y: TOP + row * ROW_STEP, h, kind, label, lines };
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
