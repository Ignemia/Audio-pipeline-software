// Port of the legacy canvas graph editing (connect/remove edges, add/remove/toggle nodes,
// auto-arrange, default wiring) plus window sizing and hardware-tier simulation.
import { WIN_BOUNDS, createDefaultNodePositions } from '../constants/pipelineDefaults';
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

type InPin = GraphEdge['toPin'];

function cloneEdges(): GraphEdge[] {
  return graphEdges.value.map((e) => ({ ...e }));
}

function edge(id: string, fromNode: NodeId, toNode: NodeId, toPin: InPin, isAnc = false): GraphEdge {
  return { id, fromNode, fromPin: 'pin-out', toNode, toPin, isAnc };
}

export function connectNodes(fromNode: NodeId, fromPin: string, toNode: NodeId, toPin: InPin): boolean {
  if (fromNode === toNode) return false;
  if (isNodeLocked(fromNode) || isNodeLocked(toNode)) {
    showToast('Cannot wire locked node in Implemented-Only Test Env.', 'error');
    return false;
  }
  const previousEdges = cloneEdges();
  let next = graphEdges.value.filter((e) => !(e.toNode === toNode && e.toPin === toPin));
  next = next.filter((e) => !(e.fromNode === fromNode && e.fromPin === fromPin && e.toNode === toNode && e.toPin === toPin));
  const isAnc = toPin === 'pin-in-anc' || fromNode === 'anc_input';
  const edgeId = `edge_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`;
  next.push({ id: edgeId, fromNode, fromPin, toNode, toPin, isAnc });
  graphEdges.value = next;
  void syncGraphEdges(previousEdges);
  return true;
}

export function removeEdge(edgeId: string): void {
  const previousEdges = cloneEdges();
  graphEdges.value = graphEdges.value.filter((e) => e.id !== edgeId);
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

export function autoArrangeNodes(): void {
  Object.assign(nodePositions, createDefaultNodePositions());
  if (!bridge.isHydrating) void syncLayout({ node_positions: layoutPositionsPayload() });
}

export function resetDefaultWiring(): void {
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  const implOnly = Boolean(bridge.environment && bridge.environment.implemented_only);
  const isAvailable = (nid: NodeId): boolean => isNodeActive(nid) && (!implOnly || !isNodeLocked(nid));
  const chain = CANONICAL_MAIN_CHAIN.filter(isAvailable);
  const rebuilt: GraphEdge[] = [];
  for (let i = 0; i < chain.length - 1; i++) {
    const nxt = chain[i + 1];
    rebuilt.push(edge(`e_${i + 1}`, chain[i], nxt, nxt === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  if (isAvailable('anc_input') && isAvailable('anc_filter')) {
    rebuilt.push(edge('e-anc-ref', 'anc_input', 'anc_filter', 'pin-in-anc', true));
  }
  graphEdges.value = rebuilt;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

function addAncFilterWiring(edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const firstDownstream: NodeId = isNodeActive('gate') ? 'gate' : isNodeActive('aec') ? 'aec' : 'output';
  if (!next.some((e) => e.toNode === 'anc_filter' && e.toPin === 'pin-in-main')) {
    next = next.filter((e) => !(e.fromNode === 'input' && e.toNode === firstDownstream));
    next.push(edge(`e_${Date.now()}_1`, 'input', 'anc_filter', 'pin-in-main'));
  }
  if (isNodeActive('anc_input') && !next.some((e) => e.toNode === 'anc_filter' && e.toPin === 'pin-in-anc')) {
    next.push(edge(`e_${Date.now()}_2`, 'anc_input', 'anc_filter', 'pin-in-anc', true));
  }
  if (!next.some((e) => e.fromNode === 'anc_filter')) {
    next.push(edge(`e_${Date.now()}_3`, 'anc_filter', firstDownstream, 'pin-in'));
  }
  return next;
}

function addChainNodeWiring(type: NodeId, edges: GraphEdge[]): GraphEdge[] {
  let next = edges;
  const chain = CANONICAL_MAIN_CHAIN;
  const idx = chain.indexOf(type);
  const usable = (nid: NodeId): boolean => isNodeActive(nid) && !isNodeLocked(nid);
  let pred: NodeId | null = null;
  for (let i = idx - 1; i >= 0; i--) if (usable(chain[i])) { pred = chain[i]; break; }
  let succ: NodeId | null = null;
  for (let i = idx + 1; i < chain.length; i++) if (usable(chain[i])) { succ = chain[i]; break; }
  if (!pred) return next;
  const outEdge = next.find((e) => e.fromNode === pred && e.toNode !== type);
  if (outEdge) {
    next = next.filter((e) => e.id !== outEdge.id);
    if (!next.some((e) => e.fromNode === pred && e.toNode === type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
    if (!next.some((e) => e.fromNode === type && e.toNode === outEdge.toNode)) {
      next.push(edge(`e_${Date.now()}_${type}_out`, type, outEdge.toNode, outEdge.toPin));
    }
    return next;
  }
  if (!next.some((e) => e.fromNode === pred && e.toNode === type)) next.push(edge(`e_${Date.now()}_${type}_in`, pred, type, 'pin-in'));
  if (succ && !next.some((e) => e.fromNode === type && e.toNode === succ)) {
    next.push(edge(`e_${Date.now()}_${type}_out`, type, succ, succ === 'anc_filter' ? 'pin-in-main' : 'pin-in'));
  }
  return next;
}

export function addNode(type: NodeId): void {
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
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

export function removeNode(type: NodeId): void {
  if (type === 'input' || type === 'output') return;
  const previousEdges = cloneEdges();
  const previousActiveNodes = Array.from(activeNodes);
  activeNodes.delete(type);
  let bridgeFrom: GraphEdge | null = null;
  let bridgeTo: GraphEdge | null = null;
  if (type !== 'anc_input' && type !== 'anc_filter') {
    const incoming = graphEdges.value.filter((e) => e.toNode === type);
    const outgoing = graphEdges.value.filter((e) => e.fromNode === type);
    if (incoming.length === 1 && outgoing.length === 1) {
      bridgeFrom = incoming[0];
      bridgeTo = outgoing[0];
    }
  }
  let next = graphEdges.value.filter((e) => e.fromNode !== type && e.toNode !== type);
  if (bridgeFrom && bridgeTo) {
    const bf = bridgeFrom;
    const bt = bridgeTo;
    if (isNodeActive(bf.fromNode) && isNodeActive(bt.toNode) && !next.some((e) => e.fromNode === bf.fromNode && e.toNode === bt.toNode)) {
      next.push({ id: `e_${Date.now()}_${type}_br`, fromNode: bf.fromNode, fromPin: bf.fromPin || 'pin-out', toNode: bt.toNode, toPin: bt.toPin || 'pin-in', isAnc: false });
    }
  }
  if (type === 'anc_input' && isNodeActive('anc_filter')) {
    activeNodes.delete('anc_filter');
    next = next.filter((e) => e.fromNode !== 'anc_filter' && e.toNode !== 'anc_filter');
    const target: NodeId = isNodeActive('gate') ? 'gate' : isNodeActive('aec') ? 'aec' : 'output';
    if (isNodeActive('input') && !next.some((e) => e.fromNode === 'input')) next.push(edge(`e_${Date.now()}_br`, 'input', target, 'pin-in'));
  }
  graphEdges.value = next;
  void syncGraphEdges(previousEdges, previousActiveNodes);
}

export function toggleNode(type: NodeId): void {
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
    return;
  }
  if (isNodeActive(type)) removeNode(type);
  else addNode(type);
}

export function setWindowSize(w: number, h: number, skipSync = false): void {
  windowSize.width = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(w)));
  windowSize.height = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(h)));
  if (!skipSync && !bridge.isHydrating) void syncLayout({ ui: { width: windowSize.width, height: windowSize.height } });
}

export function toggleMaxWindow(): void {
  if (windowSize.width === WIN_BOUNDS.MAX_W && windowSize.height === WIN_BOUNDS.MAX_H) setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
  else setWindowSize(WIN_BOUNDS.MAX_W, WIN_BOUNDS.MAX_H);
}

export function setHardwareTier(tier: HardwareTier, skipSync = false): void {
  if (!['budget', 'mid', 'high'].includes(tier)) return;
  globalState.hardwareTier = tier;
  if (!skipSync && !bridge.isHydrating) void syncGlobalSettings({ hardware_tier: tier, silent: true });
}

export function cycleHardwareTier(): void {
  const order: HardwareTier[] = ['high', 'budget', 'mid'];
  const current = globalState.hardwareTier || 'high';
  setHardwareTier(order[(order.indexOf(current) + 1) % order.length]);
}
