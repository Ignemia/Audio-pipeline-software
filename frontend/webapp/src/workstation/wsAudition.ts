// Audition and general monitor logic: master chain, solo, multi, echo canceller guard.
import { API_PATHS } from '../constants/apiPaths';
import { computed, reactive } from 'vue';
import { MASTER_AUDITION } from '../constants/auditionConstants';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { AuditionMode, AuditionState, NodeId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { formatAuditionSelectionLabel } from './auditionLabel';
import { auditionModeOf } from './auditionAnswer';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { signalOrder, wiredChain } from './graphOrder';
import { showToast } from './toast';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { activeNodes, ALL_CANVAS_NODES, graphEdges, nodeStates, popup, ui } from './wsState';
import { liveMonitor } from './wsTransport';

/** What is heard, and the selection it goes back to. Only this module changes it. */
export const listening = reactive({
  generalMonitorCustom: false,
  generalMonitorIds: new Set<string>(),
  keepAecOnMonitor: true,
  activeAudition: MASTER_AUDITION as AuditionState,
  auditionGuarded: false, // the echo canceller guards the node that is heard
});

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
  const aud = listening.activeAudition || MASTER_AUDITION;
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
  const label = formatAuditionSelectionLabel(listening.activeAudition);
  return listening.auditionGuarded ? `${label} (Echo Guard)` : label;
});

/** Note what is heard from now on, and whether the echo canceller guards it. */
function select(selection: AuditionState, guarded = false): void {
  listening.activeAudition = selection;
  listening.auditionGuarded = guarded;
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
    audition: listening.activeAudition,
    isGuarded: listening.auditionGuarded,
    ownIds: listening.generalMonitorCustom ? [...listening.generalMonitorIds] : null,
  };
}

let accepted = shownState(); // what the app last said yes to
let newestRequest = 0;
let lastRequest: Promise<boolean> | null = null; // null while the app owes no answer

/** Show again what is really heard, and say why the choice did not work. */
function takeBack(reason: string): boolean {
  select(accepted.audition, accepted.isGuarded);
  listening.generalMonitorCustom = accepted.ownIds !== null;
  listening.generalMonitorIds.clear();
  for (const id of accepted.ownIds ?? []) listening.generalMonitorIds.add(id);
  showToast(`What you hear was not changed. ${reason}`, 'error');
  return false;
}

/** Send one selection; an answer to an older one than the newest is noted but not shown. */
async function sendAudition(request: number, payload: Record<string, unknown>, wanted: HeardState): Promise<boolean> {
  if (request !== newestRequest) return false; // a newer choice waits, this one was never heard
  try {
    const res = await apiCall('POST', API_PATHS.audition, payload);
    const isNewest = request === newestRequest;
    if (!isSuccess(res)) return isNewest && takeBack(messageOf(res, REFUSED_TEXT));
    const data = dataOf(res);
    const audition = data ? {
      mode: auditionModeOf(data.mode, wanted.audition.mode ?? 'output'),
      selected_node_ids: Array.isArray(data.selected_node_ids) ? (data.selected_node_ids as string[]) : [],
    } : wanted.audition;
    accepted = { ...wanted, audition };
    if (isNewest) {
      listening.activeAudition = audition;
      tellChangeWarning(res);
    }
    return isNewest;
  } catch (err) {
    return request === newestRequest && takeBack(failureText(err));
  }
}

/** Send a selection once the ones before it are answered; of those that wait only the newest is sent. */
async function queueAudition(payload: Record<string, unknown>): Promise<boolean> {
  const request = ++newestRequest;
  const wanted = shownState();
  /** Send this choice. */
  const send = (): Promise<boolean> => sendAudition(request, payload, wanted);
  const sent = lastRequest ? lastRequest.then(send) : send();
  lastRequest = sent;
  const isAccepted = await sent;
  if (lastRequest === sent) lastRequest = null;
  return isAccepted;
}

/**
 * Tell the app what to monitor and take over its answer. One request at a time, so that quick clicks
 * arrive in their order. A preview is played, but not saved as the user's own choice.
 */
export async function syncAudition(
  nodeIds: string[], explicitMode: AuditionMode | null = null, isPreview = false,
): Promise<boolean> {
  if (!connection.online) return false;
  const payload: Record<string, unknown> = { selected_node_ids: nodeIds };
  if (explicitMode) payload.mode = explicitMode;
  if (isPreview) payload.preview = true;
  return queueAudition(payload);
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
  if (!listening.generalMonitorCustom) {
    listening.generalMonitorIds.clear();
    for (const nid of getAppliedMonitorNodeIds()) listening.generalMonitorIds.add(nid);
    listening.generalMonitorCustom = true;
  }
  if (listening.generalMonitorIds.has(nodeType)) listening.generalMonitorIds.delete(nodeType);
  else listening.generalMonitorIds.add(nodeType);
  const masterIds = computeMasterWiredNodeIds();
  const matchesMaster =
    masterIds.length > 0 &&
    listening.generalMonitorIds.size === masterIds.length &&
    masterIds.every((id) => listening.generalMonitorIds.has(id));
  if (matchesMaster) {
    listening.generalMonitorCustom = false;
    listening.generalMonitorIds.clear();
    setMaster();
    return true;
  }
  hearChain(orderNodeIdsByGraph(Array.from(listening.generalMonitorIds)));
  return true;
}

/** Hear the node whose settings open, behind the echo canceller if that guards; the own choice stays saved. */
export function enterPopupAudition(type: NodeId): boolean {
  const aec = nodeStates.aec;
  const canGuardWithAec =
    liveMonitor.monitorEnabled &&
    listening.keepAecOnMonitor &&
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
    void syncAudition(ordered, 'multi', true);
    return true;
  }
  if (type === 'output') select(MASTER_AUDITION);
  else if (type === 'input') select({ mode: 'input', selected_node_ids: ['input'] });
  else select({ mode: 'solo', selected_node_ids: [type] });
  void syncAudition([type], null, true);
  return true;
}

/** Keep or drop the echo canceller while one node is heard. */
export function toggleKeepAecOnMonitor(enabled: boolean): boolean {
  listening.keepAecOnMonitor = Boolean(enabled);
  if (popup.nodeType) enterPopupAudition(popup.nodeType);
  return true;
}

/** Go back to what was monitored outside the dialog. */
export function restoreGeneralMonitor(): boolean {
  if (listening.generalMonitorCustom) {
    for (const nid of Array.from(listening.generalMonitorIds)) {
      if (!activeNodes.has(nid as NodeId) || isNodeLocked(nid)) listening.generalMonitorIds.delete(nid);
    }
    hearChain(orderNodeIdsByGraph(Array.from(listening.generalMonitorIds)));
    return true;
  }
  setMaster();
  return true;
}

/** The own selection outside the dialogs; null for the whole chain. */
export function ownSelection(): string[] | null {
  return listening.generalMonitorCustom ? [...listening.generalMonitorIds] : null;
}

/** Go back to an own selection noted before. */
export function returnToSelection(ids: string[] | null): boolean {
  listening.generalMonitorCustom = ids !== null;
  listening.generalMonitorIds.clear();
  for (const id of ids ?? []) listening.generalMonitorIds.add(id);
  ui.selectedNodeId = null;
  return restoreGeneralMonitor();
}

/** Forget the own selection and hear the whole chain. */
export function resetAuditionToMaster(): boolean {
  listening.generalMonitorCustom = false;
  listening.generalMonitorIds.clear();
  return restoreGeneralMonitor();
}

/** Take the nodes this environment locks out of the own selection. */
export function dropLockedNodes(): void {
  for (const nid of Array.from(listening.generalMonitorIds)) {
    if (isNodeLocked(nid)) listening.generalMonitorIds.delete(nid);
  }
}

/** Drop nodes that are gone from the selection and order it again. */
export function onGraphTopologyChanged(): boolean {
  for (const nid of Array.from(listening.generalMonitorIds)) {
    if (!activeNodes.has(nid as NodeId) || isNodeLocked(nid)) listening.generalMonitorIds.delete(nid);
  }
  if (listening.generalMonitorCustom && !popup.nodeType) {
    const ordered = orderNodeIdsByGraph(Array.from(listening.generalMonitorIds));
    if (connection.isHydrating) showChain(ordered);
    else hearChain(ordered);
  }
  return true;
}

/** Take over what the app says is monitored. */
export function syncAuditionStateFromServer(aud: AuditionState | null): boolean {
  if (!aud) return false;
  const ids = aud.selected_node_ids;
  ui.selectedNodeId = null;
  listening.generalMonitorIds.clear();
  if (aud.mode === 'multi') {
    listening.generalMonitorCustom = true;
    for (const nid of ids) listening.generalMonitorIds.add(nid);
    select({ mode: 'multi', selected_node_ids: [...ids] });
  } else {
    listening.generalMonitorCustom = false;
    select({ mode: aud.mode, selected_node_ids: [...ids] });
    if (aud.mode === 'solo' && ids.length === 1) ui.selectedNodeId = ids[0];
  }
  accepted = shownState();
  return true;
}

/** Take over the saved choice for when the open dialog closes; what is heard stays. */
function adoptOwnSelection(saved: AuditionState): boolean {
  const { activeAudition, auditionGuarded } = listening;
  const { selectedNodeId } = ui;
  const { audition, isGuarded } = accepted;
  syncAuditionStateFromServer(saved);
  accepted = { ...accepted, audition, isGuarded };
  select(activeAudition, auditionGuarded);
  ui.selectedNodeId = selectedNodeId;
  return true;
}

/** True when both are the same choice. */
function isSameAudition(one: AuditionState, other: AuditionState): boolean {
  return one.mode === other.mode && one.selected_node_ids.join() === other.selected_node_ids.join();
}

/**
 * Take over the saved choice of the user. The app may still play the node of a dialog that was open when
 * its page went away: without a dialog here it goes back to the saved choice. An open dialog stays heard.
 */
export function adoptSavedAudition(saved: AuditionState | null, heard: AuditionState | null): boolean {
  if (popup.nodeType && saved) return adoptOwnSelection(saved);
  if (!saved || !heard || isSameAudition(saved, heard)) return syncAuditionStateFromServer(heard ?? saved);
  syncAuditionStateFromServer(saved);
  accepted = { ...accepted, audition: heard };
  void queueAudition({ selected_node_ids: saved.selected_node_ids, mode: saved.mode });
  return true;
}
