// Node dialog: open, OK and Cancel with a snapshot, Basic and Advanced, presets, bypass and switches.
import { NODE_PRESETS } from '../constants/nodePresets';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { connection } from './connection';
import { closeHelp } from './helpBox';
import { dialogHooks } from './nodeDialogHooks';
import { dropChangedPreset } from './nodePresetGuard';
import { cancelNodePreview, scheduleNodePreview, syncNodeParams } from './nodeParamQueue';
import { saveNodeByHand } from './nodeSave';
import { showToast } from './toast';
import { cancelToggles, queueToggle, whenTogglesSettled } from './toggleQueue';
import { enterPopupAudition, restoreGeneralMonitor } from './wsAudition';
import { deepCopy, globalState, nodeStates, popup, redrawPopup, ui } from './wsState';
import { burstPlayer } from './wsTransport';

/** Switch the dialog between Basic and Advanced. */
export function setNodeConfigMode(mode: ConfigMode): void {
  closeHelp();
  popup.configMode = mode;
  if (popup.tempState) popup.tempState.mode = mode;
  if (popup.nodeType && popup.tempState) {
    scheduleNodePreview(popup.nodeType, popup.tempState);
  }
}

/** A choice made in the dialog. */
export function applyPopupToggle(key: string, value: unknown): boolean {
  return applyPopupChoice({ [key]: value });
}

/**
 * A choice that sets several values: the app takes or refuses all of them. The panel shows them by itself;
 * drawing it again would take the keyboard focus from the pressed button.
 */
export function applyPopupChoice(changes: Record<string, unknown>): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  closeHelp();
  if (popup.nodeType) {
    queueToggle(popup.nodeType, nodeState, changes);
    dropChangedPreset(popup.nodeType, nodeState);
    cancelNodePreview();
  } else Object.assign(nodeState, changes);
  return true;
}

/** Fill the dialog with a preset of the node. */
export function applyNodePreset(presetKey: string): void {
  const type = popup.nodeType;
  const nodeState = popup.tempState;
  if (!type || !nodeState || !NODE_PRESETS[type]) return;
  const preset = NODE_PRESETS[type][presetKey];
  if (!preset) return;
  nodeState._activePreset = presetKey;
  Object.assign(nodeState, deepCopy(preset.values));
  scheduleNodePreview(type, nodeState);
}

/** A value changed by hand: no preset is chosen any more. */
export function clearPresetSelection(): void {
  if (popup.tempState) popup.tempState._activePreset = null;
}

/** Open the settings of a node. */
export function openNodePopup(type: NodeId): void {
  if (ui.justDraggedNode) return;
  if (isNodeLocked(type)) {
    showToast(LOCKED_NODE_TEXT.refusal(type), 'error');
    return;
  }
  closeHelp();
  ui.selectedNodeId = type;
  popup.nodeType = type;
  popup.snapshot = deepCopy(nodeStates[type]);
  const temp = deepCopy(nodeStates[type]);
  popup.configMode = (nodeStates[type].mode as ConfigMode) || globalState.appMode;
  temp.mode = popup.configMode;
  popup.tempState = temp;
  enterPopupAudition(type);
  dialogHooks(type).onOpened?.();
  dialogHooks(type).onFilled?.();
  redrawPopup();
}

/** Turn the node on or off inside the dialog. */
export function togglePopupBypass(): void {
  if (!popup.tempState) return;
  popup.tempState.bypassed = !popup.tempState.bypassed;
  scheduleNodePreview(popup.nodeType, popup.tempState);
}

/** Title of the open dialog. */
export function popupTitle(): string {
  return popup.nodeType ? `${NODE_CATALOG_META[popup.nodeType].title} Settings` : 'Filter Settings';
}

/** Close the dialog; what is heard stays as it is. */
function dropNodeModal(): void {
  if (burstPlayer.isPlaying()) void burstPlayer.stop();
  ui.selectedNodeId = null;
  popup.nodeType = null;
  popup.tempState = null;
  popup.snapshot = null;
}

/** Close the dialog and go back to the general monitor. */
function closeNodeModal(): void {
  dropNodeModal();
  restoreGeneralMonitor();
}

/** Send no more of the previews and switches that still wait. */
function dropPreviews(): void {
  cancelNodePreview();
  cancelToggles(popup.tempState);
}

/** Forget what the open dialog was still going to send or to put back. */
function dropWaitingSends(): void {
  dropPreviews();
  if (popup.nodeType) dialogHooks(popup.nodeType).onDropped?.();
}

/**
 * Settings replaced every node's values: a dialog that holds the old ones closes and sends none of
 * them. With keepsHeard it also leaves what is heard to whoever replaced the settings.
 */
export function closeReplacedNodePopup(keepsHeard = false): boolean {
  if (!popup.nodeType) return false;
  dropWaitingSends();
  if (keepsHeard) dropNodeModal();
  else closeNodeModal();
  return true;
}

/** The app's values were read again: an open dialog stays on its tab, takes them and is heard again. */
export function refillNodePopup(): boolean {
  const type = popup.nodeType;
  if (!type) return false;
  dropWaitingSends();
  popup.snapshot = deepCopy(nodeStates[type]);
  popup.tempState = { ...deepCopy(nodeStates[type]), mode: popup.configMode };
  ui.selectedNodeId = type;
  enterPopupAudition(type);
  dialogHooks(type).onFilled?.();
  redrawPopup();
  return true;
}

/**
 * Settings changed the detail level of every node: the dialog and what Cancel restores take it too. The
 * result undoes that when the app refuses the new level.
 */
export function adoptDetailLevel(mode: ConfigMode): () => void {
  const { tempState, snapshot, configMode } = popup;
  if (!tempState || !snapshot) return () => {};
  const snapshotMode = snapshot.mode;
  popup.configMode = mode;
  tempState.mode = mode;
  snapshot.mode = mode;
  return () => {
    if (popup.snapshot !== snapshot) return; // closed, or filled again
    snapshot.mode = snapshotMode;
    if (popup.configMode !== mode) return; // the user went to the other tab meanwhile
    popup.configMode = configMode;
    tempState.mode = configMode;
    redrawPopup();
  };
}

/** OK in the dialog. */
export function applyNodePopup(): void {
  closeHelp();
  const nodeState = popup.tempState;
  // A toggle the backend refuses must not be saved, so wait for open replies (KD-048).
  whenTogglesSettled(nodeState, () => {
    if (nodeState && popup.tempState === nodeState) commitNodePopup();
  });
}

/** Save what the dialog holds and close it. */
function commitNodePopup(): void {
  const type = popup.nodeType;
  const nodeState = popup.tempState;
  if (!type || !nodeState) return;
  cancelNodePreview();
  void saveNodeByHand(type, nodeState, dialogHooks(type).onSaved?.(nodeState));
  closeNodeModal();
}

/** Cancel: put the values from before back. */
export function cancelNodePopup(): void {
  closeHelp();
  const type = popup.nodeType;
  const snap = popup.snapshot;
  const nodeState = popup.tempState;
  dropPreviews();
  if (!type) return;
  if (snap) {
    void syncNodeParams(type, snap, true);
    if (nodeState) dialogHooks(type).onCancelled?.(snap, nodeState);
  }
  dialogHooks(type).onDropped?.();
  closeNodeModal();
}

/** A value of the dialog changed: let the app preview it. */
export function onPopupBodyMutated(): void {
  if (!popup.nodeType || !popup.tempState) return;
  dropChangedPreset(popup.nodeType, popup.tempState);
  if (connection.online) scheduleNodePreview(popup.nodeType, popup.tempState);
}
