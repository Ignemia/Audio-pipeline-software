// The right-click menu of the graph.
import type { InputPin, NodeId } from '../types/pipeline.ts';

export type MenuTarget = { kind: 'node'; id: NodeId } | { kind: 'canvas' };
export type NodeMenuAction = 'open' | 'power' | 'monitor' | 'connect' | 'connectTo' | 'disconnect' | 'remove';
export type CanvasMenuAction = 'add' | 'arrange' | 'resetWiring' | 'resetWiringNow';
export type MenuAction = NodeMenuAction | CanvasMenuAction;

export interface MenuItem {
  action: MenuAction;
  label: string;
  isDanger?: boolean;
  /** Where `connectTo` leads the wire. */
  input?: InputPlace;
}

/** An input of a node. */
export interface InputPlace {
  node: NodeId;
  pin: InputPin;
}

/** What the menu needs to know about a node. */
export interface NodeMenuFacts {
  isBypassed: boolean;
  isMonitored: boolean;
  isConnected: boolean;
  /** There is an input its output could go to. */
  canConnect: boolean;
  isRemovable: boolean;
  isLocked: boolean;
}

/** Shared with the tool buttons of the add-node menu. */
export const GRAPH_TOOL_LABELS = { arrange: 'Auto-Arrange', resetWiring: 'Reset Wires' } as const;

export const RESET_WIRING_QUESTION = 'Really reset wires?';
export const RESET_WIRING_LOSS = 'Replaces your own wiring with the usual order of the filters.';

const CANVAS_ITEMS: readonly MenuItem[] = [
  { action: 'add', label: 'Add filter' },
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
  if (facts.canConnect) items.push({ action: 'connect', label: 'Connect to…' });
  if (facts.isConnected) items.push({ action: 'disconnect', label: 'Disconnect' });
  if (facts.isRemovable) items.push({ action: 'remove', label: 'Remove', isDanger: true });
  return items;
}

/** The second menu of "Reset Wires". */
export const RESET_WIRING_ITEMS: readonly MenuItem[] = [{ action: 'resetWiringNow', label: RESET_WIRING_QUESTION, isDanger: true }];

/** What tells the two inputs of one node apart. */
const INPUT_WORDS: Partial<Record<InputPin, string>> = { 'pin-in-main': ' (voice)', 'pin-in-anc': ' (room noise)' };

/** The second menu of "Connect to…": one entry for each input. */
export function connectItems(inputs: readonly InputPlace[], titleOf: (id: NodeId) => string): MenuItem[] {
  return inputs.map((input) => ({ action: 'connectTo', label: `${titleOf(input.node)}${INPUT_WORDS[input.pin] ?? ''}`, input }));
}
