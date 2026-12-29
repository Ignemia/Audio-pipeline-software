// Settings changed by somebody else, for example in another tab: the page takes them over.
import { CHANGED_ELSEWHERE_TOAST, TOAST_NOTICE_MS } from '../constants/toastConstants';
import type { NodeId } from '../types/pipeline';
import { hasOpenChanges } from './savedChange';
import type { ServerState } from './serverState';
import { applyHydratedSettings } from './settingsHydration';
import { refillSettings } from './settingsSession';
import { showToast } from './toast';
import { isUserBusy } from './userInput';
import { hasWrittenSince } from './wsHttp';
import { applyMonitorOutput } from './wsMonitorOutput';
import { loadOutputRouting } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';
import { globalState, nodeStates, popup } from './wsState';
import { adoptBufferSize } from './wsTransport';

let knownRevision: number | null = null; // of the settings the page has

/** The page has taken over these settings. */
export function noteRevision(revision: number | null): void {
  knownRevision = revision;
}

/** The values of a node as text; no preset is the same as none named. */
function nodeText(nodeId: NodeId): string {
  const { _activePreset: preset, ...values } = nodeStates[nodeId];
  return JSON.stringify([preset || null, values]);
}

/**
 * Take over settings the page does not know yet. The page's own saves count as well: then it shows the same
 * already. While an own change waits or was sent after the question (`mark`), or the user drags or types,
 * the next poll does it. An open dialog is filled again only when its own filter changed.
 */
export async function takeOverSettings(state: ServerState, mark: number): Promise<boolean> {
  if (state.revision === null || state.revision === knownRevision) return false;
  if (hasOpenChanges() || hasWrittenSince(mark) || isUserBusy()) return false;
  const openNode = popup.nodeType;
  const nodeBefore = openNode && nodeText(openNode);
  const phonesBefore = globalState.phones;
  const extras = { storagePath: state.storagePath, engineMicIndex: state.micIndex };
  if (!applyHydratedSettings(state.settings, extras)) return false;
  noteRevision(state.revision);
  if (state.bufferSize !== null) adoptBufferSize(state.bufferSize); // the engine may run with another one than saved
  if (openNode && nodeText(openNode) !== nodeBefore) {
    refillNodePopup();
    showToast(CHANGED_ELSEWHERE_TOAST, 'plain', TOAST_NOTICE_MS);
  }
  refillSettings(true); // the user's unsaved changes still wait
  if (globalState.phones !== phonesBefore) {
    await loadOutputRouting(); // only now is it known who plays the monitor
    void applyMonitorOutput(globalState.phones);
  }
  return true;
}
