import type { CfgMethodDoc } from '../types/deck';

export interface CfgBox {
  x: number;
  y: number;
  kind: string;
  label: string;
}

export interface CfgPicture {
  nodes: Map<number, CfgBox>;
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

/** Places the nodes of a control-flow graph in rows and measures the drawing. */
export function layoutCfg(cfg: CfgMethodDoc): CfgPicture {
  const rows = rowsOf(cfg);
  const usedColumns = new Map<number, number>();
  const nodes = new Map<number, CfgBox>();
  let width = 680;
  let height = 260;
  for (const [nodeId, kind, label] of cfg.nodes) {
    const row = rows.get(nodeId) ?? 0;
    const column = usedColumns.get(row) ?? 0;
    usedColumns.set(row, column + 1);
    const box = { x: 40 + column * 240, y: 24 + row * 68, kind, label };
    nodes.set(nodeId, box);
    width = Math.max(width, box.x + 240);
    height = Math.max(height, box.y + 80);
  }
  return { nodes, width, height };
}
