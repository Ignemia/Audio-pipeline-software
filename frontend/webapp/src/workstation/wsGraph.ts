// Canvas graph editing (connect and remove edges, add, remove and toggle nodes,
// auto-arrange, default wiring), plus window sizing and hardware tier simulation.
import { WIN_BOUNDS, createDefaultNodePositions } from '../constants/pipelineDefaults';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { GraphEdge, HardwareTier, NodeId } from '../types/pipeline';
import { applyWhenSaved } from './savedChange';
import { showToast } from './wsBridge';
import { layoutPositionsPayload, syncGlobalSettings, syncGraphEdges, syncLayout, syncNodeParams } from './wsSync';
import {
  activeNodes,
  CANONICAL_MAIN_CHAIN,
  bridge,
  globalState,
  graphEdges,
  isNodeActive,
  isNodeLocked,
  nodePositions,
  nodeStates,
  windowSize,
} from './wsState';

/** An input pin of a card. */
type InPin = GraphEdge['toPin'];

/** A copy of the wires, to go back to. */
function cloneEdges(): GraphEdge[] {
  return graphEdges.value.map((graphEdge) => ({ ...graphEdge }));
}

/** A wire from the output of one node to an input of another. */
function edge(id: string, fromNode: NodeId, toNode: NodeId, toPin: InPin, isAnc = false): GraphEdge {
  return { id, fromNode, fromPin: 'pin-out', toNode, toPin, isAnc };
}

/** Wire two nodes; the wire replaces the one in that input. */
export function connectNodes(fromNode: NodeId, fromPin: string, toNode: NodeId, toPin: InPin): boolean {
  if (fromNode === toNode) return false;
  if (isNodeLocked(fromNode) || isNodeLocked(toNode)) {
    showToast('Cannot wire a filter that is not implemented yet.', 'error');
    return false;
  }
  const previousEdges = cloneEdges();
  const next = graphEdges.value.filter((graphEdge) => !(graphEdge.toNode === toNode && graphEdge.toPin === toPin));
  const isAnc = toPin === 'pin-in-anc' || fromNode === 'anc_input';
  const edgeId = `edge_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`;
  next.push({ id: edgeId, fromNode, fromPin, toNode, toPin, isAnc });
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
    () => bridge.online,
    () => {
      nodeStates[id].bypassed = bypassed;
      globalState.activeOverarching = 'custom';
      void syncGlobalSettings({ active_overarching: 'custom', silent: true });
    }
  );
}

/** Put the cards back to their first places. */
export function autoArrangeNodes(): void {
  Object.assign(nodePositions, createDefaultNodePositions());
  if (!bridge.isHydrating) void syncLayout({ node_positions: layoutPositionsPayload() });
}

/** Wire the nodes on the canvas in the usual order. */
export function resetDefaultWiring(): void {
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  /** True for a node on the canvas that is not locked. */
  const isAvailable = (nid: NodeId): boolean => isNodeActive(nid) && !isNodeLocked(nid);
  const chain = CANONICAL_MAIN_CHAIN.filter(isAvailable);
  const rebuilt: GraphEdge[] = [];
  for (let i = 0; i < chain.length - 1; i++) {
    const successor = chain[i + 1];
    rebuilt.push(edge(`e_${i + 1}`, chain[i], successor, successor === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  if (isAvailable('anc_input') && isAvailable('anc_filter')) {
    rebuilt.push(edge('e-anc-ref', 'anc_input', 'anc_filter', 'pin-in-anc', true));
  }
  graphEdges.value = rebuilt;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** Wires of a newly added ANC filter. */
function addAncFilterWiring(edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const firstDownstream: NodeId = isNodeActive('gate') ? 'gate' : isNodeActive('aec') ? 'aec' : 'output';
  if (!next.some((graphEdge) => graphEdge.toNode === 'anc_filter' && graphEdge.toPin === 'pin-in-main')) {
    next = next.filter((graphEdge) => !(graphEdge.fromNode === 'input' && graphEdge.toNode === firstDownstream));
    next.push(edge(`e_${Date.now()}_1`, 'input', 'anc_filter', 'pin-in-main'));
  }
  if (isNodeActive('anc_input') && !next.some((graphEdge) => graphEdge.toNode === 'anc_filter' && graphEdge.toPin === 'pin-in-anc')) {
    next.push(edge(`e_${Date.now()}_2`, 'anc_input', 'anc_filter', 'pin-in-anc', true));
  }
  if (!next.some((graphEdge) => graphEdge.fromNode === 'anc_filter')) {
    next.push(edge(`e_${Date.now()}_3`, 'anc_filter', firstDownstream, 'pin-in'));
  }
  return next;
}

/** Wire a newly added node into the chain. */
function addChainNodeWiring(type: NodeId, edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const chain = CANONICAL_MAIN_CHAIN;
  const idx = chain.indexOf(type);
  /** True for a node on the canvas that is not locked. */
  const usable = (nid: NodeId): boolean => isNodeActive(nid) && !isNodeLocked(nid);
  let pred: NodeId | null = null;
  for (let i = idx - 1; i >= 0; i--) if (usable(chain[i])) { pred = chain[i]; break; }
  let succ: NodeId | null = null;
  for (let i = idx + 1; i < chain.length; i++) if (usable(chain[i])) { succ = chain[i]; break; }
  if (!pred) return next;
  const outEdge = next.find((graphEdge) => graphEdge.fromNode === pred && graphEdge.toNode !== type);
  if (outEdge) {
    next = next.filter((graphEdge) => graphEdge.id !== outEdge.id);
    if (!next.some((graphEdge) => graphEdge.fromNode === pred && graphEdge.toNode === type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
    if (!next.some((graphEdge) => graphEdge.fromNode === type && graphEdge.toNode === outEdge.toNode)) {
      next.push(edge(`e_${Date.now()}_${type}_out`, type, outEdge.toNode, outEdge.toPin));
    }
    return next;
  }
  if (!next.some((graphEdge) => graphEdge.fromNode === pred && graphEdge.toNode === type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
  if (succ && !next.some((graphEdge) => graphEdge.fromNode === type && graphEdge.toNode === succ)) {
    next.push(edge(`e_${Date.now()}_${type}_out`, type, succ, succ === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  return next;
}

/** Add a node to the canvas and wire it. */
export function addNode(type: NodeId): void {
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked: it is not implemented yet.`, 'error');
    return;
  }
  if (type === 'anc_filter' && !isNodeActive('anc_input')) {
    showToast('Add the ANC Mic Input first. The ANC Filter needs it to hear the room noise.', 'error');
    return;
  }
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  activeNodes.add(type);
  if (type === 'anc_filter') graphEdges.value = addAncFilterWiring([...graphEdges.value]);
  else if (type !== 'anc_input') graphEdges.value = addChainNodeWiring(type, [...graphEdges.value]);
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** Remove a node and close the gap in the chain. */
export function removeNode(type: NodeId): void {
  if (type === 'input' || type === 'output') return;
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  activeNodes.delete(type);
  let bridgeFrom: GraphEdge | null = null;
  let bridgeTo: GraphEdge | null = null;
  if (type !== 'anc_input' && type !== 'anc_filter') {
    const incoming = graphEdges.value.filter((graphEdge) => graphEdge.toNode === type);
    const outgoing = graphEdges.value.filter((graphEdge) => graphEdge.fromNode === type);
    if (incoming.length === 1 && outgoing.length === 1) {
      bridgeFrom = incoming[0];
      bridgeTo = outgoing[0];
    }
  }
  let next = graphEdges.value.filter((graphEdge) => graphEdge.fromNode !== type && graphEdge.toNode !== type);
  if (bridgeFrom && bridgeTo) {
    const incomingEdge = bridgeFrom;
    const outgoingEdge = bridgeTo;
    if (isNodeActive(incomingEdge.fromNode) && isNodeActive(outgoingEdge.toNode) && !next.some((graphEdge) => graphEdge.fromNode === incomingEdge.fromNode && graphEdge.toNode === outgoingEdge.toNode)) {
      next.push({ id: `e_${Date.now()}_${type}_br`, fromNode: incomingEdge.fromNode, fromPin: incomingEdge.fromPin || 'pin-out', toNode: outgoingEdge.toNode, toPin: outgoingEdge.toPin || 'pin-in', isAnc: false });
    }
  }
  if (type === 'anc_input' && isNodeActive('anc_filter')) {
    activeNodes.delete('anc_filter');
    next = next.filter((graphEdge) => graphEdge.fromNode !== 'anc_filter' && graphEdge.toNode !== 'anc_filter');
    const target: NodeId = isNodeActive('gate') ? 'gate' : isNodeActive('aec') ? 'aec' : 'output';
    if (isNodeActive('input') && !next.some((graphEdge) => graphEdge.fromNode === 'input')) next.push(edge(`e_${Date.now()}_br`, 'input', target, 'pin-in'));
  }
  graphEdges.value = next;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

/** Add the node, or remove it if it is there. */
export function toggleNode(type: NodeId): void {
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked: it is not implemented yet.`, 'error');
    return;
  }
  if (isNodeActive(type)) removeNode(type);
  else addNode(type);
}

/** Set the size of the window within its limits. */
export function setWindowSize(w: number, h: number, skipSync = false): void {
  windowSize.width = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(w)));
  windowSize.height = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(h)));
  if (!skipSync && !bridge.isHydrating) void syncLayout({ ui: { width: windowSize.width, height: windowSize.height } });
}

/** Switch between the largest and the usual window size. */
export function toggleMaxWindow(): void {
  if (windowSize.width === WIN_BOUNDS.MAX_W && windowSize.height === WIN_BOUNDS.MAX_H) setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
  else setWindowSize(WIN_BOUNDS.MAX_W, WIN_BOUNDS.MAX_H);
}

/** Choose the assumed class of computer. */
export function setHardwareTier(tier: HardwareTier, skipSync = false): void {
  if (!HARDWARE_TIERS.includes(tier)) return;
  globalState.hardwareTier = tier;
  if (!skipSync && !bridge.isHydrating) void syncGlobalSettings({ hardware_tier: tier, silent: true });
}

/** Go on to the next class of computer. */
export function cycleHardwareTier(): void {
  const current = globalState.hardwareTier || 'high';
  setHardwareTier(HARDWARE_TIERS[(HARDWARE_TIERS.indexOf(current) + 1) % HARDWARE_TIERS.length]);
}
