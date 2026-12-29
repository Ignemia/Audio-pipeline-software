// Canvas graph editing: connect and remove edges, add, remove and toggle nodes,
// auto-arrange, default wiring.
import { createDefaultNodePositions } from '../constants/pipelineDefaults';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { GraphEdge, InputPin, NodeId, PinId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { connection } from './connection';
import { applyWhenSaved } from './savedChange';
import { showToast } from './toast';
import { syncGraphEdges } from './graphSave';
import { syncNodeParams } from './nodeParamQueue';
import { layoutPositionsPayload, markPresetCustom, syncLayout } from './settingsSave';
import { activeNodes, CANONICAL_MAIN_CHAIN, graphEdges, isNodeActive, nodePositions, nodeStates } from './wsState';

/** A copy of the wires, to go back to. */
function cloneEdges(): GraphEdge[] {
  return graphEdges.value.map((graphEdge) => ({ ...graphEdge }));
}

/** A wire from the output of one node to an input of another. */
function edge(id: string, fromNode: NodeId, toNode: NodeId, toPin: InputPin): GraphEdge {
  return { id, fromNode, fromPin: 'pin-out', toNode, toPin };
}

/** Wire two nodes; the wire replaces the one in that input. */
export function connectNodes(fromNode: NodeId, fromPin: PinId, toNode: NodeId, toPin: InputPin): boolean {
  if (fromNode === toNode) return false;
  if (isNodeLocked(fromNode) || isNodeLocked(toNode)) {
    showToast(LOCKED_NODE_TEXT.wire, 'error');
    return false;
  }
  const previousEdges = cloneEdges();
  const next = graphEdges.value.filter((graphEdge) => !(graphEdge.toNode === toNode && graphEdge.toPin === toPin));
  const edgeId = `edge_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`;
  next.push({ id: edgeId, fromNode, fromPin, toNode, toPin });
  graphEdges.value = next;
  void syncGraphEdges(previousEdges);
  return true;
}

/** Remove one wire. */
export function removeEdge(edgeId: string): void {
  const previousEdges = cloneEdges();
  graphEdges.value = graphEdges.value.filter((graphEdge) => graphEdge.id !== edgeId);
  void syncGraphEdges(previousEdges);
}

/** Take a node out of the signal path without removing its card. */
export function disconnectNode(id: NodeId): void {
  const previousEdges = cloneEdges();
  graphEdges.value = graphEdges.value.filter((graphEdge) => graphEdge.fromNode !== id && graphEdge.toNode !== id);
  void syncGraphEdges(previousEdges);
}

/** Turn a node off or on, saved like the switch in its settings: the application preset becomes "custom". */
export async function setNodeBypassed(id: NodeId, bypassed: boolean): Promise<void> {
  await applyWhenSaved(
    () => syncNodeParams(id, { ...nodeStates[id], bypassed }),
    () => {
      nodeStates[id].bypassed = bypassed;
      markPresetCustom();
    }
  );
}

/** Put the cards back to their first places. */
export function autoArrangeNodes(): void {
  Object.assign(nodePositions, createDefaultNodePositions());
  if (!connection.isHydrating) void syncLayout({ node_positions: layoutPositionsPayload() });
}

/** True for a node on the canvas that is not locked. */
function isUsable(nid: NodeId): boolean {
  return isNodeActive(nid) && !isNodeLocked(nid);
}

/** The usable node that follows this one in the usual order; the output at the latest. */
function nextUsableInChain(after: NodeId): NodeId | undefined {
  return CANONICAL_MAIN_CHAIN.slice(CANONICAL_MAIN_CHAIN.indexOf(after) + 1).find(isUsable);
}

/** Wire the nodes on the canvas in the usual order. */
export function resetDefaultWiring(): void {
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  const chain = CANONICAL_MAIN_CHAIN.filter(isUsable);
  const rebuilt: GraphEdge[] = [];
  for (let i = 0; i < chain.length - 1; i++) {
    const successor = chain[i + 1];
    rebuilt.push(edge(`e_${i + 1}`, chain[i], successor, successor === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  if (isUsable('anc_input') && isUsable('anc_filter')) {
    rebuilt.push(edge('e-anc-ref', 'anc_input', 'anc_filter', 'pin-in-anc'));
  }
  graphEdges.value = rebuilt;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** Wires of a newly added ANC filter. */
function addAncFilterWiring(edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const firstDownstream = nextUsableInChain('anc_filter');
  if (!next.some((graphEdge) => graphEdge.toNode === 'anc_filter' && graphEdge.toPin === 'pin-in-main')) {
    next = next.filter((graphEdge) => !(graphEdge.fromNode === 'input' && graphEdge.toNode === firstDownstream));
    next.push(edge(`e_${Date.now()}_1`, 'input', 'anc_filter', 'pin-in-main'));
  }
  if (isNodeActive('anc_input') && !next.some((graphEdge) => graphEdge.toNode === 'anc_filter' && graphEdge.toPin === 'pin-in-anc')) {
    next.push(edge(`e_${Date.now()}_2`, 'anc_input', 'anc_filter', 'pin-in-anc'));
  }
  if (firstDownstream && !next.some((graphEdge) => graphEdge.fromNode === 'anc_filter')) {
    next.push(edge(`e_${Date.now()}_3`, 'anc_filter', firstDownstream, 'pin-in'));
  }
  return next;
}

/** True when a wire already runs from the one node to the other. */
function isLinked(edges: GraphEdge[], from: NodeId, to: NodeId): boolean {
  return edges.some((wire) => wire.fromNode === from && wire.toNode === to);
}

/** Wire a newly added node into the chain. */
function addChainNodeWiring(type: NodeId, edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const chain = CANONICAL_MAIN_CHAIN;
  const pred = chain.slice(0, Math.max(0, chain.indexOf(type))).reverse().find(isUsable);
  const succ = nextUsableInChain(type);
  if (!pred) return next;
  const outEdge = next.find((graphEdge) => graphEdge.fromNode === pred && graphEdge.toNode !== type);
  if (outEdge) {
    next = next.filter((graphEdge) => graphEdge.id !== outEdge.id);
    if (!isLinked(next, pred, type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
    if (!isLinked(next, type, outEdge.toNode)) {
      next.push(edge(`e_${Date.now()}_${type}_out`, type, outEdge.toNode, outEdge.toPin));
    }
    return next;
  }
  if (!isLinked(next, pred, type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
  if (succ && !isLinked(next, type, succ)) {
    next.push(edge(`e_${Date.now()}_${type}_out`, type, succ, succ === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  return next;
}

/** Why a node cannot be added now: the line in the add node menu and the toast. */
export interface AddBlock {
  menu: string;
  toast: string;
}

/** The one rule which node may be added; null when it may. */
export function addBlockedReason(id: NodeId): AddBlock | null {
  if (isNodeLocked(id)) return { menu: LOCKED_NODE_TEXT.menu, toast: LOCKED_NODE_TEXT.refusal(id) };
  if (id === 'anc_filter' && !isNodeActive('anc_input')) {
    return {
      menu: 'Locked: Requires ANC Mic Input first as reference stream.',
      toast: 'Add the ANC Mic Input first. The ANC Filter needs it to hear the room noise.',
    };
  }
  return null;
}

/** Add a node to the canvas and wire it. */
export function addNode(type: NodeId): void {
  const blocked = addBlockedReason(type);
  if (blocked) {
    showToast(blocked.toast, 'error');
    return;
  }
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  activeNodes.add(type);
  if (type === 'anc_filter') graphEdges.value = addAncFilterWiring([...graphEdges.value]);
  else if (type !== 'anc_input') graphEdges.value = addChainNodeWiring(type, [...graphEdges.value]);
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** The wire that closes the gap a node leaves: where one wire came in and one went out, between nodes on the canvas. */
function wireAcross(type: NodeId): GraphEdge | null {
  if (type === 'anc_input' || type === 'anc_filter') return null;
  const incoming = graphEdges.value.filter((wire) => wire.toNode === type);
  const outgoing = graphEdges.value.filter((wire) => wire.fromNode === type);
  if (incoming.length !== 1 || outgoing.length !== 1) return null;
  const [{ fromNode, fromPin }] = incoming;
  const [{ toNode, toPin }] = outgoing;
  if (!isNodeActive(fromNode) || !isNodeActive(toNode) || isLinked(graphEdges.value, fromNode, toNode)) return null;
  return { id: `e_${Date.now()}_${type}_br`, fromNode, fromPin, toNode, toPin };
}

/** Remove a node and close the gap in the chain. */
export function removeNode(type: NodeId): void {
  if (type === 'input' || type === 'output') return;
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  activeNodes.delete(type);
  const across = wireAcross(type);
  let next = graphEdges.value.filter((graphEdge) => graphEdge.fromNode !== type && graphEdge.toNode !== type);
  if (across) next.push(across);
  if (type === 'anc_input' && isNodeActive('anc_filter')) {
    activeNodes.delete('anc_filter');
    next = next.filter((graphEdge) => graphEdge.fromNode !== 'anc_filter' && graphEdge.toNode !== 'anc_filter');
    const target = nextUsableInChain('anc_filter');
    const isInputWired = next.some((graphEdge) => graphEdge.fromNode === 'input');
    if (target && isNodeActive('input') && !isInputWired) next.push(edge(`e_${Date.now()}_br`, 'input', target, 'pin-in'));
  }
  graphEdges.value = next;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** Add the node, or remove it if it is there. */
export function toggleNode(type: NodeId): void {
  if (isNodeLocked(type)) {
    showToast(LOCKED_NODE_TEXT.refusal(type), 'error');
    return;
  }
  if (isNodeActive(type)) removeNode(type);
  else addNode(type);
}
