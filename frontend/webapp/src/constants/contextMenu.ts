// The right-click menu of the graph.
import type { NodeId } from '../types/pipeline.ts';

export type MenuTarget = { kind: 'node'; id: NodeId } | { kind: 'canvas' };
export type NodeMenuAction = 'open' | 'power' | 'monitor' | 'disconnect' | 'remove';
export type CanvasMenuAction = 'add' | 'arrange' | 'resetWiring';
export type MenuAction = NodeMenuAction | CanvasMenuAction;

export interface MenuItem {
  action: MenuAction;
  label: string;
  isDanger?: boolean;
}

/** What the menu needs to know about a node. */
export interface NodeMenuFacts {
  isBypassed: boolean;
  isMonitored: boolean;
  isConnected: boolean;
  isRemovable: boolean;
  isLocked: boolean;
}

/** Shared with the tool buttons of the add-node menu. */
export const GRAPH_TOOL_LABELS = { arrange: 'Auto-Arrange', resetWiring: 'Reset Wires' } as const;

const CANVAS_ITEMS: readonly MenuItem[] = [
  { action: 'add', label: 'Add node' },
  { action: 'arrange', label: GRAPH_TOOL_LABELS.arrange },
  { action: 'resetWiring', label: GRAPH_TOOL_LABELS.resetWiring },
];

/** The entries for a node; null stands for the empty canvas. */
export function menuItemsFor(facts: NodeMenuFacts | null): MenuItem[] {
  if (!facts) return [...CANVAS_ITEMS];
  if (facts.isLocked) return [];
  const items: MenuItem[] = [
    { action: 'open', label: 'Open settings' },
    { action: 'power', label: facts.isBypassed ? 'Turn on' : 'Turn off' },
    { action: 'monitor', label: facts.isMonitored ? 'Remove from monitor' : 'Add to monitor' },
  ];
  if (facts.isConnected) items.push({ action: 'disconnect', label: 'Disconnect' });
  if (facts.isRemovable) items.push({ action: 'remove', label: 'Remove', isDanger: true });
  return items;
}
