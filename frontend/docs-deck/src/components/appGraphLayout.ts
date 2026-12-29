import { groupBy, range, sortBy } from 'lodash-es';
import type { ClassEdgeKind, DecodedClass, DecodedEdge, ModuleEntry } from '../types/deck';
import type { Rect } from '../types/rect';
import {
  boundsOf,
  innerLinkPath,
  isHiddenModule,
  sortColumn,
  type ClassBox,
  type ColumnLabel,
  type ModuleBox,
} from './moduleCanvasLayout';
import { truncate, wrapText } from './svgGeometry';

const CLASS_W = 180;
const CLASS_H = 24;
const CLASS_GAP = 8;
const CLASS_NAME_CHARS = 25;
const MODULE_PAD = 12;
const MODULE_HEAD = 38;
const MODULE_GAP = 20;
const CLOSED_H = 58;
/** The width of a column whose modules are all closed. */
const CLOSED_W = 300;
const COLUMN_GAP = 90;
/** A column of the graph gets wider before it gets higher than this. */
const COLUMN_MAX_H = 2700;
const MIN_CLASSES_PER_ROW = 2;
const LABEL_LINE_H = 48;
const LABEL_LINES = 3;
/** The width of one letter of a column's name (.ra-appgraph .ra-modcanvas__col-label). */
const LABEL_CHAR_W = 28;

/** A relation as it is drawn: a closed module stands for all of its classes. */
export interface AppLink {
  /** The id of a class, or the name of a closed module. */
  from: string;
  to: string;
  fromModule: string;
  toModule: string;
  kind: ClassEdgeKind;
  d: string;
}

export interface AppGraph {
  boxes: ModuleBox[];
  links: AppLink[];
  labels: ColumnLabel[];
  bounds: Rect;
  /** The place of every open class and every closed module. */
  places: Map<string, Rect>;
}

interface Place extends Rect {
  id: string;
  module: string;
}

/** The width of a module with this many classes in a row. */
function moduleWidth(perRow: number): number {
  return MODULE_PAD * 2 + perRow * CLASS_W + (perRow - 1) * CLASS_GAP;
}

/** The height of a module, closed or with its classes in rows. */
function moduleHeight(mod: ModuleEntry, perRow: number, isOpen: boolean): number {
  if (!isOpen) return CLOSED_H;
  const rows = Math.ceil(mod.class_ids.length / perRow);
  return MODULE_HEAD + rows * (CLASS_H + CLASS_GAP) - CLASS_GAP + MODULE_PAD;
}

/** How many classes stand in a row, so that the modules below each other stay low enough. */
function classesPerRow(list: ModuleEntry[], expanded: ReadonlySet<string>): number {
  const most = Math.max(MIN_CLASSES_PER_ROW, ...list.map((mod) => mod.class_ids.length));
  const fits = range(MIN_CLASSES_PER_ROW, most).find((perRow) => {
    const heights = list.map((mod) => moduleHeight(mod, perRow, expanded.has(mod.module)) + MODULE_GAP);
    return heights.reduce((sum, height) => sum + height, 0) <= COLUMN_MAX_H;
  });
  return fits ?? most;
}

/** The classes of an open module by name, row by row. */
function placeClasses(classes: DecodedClass[], perRow: number, moduleX: number, moduleY: number): ClassBox[] {
  return sortBy(classes, 'name').map((cls, i) => ({
    cls,
    title: truncate(cls.name, CLASS_NAME_CHARS),
    methods: [],
    more: 0,
    x: moduleX + MODULE_PAD + (i % perRow) * (CLASS_W + CLASS_GAP),
    y: moduleY + MODULE_HEAD + Math.floor(i / perRow) * (CLASS_H + CLASS_GAP),
    width: CLASS_W,
    height: CLASS_H,
  }));
}

/** The name of a column above it, in lines that end before the next column. */
function placeLabel(label: string, x: number, width: number): ColumnLabel[] {
  const lines = wrapText(label, Math.floor((width + COLUMN_GAP) / LABEL_CHAR_W), LABEL_LINES);
  return lines.map((line, i) => ({ label: line, x, y: (i - lines.length) * LABEL_LINE_H }));
}

/** Every relation between two different places, once per direction; "inherits" stands for "uses" too. */
function linkPlaces(edges: DecodedEdge[], placeOf: Map<string, Place>): AppLink[] {
  const byPair = new Map<string, AppLink>();
  for (const { srcId, dstId, kind } of edges) {
    const source = placeOf.get(srcId);
    const target = placeOf.get(dstId);
    if (!source || !target || source.id === target.id) continue;
    const pair = `${source.id}>${target.id}`;
    const known = byPair.get(pair);
    if (known) {
      if (kind === 'inherits') known.kind = kind;
      continue;
    }
    const ends = { from: source.id, to: target.id, fromModule: source.module, toModule: target.module };
    byPair.set(pair, { ...ends, kind, d: innerLinkPath(source, target) });
  }
  return [...byPair.values()];
}

/**
 * The whole application: the modules in the columns of the module map, the classes inside the open
 * ones, and every relation between classes. The columns are kept low, so that all of it fits a screen.
 */
export function buildAppGraph(
  columns: string[],
  modules: ModuleEntry[],
  classes: DecodedClass[],
  edges: DecodedEdge[],
  expanded: ReadonlySet<string>
): AppGraph {
  const byModule = groupBy(classes, 'module');
  // a package without a column of its own stands in the first one, as in the module map
  const byColumn = groupBy(modules.filter((mod) => !isHiddenModule(mod)), (mod) => Math.max(0, mod.column));
  const boxes: ModuleBox[] = [];
  const labels: ColumnLabel[] = [];
  const placeOf = new Map<string, Place>();
  let x = 0;
  columns.forEach((label, col) => {
    const list = sortColumn(byColumn[col] ?? []);
    if (list.length === 0) return;
    const perRow = classesPerRow(list, expanded);
    const width = list.some((mod) => expanded.has(mod.module)) ? moduleWidth(perRow) : CLOSED_W;
    let y = 0;
    for (const mod of list) {
      const isOpen = expanded.has(mod.module);
      const own = byModule[mod.module] ?? [];
      const height = moduleHeight(mod, perRow, isOpen);
      const placed = isOpen ? placeClasses(own, perRow, x, y) : [];
      boxes.push({ mod, col, expanded: isOpen, x, y, width, height, classes: placed, innerLinks: [] });
      for (const { cls, ...rect } of placed) {
        placeOf.set(cls.id, { id: cls.id, module: mod.module, x: rect.x, y: rect.y, width: rect.width, height: rect.height });
      }
      if (!isOpen) for (const cls of own) placeOf.set(cls.id, { id: mod.module, module: mod.module, x, y, width, height });
      y += height + MODULE_GAP;
    }
    labels.push(...placeLabel(label, x, width));
    x += width + COLUMN_GAP;
  });
  const labelRects = labels.map((line) => ({ x: line.x, y: line.y - LABEL_LINE_H, width: 1, height: LABEL_LINE_H }));
  const places = new Map([...placeOf.values()].map((place) => [place.id, place]));
  return { boxes, links: linkPlaces(edges, placeOf), labels, bounds: boundsOf([...boxes, ...labelRects]), places };
}
