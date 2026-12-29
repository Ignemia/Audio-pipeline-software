import type { CfgMethodDoc, CfgNodeKind } from '../types/deck';
import { rankCfg, type CfgEdge } from './cfgRanks';
import { wrapText } from './svgGeometry';

export const CFG_NODE_W = 260;
export const CFG_LINE_H = 14;
/** The room of a box above and below the lines of its text. */
const NODE_PAD_H = 24;
export const CFG_VIEW_H = 560;
/** How much of a step's text is written into its box; its tooltip holds all of it. */
const LABEL_CHARS = 36;
const LABEL_LINES = 3;
const COLUMN_GAP = 40;
/** The room between two rows: only here do arrows run aslant or sideways. */
const ROW_GAP = 48;
const LEFT = 24;
const TOP = 24;
const MIN_W = 680;
const MIN_H = 260;
const RIGHT_ROOM = 40;
const BOTTOM_ROOM = 40;
/** Room beside an arrow that passes a row on its way down. */
const LANE_W = 24;
/** Room at the left for the arrows back to each loop. */
const BACK_LANE_W = 14;
/** How far from a box an arrow back to a loop turns. */
const BACK_TURN = 12;
const EDGE_LABEL_GAP = 6;
const LABEL_DROP = 4;

export interface CfgBox {
  x: number;
  y: number;
  height: number;
  kind: CfgNodeKind;
  /** The whole text of the step, and the lines of it that fit into the box. */
  label: string;
  lines: string[];
}

export interface CfgArrow {
  d: string;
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

/** One place of a row: a box, or the way of the arrows that pass the row to a box below. */
interface Slot {
  id: number;
  isLane: boolean;
  width: number;
  x: number;
  /** Where it would stand straight below what leads into it. */
  wantedX: number;
  /** How many rows follow below it; the longest way stands at the left. */
  depth: number;
}

interface Row {
  slots: Slot[];
  top: number;
  bottom: number;
}

/** The middle of a slot. */
function middleOf(slot: Slot): number {
  return slot.x + slot.width / 2;
}

/** The places of every row: the boxes in it, and one lane per box that arrows pass it for. */
function fillRows(cfg: CfgMethodDoc, forward: CfgEdge[], rowOf: Map<number, number>, depthOf: Map<number, number>): Row[] {
  const rows: Row[] = [];
  /** Adds a place to a row, once. */
  const add = (rowIndex: number, id: number, isLane: boolean): void => {
    while (rows.length <= rowIndex) rows.push({ slots: [], top: 0, bottom: 0 });
    const { slots } = rows[rowIndex]!;
    if (slots.some((slot) => slot.id === id && slot.isLane === isLane)) return;
    const depth = isLane ? -1 : (depthOf.get(id) ?? 0);
    slots.push({ id, isLane, width: isLane ? LANE_W : CFG_NODE_W, x: 0, wantedX: Number.POSITIVE_INFINITY, depth });
  };
  for (const [id] of cfg.nodes) add(rowOf.get(id) ?? 0, id, false);
  for (const { source, target } of forward) {
    for (let row = rowOf.get(source)! + 1; row < rowOf.get(target)!; row += 1) add(row, target, true);
  }
  return rows;
}

/** The place in a row through which an arrow to `target` goes. */
function slotToward(row: Row, rowIndex: number, target: number, rowOf: Map<number, number>): Slot {
  const isLane = rowOf.get(target) !== rowIndex;
  return row.slots.find((slot) => slot.id === target && slot.isLane === isLane)!;
}

/** Sets x of every slot, row by row: below what leads into it, moved right where that is taken. */
function placeSlots(rows: Row[], forward: CfgEdge[], rowOf: Map<number, number>, left: number): void {
  rows.forEach((row, rowIndex) => {
    if (rowIndex > 0) {
      const above = rows[rowIndex - 1]!;
      for (const { source, target } of forward) {
        if (rowOf.get(source)! >= rowIndex || rowOf.get(target)! < rowIndex) continue;
        const isDirect = rowOf.get(source) === rowIndex - 1;
        const from = above.slots.find((slot) => slot.id === (isDirect ? source : target) && slot.isLane !== isDirect)!;
        const slot = slotToward(row, rowIndex, target, rowOf);
        slot.wantedX = Math.min(slot.wantedX, middleOf(from) - slot.width / 2);
      }
    }
    row.slots.sort(
      (first, second) =>
        first.wantedX + first.width / 2 - (second.wantedX + second.width / 2) || second.depth - first.depth || first.id - second.id
    );
    let free = left;
    for (const slot of row.slots) {
      slot.x = Math.max(free, Number.isFinite(slot.wantedX) ? slot.wantedX : left);
      free = slot.x + slot.width + COLUMN_GAP;
    }
  });
}

/** An arrow downwards; it passes each row between through its lane and never crosses a box. */
function arrowDown(edge: CfgEdge, rows: Row[], boxes: Map<number, CfgBox>, rowOf: Map<number, number>): CfgArrow {
  const source = boxes.get(edge.source)!;
  const target = boxes.get(edge.target)!;
  const startX = source.x + CFG_NODE_W / 2;
  const first = rowOf.get(edge.source)!;
  const last = rowOf.get(edge.target)!;
  const turnY = rows[first]!.bottom;
  let d = `M${startX},${source.y + source.height} L${startX},${turnY}`;
  let nextX = target.x + CFG_NODE_W / 2;
  for (let index = first + 1; index < last; index += 1) {
    const row = rows[index]!;
    const x = middleOf(slotToward(row, index, edge.target, rowOf));
    if (index === first + 1) nextX = x;
    d += ` L${x},${row.top} L${x},${row.bottom}`;
  }
  d += ` L${target.x + CFG_NODE_W / 2},${target.y}`;
  const labelX = (startX + nextX) / 2 + EDGE_LABEL_GAP;
  return { d, labelX, labelY: turnY + ROW_GAP / 2 + LABEL_DROP, label: edge.label };
}

/** An arrow back up to a loop: below its box to the left side, up there, and in from above. */
function arrowBack(edge: CfgEdge, laneX: number, rows: Row[], boxes: Map<number, CfgBox>, rowOf: Map<number, number>): CfgArrow {
  const source = boxes.get(edge.source)!;
  const loop = boxes.get(edge.target)!;
  const startX = source.x + CFG_NODE_W / 2;
  const lowY = rows[rowOf.get(edge.source)!]!.bottom + BACK_TURN;
  const highY = loop.y - BACK_TURN;
  const endX = loop.x + CFG_NODE_W / 4;
  const d = `M${startX},${source.y + source.height} L${startX},${lowY} L${laneX},${lowY} L${laneX},${highY} L${endX},${highY} L${endX},${loop.y}`;
  return { d, labelX: startX + EDGE_LABEL_GAP, labelY: lowY, label: edge.label };
}

/** Places the nodes of a control-flow graph in rows from top to bottom and routes its arrows. */
export function layoutCfg(cfg: CfgMethodDoc): CfgPicture {
  const { forward, back, rowOf, depthOf } = rankCfg(cfg);
  const loops = [...new Set(back.map((edge) => edge.target))];
  const rows = fillRows(cfg, forward, rowOf, depthOf);
  placeSlots(rows, forward, rowOf, LEFT + loops.length * BACK_LANE_W);

  const steps = new Map(cfg.nodes.map(([id, kind, label]) => [id, { kind, label }]));
  const nodes = new Map<number, CfgBox>();
  let width = MIN_W;
  let y = TOP;
  for (const row of rows) {
    row.top = y;
    row.bottom = y;
    for (const slot of row.slots) {
      width = Math.max(width, slot.x + slot.width + RIGHT_ROOM);
      const step = steps.get(slot.id);
      if (slot.isLane || !step) continue;
      const lines = wrapText(step.label, LABEL_CHARS, LABEL_LINES);
      const height = NODE_PAD_H + lines.length * CFG_LINE_H;
      nodes.set(slot.id, { x: slot.x, y, height, ...step, lines });
      row.bottom = Math.max(row.bottom, y + height);
    }
    y = row.bottom + ROW_GAP;
  }
  const arrows = [
    ...forward.map((edge) => arrowDown(edge, rows, nodes, rowOf)),
    ...back.map((edge) => arrowBack(edge, LEFT + loops.indexOf(edge.target) * BACK_LANE_W, rows, nodes, rowOf)),
  ];
  return { nodes, arrows, width, height: Math.max(MIN_H, y - ROW_GAP + BOTTOM_ROOM) };
}
