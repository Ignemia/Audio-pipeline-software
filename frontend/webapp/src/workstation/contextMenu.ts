// Opens the right-click menu of the graph and runs what was chosen.
import { reactive } from 'vue';
import {
  connectItems, menuItemsFor, RESET_WIRING_ITEMS, type CanvasMenuAction, type InputPlace, type MenuAction, type MenuItem,
  type MenuTarget, type NodeMenuAction,
} from '../constants/contextMenu';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { InputPin, NodeId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { getAppliedMonitorNodeIds, toggleGeneralMonitorNode } from './wsAudition';
import { NODE_PINS } from './useWireDrawing';
import { isInputPin, normalizePin } from './wireGeometry';
import { autoArrangeNodes, connectNodes, disconnectNode, removeNode, resetDefaultWiring, setNodeBypassed } from './wsGraph';
import { openNodePopup } from './wsPopup';
import { activeNodes, ALL_CANVAS_NODES, graphEdges, nodeStates, ui } from './wsState';

export const contextMenu = reactive<{ target: MenuTarget | null; items: MenuItem[]; x: number; y: number }>({
  target: null, items: [], x: 0, y: 0,
});

/** The inputs a wire from this node could go to: those of other nodes on the canvas it does not feed yet. */
function inputsFor(id: NodeId): InputPlace[] {
  if (!NODE_PINS[id]?.includes('pin-out')) return [];
  return ALL_CANVAS_NODES.filter((node) => node !== id && activeNodes.has(node) && !isNodeLocked(node)).flatMap((node) =>
    (NODE_PINS[node] ?? [])
      .filter((pin): pin is InputPin => isInputPin(pin))
      .filter((pin) => !graphEdges.value.some((edge) => edge.fromNode === id && edge.toNode === node && normalizePin(NODE_PINS[node] ?? [], edge.toPin) === pin))
      .map((pin) => ({ node, pin })));
}

/** The entries the menu shows for what was clicked. */
function itemsOf(target: MenuTarget): MenuItem[] {
  if (target.kind === 'canvas') return menuItemsFor(null);
  const { id } = target;
  return menuItemsFor({
    isBypassed: Boolean(nodeStates[id].bypassed),
    isMonitored: getAppliedMonitorNodeIds().has(id),
    isConnected: graphEdges.value.some((edge) => edge.fromNode === id || edge.toNode === id),
    canConnect: inputsFor(id).length > 0,
    isRemovable: NODE_CATALOG_META[id].removable,
    isLocked: isNodeLocked(id),
  });
}

/** Close the menu. */
export function closeContextMenu(): void {
  contextMenu.target = null;
}

/** x and y are window coordinates. */
export function openContextMenu(target: MenuTarget, x: number, y: number): void {
  const items = itemsOf(target);
  Object.assign(contextMenu, { target: items.length > 0 ? target : null, items, x, y });
}

const NODE_ACTIONS: Record<NodeMenuAction, (id: NodeId, item: MenuItem) => unknown> = {
  /** Open the settings of the node. */
  open: (id) => openNodePopup(id),
  /** Turn the node on or off. */
  power: (id) => setNodeBypassed(id, !nodeStates[id].bypassed),
  /** Take the node into the monitor or out of it. */
  monitor: (id) => toggleGeneralMonitorNode(id),
  /** The same menu again, now with the inputs. */
  connect: (id) => Object.assign(contextMenu, {
    target: { kind: 'node', id }, items: connectItems(inputsFor(id), (node) => NODE_CATALOG_META[node].title),
  }),
  /** Lead the wire to the chosen input. */
  connectTo: (id, { input }) => input && connectNodes(id, 'pin-out', input.node, input.pin),
  disconnect: disconnectNode,
  remove: removeNode,
};
const CANVAS_ACTIONS: Record<CanvasMenuAction, () => unknown> = {
  /** Open the list of nodes to add. */
  add: () => {
    ui.dropupOpen = true;
  },
  arrange: autoArrangeNodes,
  /** The user's own wires are lost, so the menu asks first. */
  resetWiring: () => Object.assign(contextMenu, { target: { kind: 'canvas' }, items: [...RESET_WIRING_ITEMS] }),
  resetWiringNow: resetDefaultWiring,
};

/** True for an entry of the node menu. */
const isNodeAction = (action: MenuAction): action is NodeMenuAction => action in NODE_ACTIONS;
/** True for an entry of the canvas menu. */
const isCanvasAction = (action: MenuAction): action is CanvasMenuAction => action in CANVAS_ACTIONS;

/** Close the menu and do what was picked. */
export function runMenuAction(item: MenuItem): void {
  const { action } = item;
  const target = contextMenu.target;
  closeContextMenu();
  if (target?.kind === 'node' && isNodeAction(action)) NODE_ACTIONS[action](target.id, item);
  else if (target?.kind === 'canvas' && isCanvasAction(action)) CANVAS_ACTIONS[action]();
}
