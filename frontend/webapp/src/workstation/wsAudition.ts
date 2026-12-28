// Audition and general monitor logic: master chain, solo, multi, echo canceller guard.
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { AUDITION_MODES } from '../types/pipeline';
import type { AuditionMode, NodeId } from '../types/pipeline';
import { showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess } from './wsHttp';
import {
  activeNodes,
  ALL_CANVAS_NODES,
  bridge,
  graphEdges,
  isNodeLocked,
  nodeStates,
  popup,
  ui,
  type AuditionSelection,
} from './wsState';

/** The nodes on the canvas that can be heard. */
function getActiveUnlockedNodes(): string[] {
  return ALL_CANVAS_NODES.filter((nid) => activeNodes.has(nid) && !isNodeLocked(nid));
}

/** These nodes in signal order. */
function kahnSortNodeIds(eligibleIds: string[]): string[] {
  const eligibleSet = new Set(eligibleIds);
  if (eligibleSet.size === 0) return [];
  const inDegree = new Map<string, number>();
  const adjacency = new Map<string, string[]>();
  const rank = new Map<string, number>();
  ALL_CANVAS_NODES.forEach((id, idx) => rank.set(id, idx));
  /** Order by the place in the list of all nodes. */
  const byRank = (a: string, b: string): number => (rank.get(a) ?? 999) - (rank.get(b) ?? 999);
  for (const id of eligibleSet) {
    inDegree.set(id, 0);
    adjacency.set(id, []);
  }
  for (const edge of graphEdges.value) {
    const src = edge.fromNode;
    const dst = edge.toNode;
    if (src !== dst && eligibleSet.has(src) && eligibleSet.has(dst)) {
      adjacency.get(src)!.push(dst);
      inDegree.set(dst, (inDegree.get(dst) ?? 0) + 1);
    }
  }
  const queue: string[] = [];
  for (const [id, degree] of inDegree.entries()) if (degree === 0) queue.push(id);
  queue.sort(byRank);
  const ordered: string[] = [];
  while (queue.length > 0) {
    const nodeId = queue.shift()!;
    ordered.push(nodeId);
    const neighbors = [...(adjacency.get(nodeId) ?? [])].sort(byRank);
    for (const neighbour of neighbors) {
      const nextDeg = (inDegree.get(neighbour) ?? 0) - 1;
      inDegree.set(neighbour, nextDeg);
      if (nextDeg === 0) {
        queue.push(neighbour);
        queue.sort(byRank);
      }
    }
  }
  return ordered;
}

/** The nodes wired between microphone and output. */
export function computeMasterWiredNodeIds(): string[] {
  const eligible = getActiveUnlockedNodes();
  const eligibleSet = new Set(eligible);
  if (!eligibleSet.has('input') || !eligibleSet.has('output')) return [];
  const downstream = new Map<string, string[]>();
  const upstream = new Map<string, string[]>();
  for (const id of eligibleSet) {
    downstream.set(id, []);
    upstream.set(id, []);
  }
  for (const edge of graphEdges.value) {
    if (eligibleSet.has(edge.fromNode) && eligibleSet.has(edge.toNode)) {
      downstream.get(edge.fromNode)!.push(edge.toNode);
      upstream.get(edge.toNode)!.push(edge.fromNode);
    }
  }
  /** Every node reached from a start. */
  const walk = (start: string, graph: Map<string, string[]>): Set<string> => {
    const seen = new Set<string>();
    const stack = [start];
    while (stack.length > 0) {
      const nodeId = stack.pop()!;
      if (seen.has(nodeId)) continue;
      seen.add(nodeId);
      for (const neighbour of graph.get(nodeId) || []) stack.push(neighbour);
    }
    return seen;
  };
  const fromInput = walk('input', downstream);
  if (!fromInput.has('output')) return [];
  const toOutput = walk('output', upstream);
  const orderedAll = kahnSortNodeIds(eligible);
  if (orderedAll.length === eligible.length) return orderedAll.filter((id) => toOutput.has(id));
  return Array.from(toOutput);
}

/** The wanted nodes in signal order, unwired ones last. */
function orderNodeIdsByGraph(nodeIds: string[]): string[] {
  const wanted = new Set(nodeIds);
  const ordered = kahnSortNodeIds(getActiveUnlockedNodes()).filter((id) => wanted.has(id));
  const seen = new Set(ordered);
  for (const id of nodeIds) {
    if (!seen.has(id) && activeNodes.has(id as NodeId) && !isNodeLocked(id)) {
      ordered.push(id);
      seen.add(id);
    }
  }
  return ordered;
}

/** The nodes that are heard now. */
export function getAppliedMonitorNodeIds(): Set<string> {
  const aud = bridge.activeAudition || { mode: 'output', selected_node_ids: ['output'] };
  const ids = Array.isArray(aud.selected_node_ids) ? aud.selected_node_ids : [];
  const mode = aud.mode || 'output';
  /** True for a node that can be heard. */
  const isUsable = (id: string): boolean => activeNodes.has(id as NodeId) && !isNodeLocked(id);
  if (mode === 'output') return new Set(computeMasterWiredNodeIds());
  if (mode === 'input') return new Set(isUsable('input') ? ['input'] : []);
  if (mode === 'solo') return new Set(['input', ...ids].filter(isUsable));
  return new Set(ids.filter(isUsable));
}

/** The title of a node. */
function displayName(nid: string): string {
  const meta = NODE_CATALOG_META[nid as NodeId];
  return meta ? meta.title : nid;
}

/** What is heard, as text. */
export function formatAuditionSelectionLabel(aud: AuditionSelection | null): string | null {
  if (!aud || typeof aud !== 'object') return null;
  const ids = Array.isArray(aud.selected_node_ids) ? aud.selected_node_ids : [];
  if (aud.mode === 'output') return 'Master Output';
  if (aud.mode === 'input') return 'Mic Input';
  if (aud.mode === 'solo' && ids.length === 1) return `Solo (Mic Input → ${displayName(ids[0])})`;
  if (aud.mode === 'multi') {
    if (ids.length === 0) return 'Raw Bypass (No Nodes)';
    return `Chain (${ids.map(displayName).join(' → ')})`;
  }
  if (ids.length > 0) return `Chain (${ids.map(displayName).join(' → ')})`;
  return typeof aud.label === 'string' ? aud.label : null;
}

/** Show what is heard in the status bar. */
function setPill(label: string | null): void {
  bridge.auditionPillText = String(label || 'Master Output');
}

/** The mode an answer names, else the fallback. */
function auditionModeOf(value: unknown, fallback: AuditionMode): AuditionMode {
  return AUDITION_MODES.find((mode) => mode === value) ?? fallback;
}

/** Tell the app what to monitor and take over its answer. */
export async function syncAudition(nodeIds: string[], explicitMode: AuditionMode | null = null): Promise<boolean> {
  if (!bridge.online) return false;
  const reqSeq = ++bridge.auditionRequestSeq;
  try {
    const payload: Record<string, unknown> = { selected_node_ids: nodeIds };
    if (explicitMode) payload.mode = explicitMode;
    const res = await apiCall('POST', '/api/audition', payload);
    if (!res.ok) return false;
    if (reqSeq !== bridge.auditionRequestSeq) return false;
    const data = dataOf(res);
    if (isSuccess(res) && data) {
      bridge.activeAudition = {
        mode: auditionModeOf(data.mode, explicitMode || 'output'),
        selected_node_ids: Array.isArray(data.selected_node_ids) ? (data.selected_node_ids as string[]) : [],
      };
      const formatted = formatAuditionSelectionLabel(bridge.activeAudition);
      if (formatted) setPill(formatted);
    }
    return true;
  } catch {
    return false;
  }
}

/** Show the chosen nodes as the chain that is heard. */
function showChain(ordered: string[]): void {
  bridge.activeAudition = { mode: 'multi', selected_node_ids: ordered };
  setPill(formatAuditionSelectionLabel(bridge.activeAudition) || 'Raw Bypass (No Nodes)');
}

/** Hear the chosen nodes as a chain. */
function hearChain(ordered: string[]): void {
  showChain(ordered);
  void syncAudition(ordered, 'multi');
}

/** Hear the whole chain again. */
function setMaster(): void {
  bridge.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
  setPill('Master Output');
  void syncAudition(['output']);
}

/** Add a node to what is monitored, or take it out. */
export function toggleGeneralMonitorNode(nodeType: NodeId): boolean {
  if (isNodeLocked(nodeType)) {
    showToast(`'${nodeType}' is locked: it is not implemented yet.`, 'error');
    return false;
  }
  if (!activeNodes.has(nodeType)) return false;
  if (!bridge.generalMonitorCustom) {
    bridge.generalMonitorIds.clear();
    for (const nid of getAppliedMonitorNodeIds()) bridge.generalMonitorIds.add(nid);
    bridge.generalMonitorCustom = true;
  }
  if (bridge.generalMonitorIds.has(nodeType)) bridge.generalMonitorIds.delete(nodeType);
  else bridge.generalMonitorIds.add(nodeType);
  const masterIds = computeMasterWiredNodeIds();
  const matchesMaster =
    masterIds.length > 0 &&
    bridge.generalMonitorIds.size === masterIds.length &&
    masterIds.every((id) => bridge.generalMonitorIds.has(id));
  if (matchesMaster) {
    bridge.generalMonitorCustom = false;
    bridge.generalMonitorIds.clear();
    setMaster();
    return true;
  }
  hearChain(orderNodeIdsByGraph(Array.from(bridge.generalMonitorIds)));
  return true;
}

/** Hear the node whose settings open, behind the echo canceller if that guards. */
export function enterPopupAudition(type: NodeId): boolean {
  const aec = nodeStates.aec;
  const canGuardWithAec =
    bridge.monitorEnabled &&
    bridge.keepAecOnMonitor &&
    activeNodes.has('aec') &&
    Boolean(aec) &&
    !aec.bypassed &&
    aec.cancelSpeakerLoop !== false &&
    type !== 'aec' &&
    type !== 'output';
  if (canGuardWithAec) {
    const guardedIds = type === 'input' ? ['input', 'aec'] : ['input', 'aec', type];
    const ordered = orderNodeIdsByGraph(guardedIds);
    bridge.activeAudition = { mode: 'multi', selected_node_ids: ordered };
    const label = formatAuditionSelectionLabel(bridge.activeAudition);
    if (label) setPill(`${label} (AEC Guard)`);
    void syncAudition(ordered, 'multi');
    return true;
  }
  if (type === 'output') bridge.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
  else if (type === 'input') bridge.activeAudition = { mode: 'input', selected_node_ids: ['input'] };
  else bridge.activeAudition = { mode: 'solo', selected_node_ids: [type] };
  const label = formatAuditionSelectionLabel(bridge.activeAudition);
  if (label) setPill(label);
  void syncAudition([type]);
  return true;
}

/** Keep or drop the echo canceller while one node is heard. */
export function toggleKeepAecOnMonitor(enabled: boolean): boolean {
  bridge.keepAecOnMonitor = Boolean(enabled);
  if (popup.nodeType) enterPopupAudition(popup.nodeType);
  return true;
}

/** Go back to what was monitored outside the dialog. */
export function restoreGeneralMonitor(): boolean {
  if (bridge.generalMonitorCustom) {
    for (const nid of Array.from(bridge.generalMonitorIds)) {
      if (!activeNodes.has(nid as NodeId) || isNodeLocked(nid)) bridge.generalMonitorIds.delete(nid);
    }
    hearChain(orderNodeIdsByGraph(Array.from(bridge.generalMonitorIds)));
    return true;
  }
  setMaster();
  return true;
}

/** Forget the own selection and hear the whole chain. */
export function resetAuditionToMaster(): boolean {
  bridge.generalMonitorCustom = false;
  bridge.generalMonitorIds.clear();
  return restoreGeneralMonitor();
}

/** Drop nodes that are gone from the selection and order it again. */
export function onGraphTopologyChanged(): boolean {
  for (const nid of Array.from(bridge.generalMonitorIds)) {
    if (!activeNodes.has(nid as NodeId) || isNodeLocked(nid)) bridge.generalMonitorIds.delete(nid);
  }
  if (bridge.generalMonitorCustom && !popup.nodeType) {
    const ordered = orderNodeIdsByGraph(Array.from(bridge.generalMonitorIds));
    if (bridge.isHydrating) showChain(ordered);
    else hearChain(ordered);
  }
  return true;
}

/** Take over what the app says is monitored. */
export function syncAuditionStateFromServer(aud: Record<string, unknown>): boolean {
  if (!aud || !Array.isArray(aud.selected_node_ids)) return false;
  const ids = aud.selected_node_ids as string[];
  ui.selectedNodeId = null;
  bridge.generalMonitorIds.clear();
  if (aud.mode === 'multi') {
    bridge.generalMonitorCustom = true;
    for (const nid of ids) bridge.generalMonitorIds.add(nid);
    bridge.activeAudition = { mode: 'multi', selected_node_ids: [...ids] };
  } else {
    bridge.generalMonitorCustom = false;
    bridge.activeAudition = { mode: auditionModeOf(aud.mode, 'output'), selected_node_ids: [...ids] };
    if (aud.mode === 'solo' && ids.length === 1) ui.selectedNodeId = ids[0];
  }
  const formatted = formatAuditionSelectionLabel(bridge.activeAudition);
  if (formatted) setPill(formatted);
  else if (typeof aud.label === 'string') setPill(aud.label);
  return true;
}
