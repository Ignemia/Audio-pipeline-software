// Opens the right-click menu of the graph and runs what was chosen.
import { reactive } from 'vue';
import { menuItemsFor, type CanvasMenuAction, type MenuAction, type MenuItem, type MenuTarget, type NodeMenuAction } from '../constants/contextMenu';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { NodeId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { getAppliedMonitorNodeIds, toggleGeneralMonitorNode } from './wsAudition';
import { autoArrangeNodes, disconnectNode, removeNode, resetDefaultWiring, setNodeBypassed } from './wsGraph';
import { openNodePopup } from './wsPopup';
import { graphEdges, nodeStates, ui } from './wsState';

export const contextMenu = reactive<{ target: MenuTarget | null; items: MenuItem[]; x: number; y: number }>({
  target: null, items: [], x: 0, y: 0,
});

/** The entries the menu shows for what was clicked. */
function itemsOf(target: MenuTarget): MenuItem[] {
  if (target.kind === 'canvas') return menuItemsFor(null);
  const { id } = target;
  return menuItemsFor({
    isBypassed: Boolean(nodeStates[id].bypassed),
    isMonitored: getAppliedMonitorNodeIds().has(id),
    isConnected: graphEdges.value.some((edge) => edge.fromNode === id || edge.toNode === id),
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

const NODE_ACTIONS: Record<NodeMenuAction, (id: NodeId) => unknown> = {
  /** Open the settings of the node. */
  open: (id) => openNodePopup(id),
  /** Turn the node on or off. */
  power: (id) => setNodeBypassed(id, !nodeStates[id].bypassed),
  monitor: toggleGeneralMonitorNode,
  disconnect: disconnectNode,
  remove: removeNode,
};
const CANVAS_ACTIONS: Record<CanvasMenuAction, () => unknown> = {
  /** Open the list of nodes to add. */
  add: () => {
    ui.dropupOpen = true;
  },
  arrange: autoArrangeNodes,
  resetWiring: resetDefaultWiring,
};

/** True for an entry of the node menu. */
const isNodeAction = (action: MenuAction): action is NodeMenuAction => action in NODE_ACTIONS;
/** True for an entry of the canvas menu. */
const isCanvasAction = (action: MenuAction): action is CanvasMenuAction => action in CANVAS_ACTIONS;

/** Close the menu and do what was picked. */
export function runMenuAction(action: MenuAction): void {
  const target = contextMenu.target;
  closeContextMenu();
  if (target?.kind === 'node' && isNodeAction(action)) NODE_ACTIONS[action](target.id);
  else if (target?.kind === 'canvas' && isCanvasAction(action)) CANVAS_ACTIONS[action]();
}
