// Audition and general monitor logic: master chain, solo, multi, echo canceller guard.
import { API_PATHS } from '../constants/apiPaths';
import { computed } from 'vue';
import { MASTER_AUDITION } from '../constants/auditionConstants';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import { AUDITION_MODES } from '../types/pipeline';
import type { AuditionMode, AuditionState, NodeId } from '../types/pipeline';
import { formatAuditionSelectionLabel } from './auditionLabel';
import { signalOrder, wiredChain } from './graphOrder';
import { showToast } from './toast';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import {
  activeNodes,
  ALL_CANVAS_NODES,
  bridge,
  graphEdges,
  isNodeLocked,
  nodeStates,
  popup,
  ui,
} from './wsState';

/** The nodes on the canvas that can be heard. */
function getActiveUnlockedNodes(): string[] {
  return ALL_CANVAS_NODES.filter((nid) => activeNodes.has(nid) && !isNodeLocked(nid));
}

/** The nodes wired between microphone and output. */
export function computeMasterWiredNodeIds(): string[] {
  return wiredChain(getActiveUnlockedNodes(), graphEdges.value, 'input', 'output');
}

/** The wanted nodes in signal order, unwired ones last. */
function orderNodeIdsByGraph(nodeIds: string[]): string[] {
  const wanted = new Set(nodeIds);
  const ordered = signalOrder(getActiveUnlockedNodes(), graphEdges.value).filter((id) => wanted.has(id));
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
  const aud = bridge.activeAudition || MASTER_AUDITION;
  const ids = Array.isArray(aud.selected_node_ids) ? aud.selected_node_ids : [];
  const mode = aud.mode || 'output';
  /** True for a node that can be heard. */
  const isUsable = (id: string): boolean => activeNodes.has(id as NodeId) && !isNodeLocked(id);
  if (mode === 'output') return new Set(computeMasterWiredNodeIds());
  if (mode === 'input') return new Set(isUsable('input') ? ['input'] : []);
  if (mode === 'solo') return new Set(['input', ...ids].filter(isUsable));
  return new Set(ids.filter(isUsable));
}

/** What the status bar says is heard. */
export const auditionPillText = computed((): string => {
  const label = formatAuditionSelectionLabel(bridge.activeAudition);
  return bridge.auditionGuarded ? `${label} (AEC Guard)` : label;
});

/** Note what is heard from now on, and whether the echo canceller guards it. */
function select(selection: AuditionState, guarded = false): void {
  bridge.activeAudition = selection;
  bridge.auditionGuarded = guarded;
}

/** The mode an answer names, else the fallback. */
function auditionModeOf(value: unknown, fallback: AuditionMode): AuditionMode {
  return AUDITION_MODES.find((mode) => mode === value) ?? fallback;
}

/** What is heard, and the own selection it goes back to when a dialog closes. */
interface HeardState {
  audition: AuditionState;
  isGuarded: boolean;
  ownIds: string[] | null; // null: the whole chain
}

/** What the page shows as heard now. */
function shownState(): HeardState {
  return {
    audition: bridge.activeAudition,
    isGuarded: bridge.auditionGuarded,
    ownIds: bridge.generalMonitorCustom ? [...bridge.generalMonitorIds] : null,
  };
}

let accepted = shownState(); // what the app last said yes to
let newestRequest = 0;
let lastRequest: Promise<boolean> | null = null; // null while the app owes no answer

/** Show again what is really heard, and say why the choice did not work. */
function takeBack(reason: string): boolean {
  select(accepted.audition, accepted.isGuarded);
  bridge.generalMonitorCustom = accepted.ownIds !== null;
  bridge.generalMonitorIds.clear();
  for (const id of accepted.ownIds ?? []) bridge.generalMonitorIds.add(id);
  showToast(`What you hear was not changed. ${reason}`, 'error');
  return false;
}

/** Send one selection; an answer to an older one than the newest is noted but not shown. */
async function sendAudition(request: number, payload: Record<string, unknown>, wanted: HeardState): Promise<boolean> {
  if (request !== newestRequest) return false; // a newer choice waits, this one was never heard
  try {
    const res = await apiCall('POST', API_PATHS.audition, payload);
    const isNewest = request === newestRequest;
    if (!res.ok || !isSuccess(res)) return isNewest && takeBack(messageOf(res, REFUSED_TEXT));
    const data = dataOf(res);
    const audition = data ? {
      mode: auditionModeOf(data.mode, wanted.audition.mode ?? 'output'),
      selected_node_ids: Array.isArray(data.selected_node_ids) ? (data.selected_node_ids as string[]) : [],
    } : wanted.audition;
    accepted = { ...wanted, audition };
    if (isNewest) bridge.activeAudition = audition;
    return isNewest;
  } catch (err) {
    return request === newestRequest && takeBack(failureText(err));
  }
}

/**
 * Tell the app what to monitor and take over its answer. One request at a time, so that quick clicks
 * arrive in their order; of those that wait only the newest is sent.
 */
export async function syncAudition(nodeIds: string[], explicitMode: AuditionMode | null = null): Promise<boolean> {
  if (!bridge.online) return false;
  const request = ++newestRequest;
  const payload: Record<string, unknown> = { selected_node_ids: nodeIds };
  if (explicitMode) payload.mode = explicitMode;
  const wanted = shownState();
  /** Send this choice. */
  const send = (): Promise<boolean> => sendAudition(request, payload, wanted);
  const sent = lastRequest ? lastRequest.then(send) : send();
  lastRequest = sent;
  const isAccepted = await sent;
  if (lastRequest === sent) lastRequest = null;
  return isAccepted;
}

/** Show the chosen nodes as the chain that is heard. */
function showChain(ordered: string[]): void {
  select({ mode: 'multi', selected_node_ids: ordered });
}

/** Hear the chosen nodes as a chain. */
function hearChain(ordered: string[]): void {
  showChain(ordered);
  void syncAudition(ordered, 'multi');
}

/** Hear the whole chain again. */
function setMaster(): void {
  select(MASTER_AUDITION);
  void syncAudition(MASTER_AUDITION.selected_node_ids);
}

/** Add a node to what is monitored, or take it out. */
export function toggleGeneralMonitorNode(nodeType: NodeId): boolean {
  if (isNodeLocked(nodeType)) {
    showToast(LOCKED_NODE_TEXT.refusal(nodeType), 'error');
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
    select({ mode: 'multi', selected_node_ids: ordered }, true);
    void syncAudition(ordered, 'multi');
    return true;
  }
  if (type === 'output') select(MASTER_AUDITION);
  else if (type === 'input') select({ mode: 'input', selected_node_ids: ['input'] });
  else select({ mode: 'solo', selected_node_ids: [type] });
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
    select({ mode: 'multi', selected_node_ids: [...ids] });
  } else {
    bridge.generalMonitorCustom = false;
    select({ mode: auditionModeOf(aud.mode, 'output'), selected_node_ids: [...ids] });
    if (aud.mode === 'solo' && ids.length === 1) ui.selectedNodeId = ids[0];
  }
  accepted = shownState();
  return true;
}
