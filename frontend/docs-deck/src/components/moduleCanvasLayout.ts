import type { ClassEdgeKind, DecodedClass, DecodedEdge, ModuleEntry } from '../types/deck';
import type { Rect } from '../types/rect';
import { truncate } from './svgGeometry';

const DSP_NODES_PREFIX = 'src.dsp_nodes';
const MOD_W = 240;
const MOD_H = 58;
const MOD_ANCHOR_Y = MOD_H / 2;
const COL_GAP = 150;
const ROW_GAP = 18;
const TOP = 70;
const CLASS_W = 220;
const CLASS_GAP = 16;
const CLASS_HEAD = 28;
/** The height of one method line in a class box. */
export const METHOD_LINE = 14;
const MAX_METHODS = 6;
const EXP_PAD = 16;
const EXP_HEAD = 46;
const MAX_GRID_COLS = 5;
const GROUP_PAD = 16;

/** What the two maps say about their colours, in the same words. */
export const MAP_COLOUR_LEGEND =
  'Grey line = uses, green line = builds on (inherits) · orange = what it uses, blue = what uses it';

/** Room around a module that the view is moved to, and the largest zoom there. */
export const FOCUS_MARGIN_X = 160;
export const FOCUS_MARGIN_Y = 60;
export const FOCUS_PAD = 30;
export const FOCUS_MAX_ZOOM = 1;

export interface ClassBox extends Rect {
  cls: DecodedClass;
  title: string;
  methods: string[];
  more: number;
}

export interface InnerLink {
  key: string;
  d: string;
  kind: ClassEdgeKind;
}

export interface ModuleBox extends Rect {
  mod: ModuleEntry;
  col: number;
  expanded: boolean;
  classes: ClassBox[];
  innerLinks: InnerLink[];
}

/** An import: `from` uses `to`, and the arrow points at `to`. */
export interface ModuleLink {
  key: string;
  from: string;
  to: string;
  d: string;
}

export interface ColumnLabel {
  label: string;
  x: number;
  y: number;
}

export interface CanvasLayout {
  boxes: ModuleBox[];
  links: ModuleLink[];
  labels: ColumnLabel[];
  group: Rect | null;
  bounds: Rect;
}

/** True when the text is the whole name of one of the modules, as a choice from a list is. */
export function isModuleName(modules: ModuleEntry[], text: string): boolean {
  return modules.some((mod) => mod.module === text);
}

/** Package modules with no classes and functions only re-export; they are folded into their dependencies. */
export function isHiddenModule(mod: ModuleEntry): boolean {
  return mod.class_ids.length === 0 && mod.module !== 'main';
}

/** What a module holds, in words; some hold only functions. */
export function contentWords(mod: ModuleEntry): string {
  if (mod.class_count === 0) return 'functions';
  return `${mod.class_count} ${mod.class_count === 1 ? 'class' : 'classes'}`;
}

/** Adds the visible imports of a module to `out`, going on through hidden ones. */
function collectDeps(name: string, byName: Map<string, ModuleEntry>, out: Set<string>, seen: Set<string>): void {
  const mod = byName.get(name);
  if (!mod || seen.has(name)) return;
  seen.add(name);
  for (const dep of mod.inputs) {
    const depMod = byName.get(dep);
    if (!depMod) continue;
    if (isHiddenModule(depMod)) collectDeps(dep, byName, out, seen);
    else out.add(dep);
  }
}

/** Visible modules a module imports, looking through re-exporting package modules. */
export function resolveDeps(name: string, byName: Map<string, ModuleEntry>): string[] {
  const out = new Set<string>();
  collectDeps(name, byName, out, new Set<string>());
  out.delete(name);
  return [...out];
}

/** Where the line from the middle of a box towards a point leaves the box. */
function clipToRect(
  centerX: number,
  centerY: number,
  towardX: number,
  towardY: number,
  box: Rect
): [number, number] {
  const deltaX = towardX - centerX;
  const deltaY = towardY - centerY;
  if (deltaX === 0 && deltaY === 0) return [centerX, centerY];
  const scaleX = deltaX !== 0 ? box.width / 2 / Math.abs(deltaX) : Number.POSITIVE_INFINITY;
  const scaleY = deltaY !== 0 ? box.height / 2 / Math.abs(deltaY) : Number.POSITIVE_INFINITY;
  const scale = Math.min(scaleX, scaleY, 1);
  return [centerX + deltaX * scale, centerY + deltaY * scale];
}

/** A straight line from edge to edge between two class boxes. */
export function innerLinkPath(sourceBox: Rect, targetBox: Rect): string {
  const sourceX = sourceBox.x + sourceBox.width / 2;
  const sourceY = sourceBox.y + sourceBox.height / 2;
  const targetX = targetBox.x + targetBox.width / 2;
  const targetY = targetBox.y + targetBox.height / 2;
  const [x1, y1] = clipToRect(sourceX, sourceY, targetX, targetY, sourceBox);
  const [x2, y2] = clipToRect(targetX, targetY, sourceX, sourceY, targetBox);
  return `M ${x1} ${y1} L ${x2} ${y2}`;
}

interface ExpandedContent {
  width: number;
  height: number;
  classes: ClassBox[];
}

/** Lays out a module's classes in a grid, relative to the module origin. */
function layoutClassGrid(mod: ModuleEntry, byId: Map<string, DecodedClass>): ExpandedContent {
  const list = mod.class_ids
    .map((id) => byId.get(id))
    .filter((cls): cls is DecodedClass => Boolean(cls))
    .sort((left, right) => left.name.localeCompare(right.name));
  const cols = Math.min(MAX_GRID_COLS, Math.max(1, Math.ceil(Math.sqrt(list.length))));
  const sized = list.map((cls) => {
    const methods = cls.methods.slice(0, MAX_METHODS).map((method) => truncate(`${method.name}()`, 30));
    const more = Math.max(0, cls.methods.length - MAX_METHODS);
    const lines = methods.length + (more > 0 ? 1 : 0);
    return { cls, methods, more, height: CLASS_HEAD + lines * METHOD_LINE + 10 };
  });
  const classes: ClassBox[] = [];
  let rowY = EXP_HEAD;
  for (let start = 0; start < sized.length; start += cols) {
    const row = sized.slice(start, start + cols);
    const rowH = Math.max(...row.map((entry) => entry.height));
    row.forEach((entry, i) => {
      classes.push({
        cls: entry.cls,
        title: truncate(entry.cls.name, 28),
        methods: entry.methods,
        more: entry.more,
        x: EXP_PAD + i * (CLASS_W + CLASS_GAP),
        y: rowY,
        width: CLASS_W,
        height: rowH,
      });
    });
    rowY += rowH + CLASS_GAP;
  }
  const usedCols = Math.min(cols, Math.max(1, list.length));
  const width = Math.max(MOD_W, EXP_PAD * 2 + usedCols * CLASS_W + (usedCols - 1) * CLASS_GAP);
  const height = list.length > 0 ? rowY - CLASS_GAP + EXP_PAD : EXP_HEAD + EXP_PAD;
  return { width, height, classes };
}

/** The relations between the classes inside one open module, each drawn once. */
function buildInnerLinks(box: ModuleBox, edges: DecodedEdge[]): InnerLink[] {
  const byClass = new Map(box.classes.map((classBox) => [classBox.cls.id, classBox]));
  const links: InnerLink[] = [];
  const seen = new Set<string>();
  for (const edge of edges) {
    const source = byClass.get(edge.srcId);
    const target = byClass.get(edge.dstId);
    const key = `${edge.srcId}-${edge.dstId}-${edge.kind}`;
    if (!source || !target || source === target || seen.has(key)) continue;
    seen.add(key);
    links.push({ key, d: innerLinkPath(source, target), kind: edge.kind });
  }
  return links;
}

/** A curve between two module boxes; it bulges aside within one column. */
function moduleLinkPath(sourceBox: ModuleBox, targetBox: ModuleBox): string {
  const y1 = sourceBox.y + Math.min(sourceBox.height / 2, MOD_ANCHOR_Y);
  const y2 = targetBox.y + Math.min(targetBox.height / 2, MOD_ANCHOR_Y);
  if (sourceBox.col === targetBox.col) {
    const x1 = sourceBox.x + sourceBox.width;
    const x2 = targetBox.x + targetBox.width;
    const bulge = 50 + Math.abs(y2 - y1) * 0.15;
    return `M ${x1} ${y1} C ${x1 + bulge} ${y1}, ${x2 + bulge} ${y2}, ${x2} ${y2}`;
  }
  if (sourceBox.col < targetBox.col) {
    const x1 = sourceBox.x + sourceBox.width;
    const x2 = targetBox.x;
    const reach = Math.max(60, (x2 - x1) / 2);
    return `M ${x1} ${y1} C ${x1 + reach} ${y1}, ${x2 - reach} ${y2}, ${x2} ${y2}`;
  }
  const x1 = sourceBox.x;
  const x2 = targetBox.x + targetBox.width;
  const reach = Math.max(60, (x1 - x2) / 2);
  return `M ${x1} ${y1} C ${x1 - reach} ${y1}, ${x2 + reach} ${y2}, ${x2} ${y2}`;
}

/** The smallest rectangle around all of the rectangles. */
export function boundsOf(rects: Rect[]): Rect {
  if (rects.length === 0) return { x: 0, y: 0, width: 1, height: 1 };
  const minX = Math.min(...rects.map((rect) => rect.x));
  const minY = Math.min(...rects.map((rect) => rect.y));
  const maxX = Math.max(...rects.map((rect) => rect.x + rect.width));
  const maxY = Math.max(...rects.map((rect) => rect.y + rect.height));
  return { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
}

/** The modules of a column by name, with the entry point `main` last. */
export function sortColumn(list: ModuleEntry[]): ModuleEntry[] {
  return [...list].sort((left, right) => {
    const leftIsMain = left.module === 'main' ? 1 : 0;
    const rightIsMain = right.module === 'main' ? 1 : 0;
    return leftIsMain - rightIsMain || left.module.localeCompare(right.module);
  });
}

interface PlacedColumns {
  boxes: ModuleBox[];
  labels: ColumnLabel[];
}

/** Sorts the visible modules into their columns and places a box for each, left to right. */
function placeColumns(
  columns: string[],
  modules: ModuleEntry[],
  classes: DecodedClass[],
  edges: DecodedEdge[],
  expanded: ReadonlySet<string>
): PlacedColumns {
  const byId = new Map(classes.map((cls) => [cls.id, cls]));
  const byCol = new Map<number, ModuleEntry[]>();
  for (const mod of modules) {
    if (isHiddenModule(mod)) continue;
    const col = Math.max(0, mod.column);
    byCol.set(col, [...(byCol.get(col) ?? []), mod]);
  }

  const boxes: ModuleBox[] = [];
  const labels: ColumnLabel[] = [];
  let x = 0;
  columns.forEach((label, col) => {
    const list = byCol.get(col);
    if (!list) return;
    let y = TOP;
    let colW = MOD_W;
    for (const mod of sortColumn(list)) {
      const isOpen = expanded.has(mod.module);
      const grid = isOpen ? layoutClassGrid(mod, byId) : { width: MOD_W, height: MOD_H, classes: [] };
      const box: ModuleBox = { mod, col, expanded: isOpen, x, y, width: grid.width, height: grid.height, classes: [], innerLinks: [] };
      box.classes = grid.classes.map((inner) => ({ ...inner, x: inner.x + x, y: inner.y + y }));
      box.innerLinks = buildInnerLinks(box, edges);
      boxes.push(box);
      colW = Math.max(colW, grid.width);
      y += grid.height + ROW_GAP;
    }
    labels.push({ label, x, y: TOP - 30 });
    x += colW + COL_GAP;
  });
  return { boxes, labels };
}

/** One path for every import between two placed modules, from the module that imports to the one it uses. */
function routeLinks(boxes: ModuleBox[], modules: ModuleEntry[]): ModuleLink[] {
  const byName = new Map(modules.map((mod) => [mod.module, mod]));
  const boxMap = new Map(boxes.map((box) => [box.mod.module, box]));
  const links: ModuleLink[] = [];
  for (const box of boxes) {
    for (const dep of resolveDeps(box.mod.module, byName)) {
      const used = boxMap.get(dep);
      if (!used) continue;
      const key = `${box.mod.module}->${dep}`;
      links.push({ key, from: box.mod.module, to: dep, d: moduleLinkPath(box, used) });
    }
  }
  return links;
}

/** The frame around the DSP node modules, or null when there are none. */
function frameNodeGroup(boxes: ModuleBox[]): Rect | null {
  const nodeBoxes = boxes.filter((box) => box.mod.module.startsWith(DSP_NODES_PREFIX));
  if (nodeBoxes.length === 0) return null;
  const nodeBounds = boundsOf(nodeBoxes);
  return {
    x: nodeBounds.x - GROUP_PAD,
    y: nodeBounds.y - GROUP_PAD,
    width: nodeBounds.width + GROUP_PAD * 2,
    height: nodeBounds.height + GROUP_PAD * 2,
  };
}

/** Positions every visible module (collapsed card or expanded class grid) and all dependency links. */
export function buildModuleCanvasLayout(
  columns: string[],
  modules: ModuleEntry[],
  classes: DecodedClass[],
  edges: DecodedEdge[],
  expanded: ReadonlySet<string>
): CanvasLayout {
  const { boxes, labels } = placeColumns(columns, modules, classes, edges, expanded);
  const links = routeLinks(boxes, modules);
  const group = frameNodeGroup(boxes);
  const labelRects = labels.map((label) => ({ x: label.x, y: label.y - 16, width: MOD_W, height: 20 }));
  const bounds = boundsOf([...boxes, ...labelRects, ...(group ? [group] : [])]);
  return { boxes, links, labels, group, bounds };
}
