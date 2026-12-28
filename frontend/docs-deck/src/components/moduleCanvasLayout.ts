import type { DecodedClass, DecodedEdge, ModuleEntry } from '../types/deck';
import { truncate, type Rect } from './svgGeometry';

/**
 * Architecture columns of the module canvas, lower layers further left. Most imports therefore run
 * to the right; some run back to the left.
 */
export const MODULE_COLUMNS: readonly string[] = [
  'Shared / Foundation',
  'DSP Contracts',
  'DSP Math',
  'Output Controls & CLI',
  'DSP Nodes',
  'DSP Graph',
  'Configuration',
  'Audio & Telemetry',
  'HTTP & Control API',
  'Launcher & Entry',
  'Developer Tooling',
];

const SEGMENT_TO_COLUMN: Readonly<Record<string, number>> = {
  dsp_core: 1,
  dsp_math: 2,
  dsp_output_controls: 3,
  dsp_cli: 3,
  dsp_nodes: 4,
  dsp_graph: 5,
  config: 6,
  audio: 7,
  visualizer: 7,
  api: 8,
  app: 9,
};
const COL_APP = 9;
const COL_TOOLS = 10;
export const COL_DSP_NODES = 4;

const MOD_W = 240;
const MOD_H = 58;
const MOD_ANCHOR_Y = MOD_H / 2;
const COL_GAP = 150;
const ROW_GAP = 18;
const TOP = 70;
const CLASS_W = 220;
const CLASS_GAP = 16;
const CLASS_HEAD = 28;
const METHOD_LINE = 14;
const MAX_METHODS = 6;
const EXP_PAD = 16;
const EXP_HEAD = 46;
const MAX_GRID_COLS = 5;
const GROUP_PAD = 16;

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
  kind: string;
}

export interface ModuleBox extends Rect {
  mod: ModuleEntry;
  col: number;
  expanded: boolean;
  classes: ClassBox[];
  innerLinks: InnerLink[];
}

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

/** Package modules with no classes only re-export; they are folded into their dependencies. */
export function isHiddenModule(mod: ModuleEntry): boolean {
  return mod.class_ids.length === 0 && mod.module !== 'main';
}

/** The column of a module, chosen by the package it belongs to. */
export function columnIndexFor(moduleName: string): number {
  const parts = moduleName.split('.');
  if (parts[0] === 'tools') return COL_TOOLS;
  if (parts[0] === 'main') return COL_APP;
  return SEGMENT_TO_COLUMN[parts[1] ?? ''] ?? 0;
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

/** Where the line from the middle of a box towards a target leaves the box. */
function clipToRect(cx: number, cy: number, tx: number, ty: number, box: Rect): [number, number] {
  const dx = tx - cx;
  const dy = ty - cy;
  if (dx === 0 && dy === 0) return [cx, cy];
  const sx = dx !== 0 ? box.w / 2 / Math.abs(dx) : Number.POSITIVE_INFINITY;
  const sy = dy !== 0 ? box.h / 2 / Math.abs(dy) : Number.POSITIVE_INFINITY;
  const s = Math.min(sx, sy, 1);
  return [cx + dx * s, cy + dy * s];
}

/** A straight line from edge to edge between two class boxes. */
function innerLinkPath(a: Rect, b: Rect): string {
  const acx = a.x + a.w / 2;
  const acy = a.y + a.h / 2;
  const bcx = b.x + b.w / 2;
  const bcy = b.y + b.h / 2;
  const [x1, y1] = clipToRect(acx, acy, bcx, bcy, a);
  const [x2, y2] = clipToRect(bcx, bcy, acx, acy, b);
  return `M ${x1} ${y1} L ${x2} ${y2}`;
}

interface ExpandedContent {
  w: number;
  h: number;
  classes: ClassBox[];
}

/** Lays out a module's classes in a grid, relative to the module origin. */
function layoutClassGrid(mod: ModuleEntry, byId: Map<number, DecodedClass>): ExpandedContent {
  const list = mod.class_ids
    .map((id) => byId.get(id))
    .filter((c): c is DecodedClass => Boolean(c))
    .sort((a, b) => a.name.localeCompare(b.name));
  const cols = Math.min(MAX_GRID_COLS, Math.max(1, Math.ceil(Math.sqrt(list.length))));
  const sized = list.map((cls) => {
    const methods = cls.methods.slice(0, MAX_METHODS).map((m) => truncate(`${m.name}()`, 30));
    const more = Math.max(0, cls.methods.length - MAX_METHODS);
    const lines = methods.length + (more > 0 ? 1 : 0);
    return { cls, methods, more, h: CLASS_HEAD + lines * METHOD_LINE + 10 };
  });
  const classes: ClassBox[] = [];
  let rowY = EXP_HEAD;
  for (let start = 0; start < sized.length; start += cols) {
    const row = sized.slice(start, start + cols);
    const rowH = Math.max(...row.map((r) => r.h));
    row.forEach((r, i) => {
      classes.push({
        cls: r.cls,
        title: truncate(r.cls.name, 28),
        methods: r.methods,
        more: r.more,
        x: EXP_PAD + i * (CLASS_W + CLASS_GAP),
        y: rowY,
        w: CLASS_W,
        h: rowH,
      });
    });
    rowY += rowH + CLASS_GAP;
  }
  const usedCols = Math.min(cols, Math.max(1, list.length));
  const w = Math.max(MOD_W, EXP_PAD * 2 + usedCols * CLASS_W + (usedCols - 1) * CLASS_GAP);
  const h = list.length > 0 ? rowY - CLASS_GAP + EXP_PAD : EXP_HEAD + EXP_PAD;
  return { w, h, classes };
}

/** The relations between the classes inside one open module, each drawn once. */
function buildInnerLinks(box: ModuleBox, edges: DecodedEdge[]): InnerLink[] {
  const byClass = new Map(box.classes.map((c) => [c.cls.id, c]));
  const links: InnerLink[] = [];
  const seen = new Set<string>();
  for (const e of edges) {
    const a = byClass.get(e.srcId);
    const b = byClass.get(e.dstId);
    const key = `${e.srcId}-${e.dstId}-${e.kind}`;
    if (!a || !b || a === b || seen.has(key)) continue;
    seen.add(key);
    links.push({ key, d: innerLinkPath(a, b), kind: e.kind });
  }
  return links;
}

/** A curve between two module boxes; it bulges aside within one column. */
function moduleLinkPath(a: ModuleBox, b: ModuleBox): string {
  const y1 = a.y + Math.min(a.h / 2, MOD_ANCHOR_Y);
  const y2 = b.y + Math.min(b.h / 2, MOD_ANCHOR_Y);
  if (a.col === b.col) {
    const x1 = a.x + a.w;
    const x2 = b.x + b.w;
    const bulge = 50 + Math.abs(y2 - y1) * 0.15;
    return `M ${x1} ${y1} C ${x1 + bulge} ${y1}, ${x2 + bulge} ${y2}, ${x2} ${y2}`;
  }
  if (a.col < b.col) {
    const x1 = a.x + a.w;
    const x2 = b.x;
    const dx = Math.max(60, (x2 - x1) / 2);
    return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
  }
  const x1 = a.x;
  const x2 = b.x + b.w;
  const dx = Math.max(60, (x1 - x2) / 2);
  return `M ${x1} ${y1} C ${x1 - dx} ${y1}, ${x2 + dx} ${y2}, ${x2} ${y2}`;
}

/** The smallest rectangle around all of the rectangles. */
function boundsOf(rects: Rect[]): Rect {
  if (rects.length === 0) return { x: 0, y: 0, w: 1, h: 1 };
  const minX = Math.min(...rects.map((r) => r.x));
  const minY = Math.min(...rects.map((r) => r.y));
  const maxX = Math.max(...rects.map((r) => r.x + r.w));
  const maxY = Math.max(...rects.map((r) => r.y + r.h));
  return { x: minX, y: minY, w: maxX - minX, h: maxY - minY };
}

/** The modules of a column by name, with the entry point `main` last. */
function sortColumn(list: ModuleEntry[]): ModuleEntry[] {
  return [...list].sort((a, b) => {
    const am = a.module === 'main' ? 1 : 0;
    const bm = b.module === 'main' ? 1 : 0;
    return am - bm || a.module.localeCompare(b.module);
  });
}

interface PlacedColumns {
  boxes: ModuleBox[];
  labels: ColumnLabel[];
}

/** Sorts the visible modules into their columns and places a box for each, left to right. */
function placeColumns(
  modules: ModuleEntry[],
  classes: DecodedClass[],
  edges: DecodedEdge[],
  expanded: ReadonlySet<string>
): PlacedColumns {
  const byId = new Map(classes.map((c) => [c.id, c]));
  const byCol = new Map<number, ModuleEntry[]>();
  for (const mod of modules) {
    if (isHiddenModule(mod)) continue;
    const col = columnIndexFor(mod.module);
    byCol.set(col, [...(byCol.get(col) ?? []), mod]);
  }

  const boxes: ModuleBox[] = [];
  const labels: ColumnLabel[] = [];
  let x = 0;
  MODULE_COLUMNS.forEach((label, col) => {
    const list = byCol.get(col);
    if (!list) return;
    let y = TOP;
    let colW = MOD_W;
    for (const mod of sortColumn(list)) {
      const isOpen = expanded.has(mod.module);
      const grid = isOpen ? layoutClassGrid(mod, byId) : { w: MOD_W, h: MOD_H, classes: [] };
      const box: ModuleBox = { mod, col, expanded: isOpen, x, y, w: grid.w, h: grid.h, classes: [], innerLinks: [] };
      box.classes = grid.classes.map((c) => ({ ...c, x: c.x + x, y: c.y + y }));
      box.innerLinks = buildInnerLinks(box, edges);
      boxes.push(box);
      colW = Math.max(colW, grid.w);
      y += grid.h + ROW_GAP;
    }
    labels.push({ label, x, y: TOP - 30 });
    x += colW + COL_GAP;
  });
  return { boxes, labels };
}

/** One path for every import between two placed modules. */
function routeLinks(boxes: ModuleBox[], modules: ModuleEntry[]): ModuleLink[] {
  const byName = new Map(modules.map((m) => [m.module, m]));
  const boxMap = new Map(boxes.map((b) => [b.mod.module, b]));
  const links: ModuleLink[] = [];
  for (const box of boxes) {
    for (const dep of resolveDeps(box.mod.module, byName)) {
      const src = boxMap.get(dep);
      if (!src) continue;
      links.push({ key: `${dep}->${box.mod.module}`, from: dep, to: box.mod.module, d: moduleLinkPath(src, box) });
    }
  }
  return links;
}

/** The frame around the DSP node modules, or null when there are none. */
function frameNodeGroup(boxes: ModuleBox[]): Rect | null {
  const nodeBoxes = boxes.filter((b) => b.col === COL_DSP_NODES);
  if (nodeBoxes.length === 0) return null;
  const nodeBounds = boundsOf(nodeBoxes);
  return {
    x: nodeBounds.x - GROUP_PAD,
    y: nodeBounds.y - GROUP_PAD,
    w: nodeBounds.w + GROUP_PAD * 2,
    h: nodeBounds.h + GROUP_PAD * 2,
  };
}

/** Positions every visible module (collapsed card or expanded class grid) and all dependency links. */
export function buildModuleCanvasLayout(
  modules: ModuleEntry[],
  classes: DecodedClass[],
  edges: DecodedEdge[],
  expanded: ReadonlySet<string>
): CanvasLayout {
  const { boxes, labels } = placeColumns(modules, classes, edges, expanded);
  const links = routeLinks(boxes, modules);
  const group = frameNodeGroup(boxes);
  const labelRects = labels.map((l) => ({ x: l.x, y: l.y - 16, w: MOD_W, h: 20 }));
  const bounds = boundsOf([...boxes, ...labelRects, ...(group ? [group] : [])]);
  return { boxes, links, labels, group, bounds };
}
