import type { PlanClass, PlanRelation, PlanRelationKind } from '../types/plan';
import type { Rect } from '../types/rect';

const COL_WIDTH = 250;
const COL_GAP = 90;
const PAD = 24;
const HEADER_H = 40;
/** The height of one line in a class box. */
export const LINE_H = 15;
const MAX_LINES = 4;
const ROW_GAP = 16;
const LANE_STEP = 6;
const LANES = 8;
const BOX_FOOT = 8;
const COL_LABEL_ROOM = 26;
const BEND_INSET = 20;
const SAME_COL_BEND = 18;
const LABEL_GAP = 4;
const SIDE_ROOM = 40;
/** How close a line between two columns may pass a box, and how far parallel ones are apart. */
const CHANNEL_CLEARANCE = 4;
const CHANNEL_SPREAD = 3;
export const PLAN_VIEW_MAX_H = 560;
const CHANGE_RANK: Record<string, number> = { new: 0, edit: 1, existing: 2 };

export interface PlanBox extends Rect {
  cls: PlanClass;
  lines: string[];
}

export interface PlanEdgePath {
  rel: PlanRelation;
  d: string;
  labelX: number;
  labelY: number;
  kind: PlanRelationKind;
}

export interface PlanColumn {
  layer: string;
  x: number;
}

export interface PlanDiagram {
  boxes: PlanBox[];
  edges: PlanEdgePath[];
  columns: PlanColumn[];
  width: number;
  height: number;
}

/** The first methods of a planned class, or its attributes when it has none. */
function boxLines(cls: PlanClass): string[] {
  const names = cls.methods.map((method) => `${method.name}()`);
  const source = names.length > 0 ? names : cls.attributes.map((attribute) => attribute.split(':')[0] ?? attribute);
  const shown = source.slice(0, MAX_LINES);
  if (source.length > MAX_LINES) shown.push(`+${source.length - MAX_LINES} more`);
  return shown;
}

/** The place of a layer from left to right; unknown layers come last. */
function layerIndex(layer: string, order: readonly string[]): number {
  const idx = order.indexOf(layer);
  return idx >= 0 ? idx : order.length;
}

/** The height nearest to `wanted` at which a line crosses these boxes without touching one. */
function freeHeightNear(crossed: PlanBox[], wanted: number): number {
  /** True when a line at this height stays clear of every crossed box. */
  const isFree = (height: number): boolean =>
    crossed.every((box) => height < box.y - CHANNEL_CLEARANCE || height > box.y + box.height + CHANNEL_CLEARANCE);
  const beside = crossed.flatMap((box) => [box.y - ROW_GAP / 2, box.y + box.height + ROW_GAP / 2]);
  const free = [wanted, ...beside].filter(isFree);
  return free.sort((left, right) => Math.abs(left - wanted) - Math.abs(right - wanted))[0] ?? wanted;
}

/**
 * The path of one relation: out of the source, up or down in the gap between columns, into the
 * target. Across further columns it runs through a gap between their boxes.
 */
function routeRelation(rel: PlanRelation, index: number, boxes: ReadonlyMap<string, PlanBox>): PlanEdgePath | null {
  const sourceBox = boxes.get(rel.src);
  const targetBox = boxes.get(rel.dst);
  if (!sourceBox || !targetBox) return null;
  const lane = (index % LANES) * LANE_STEP;
  const sourceY = sourceBox.y + sourceBox.height / 2;
  const targetY = targetBox.y + targetBox.height / 2;
  const side = Math.sign(targetBox.x - sourceBox.x);
  const startX = sourceBox.x + (side < 0 ? 0 : sourceBox.width);
  const endX = targetBox.x + (side > 0 ? 0 : targetBox.width);
  const bend = side === 0 ? SAME_COL_BEND + lane : side * (COL_GAP / 2 - BEND_INSET + lane);
  const bendX = startX + bend;
  let path = `M${startX},${sourceY} H${bendX}`;
  let turnY = targetY;
  if (Math.abs(targetBox.x - sourceBox.x) > COL_WIDTH + COL_GAP) {
    const low = Math.min(sourceBox.x, targetBox.x);
    const high = Math.max(sourceBox.x, targetBox.x);
    const crossed = [...boxes.values()].filter((box) => box.x > low && box.x < high);
    turnY = freeHeightNear(crossed, targetY) + ((index % 3) - 1) * CHANNEL_SPREAD;
    path += ` V${turnY} H${endX - bend}`;
  }
  path += ` V${targetY} H${endX}`;
  return { rel, d: path, labelX: bendX + LABEL_GAP, labelY: (sourceY + turnY) / 2, kind: rel.kind };
}

/** Places the planned classes in one column per layer and routes their relations. */
export function layoutPlanDiagram(
  classes: PlanClass[],
  relations: PlanRelation[],
  layerOrder: readonly string[]
): PlanDiagram {
  const layers = [...new Set(classes.map((cls) => cls.layer))].sort(
    (left, right) => layerIndex(left, layerOrder) - layerIndex(right, layerOrder)
  );
  const columns: PlanColumn[] = layers.map((layer, i) => ({ layer, x: PAD + i * (COL_WIDTH + COL_GAP) }));
  const boxes = new Map<string, PlanBox>();
  let height = 0;
  for (const col of columns) {
    const members = classes
      .filter((cls) => cls.layer === col.layer)
      .sort(
        (left, right) =>
          (CHANGE_RANK[left.change] ?? 3) - (CHANGE_RANK[right.change] ?? 3) ||
          left.name.localeCompare(right.name)
      );
    let y = PAD + COL_LABEL_ROOM;
    for (const cls of members) {
      const lines = boxLines(cls);
      const boxHeight = HEADER_H + lines.length * LINE_H + BOX_FOOT;
      boxes.set(cls.name, { cls, x: col.x, y, width: COL_WIDTH, height: boxHeight, lines });
      y += boxHeight + ROW_GAP;
    }
    height = Math.max(height, y);
  }
  const edges = relations
    .map((rel, index) => routeRelation(rel, index, boxes))
    .filter((edge): edge is PlanEdgePath => Boolean(edge));
  const width = PAD * 2 + columns.length * COL_WIDTH + Math.max(0, columns.length - 1) * COL_GAP + SIDE_ROOM;
  return { boxes: [...boxes.values()], edges, columns, width, height: height + PAD };
}
