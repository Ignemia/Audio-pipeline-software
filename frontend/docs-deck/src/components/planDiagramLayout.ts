import type { PlanClass, PlanRelation, PlanRelationKind } from '../types/plan';
import type { Rect } from './svgGeometry';

export const PLAN_LAYER_ORDER: readonly string[] = [
  'dsp_core',
  'dsp_math',
  'dsp_output_controls',
  'dsp_nodes',
  'dsp_graph',
  'config',
  'api',
  'webapp',
  'tools',
  'tests',
];

const COL_WIDTH = 250;
const COL_GAP = 90;
const PAD = 24;
const HEADER_H = 40;
const LINE_H = 15;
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
function layerIndex(layer: string): number {
  const idx = PLAN_LAYER_ORDER.indexOf(layer);
  return idx >= 0 ? idx : PLAN_LAYER_ORDER.length;
}

/** Places the planned classes in one column per layer and routes their relations. */
export function layoutPlanDiagram(classes: PlanClass[], relations: PlanRelation[]): PlanDiagram {
  const layers = [...new Set(classes.map((cls) => cls.layer))].sort(
    (left, right) => layerIndex(left) - layerIndex(right)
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
      const h = HEADER_H + lines.length * LINE_H + BOX_FOOT;
      boxes.set(cls.name, { cls, x: col.x, y, w: COL_WIDTH, h, lines });
      y += h + ROW_GAP;
    }
    height = Math.max(height, y);
  }
  const edges: PlanEdgePath[] = [];
  relations.forEach((rel, i) => {
    const sourceBox = boxes.get(rel.src);
    const targetBox = boxes.get(rel.dst);
    if (!sourceBox || !targetBox) return;
    const lane = (i % LANES) * LANE_STEP;
    const sourceY = sourceBox.y + sourceBox.h / 2;
    const targetY = targetBox.y + targetBox.h / 2;
    let path: string;
    let labelX: number;
    if (targetBox.x > sourceBox.x) {
      const startX = sourceBox.x + sourceBox.w;
      const bendX = startX + COL_GAP / 2 - BEND_INSET + lane;
      path = `M${startX},${sourceY} H${bendX} V${targetY} H${targetBox.x}`;
      labelX = bendX + LABEL_GAP;
    } else if (targetBox.x < sourceBox.x) {
      const startX = sourceBox.x;
      const bendX = startX - COL_GAP / 2 + BEND_INSET - lane;
      path = `M${startX},${sourceY} H${bendX} V${targetY} H${targetBox.x + targetBox.w}`;
      labelX = bendX + LABEL_GAP;
    } else {
      const startX = sourceBox.x + sourceBox.w;
      const bendX = startX + SAME_COL_BEND + lane;
      path = `M${startX},${sourceY} H${bendX} V${targetY} H${targetBox.x + targetBox.w}`;
      labelX = bendX + LABEL_GAP;
    }
    edges.push({ rel, d: path, labelX, labelY: (sourceY + targetY) / 2, kind: rel.kind });
  });
  const width = PAD * 2 + columns.length * COL_WIDTH + Math.max(0, columns.length - 1) * COL_GAP + SIDE_ROOM;
  return { boxes: [...boxes.values()], edges, columns, width, height: height + PAD };
}
