// Sending the values of a node: one request after the other, and previews of a value still being changed.
import { API_PATHS } from '../constants/apiPaths';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { EQ_DRAG_INTERVAL_MS, PREVIEW_DEBOUNCE_MS } from '../constants/pollingConstants';
import { TOAST_LONG_MS } from '../constants/toastConstants';
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { warningOf } from './changeWarning';
import { connection } from './connection';
import { takeEqResponse } from './eqResponseStore';
import { createThrottle } from './eqThrottle';
import { tellChangeLost, tellPreviewUnanswered } from './saveFailure';
import { showToast } from './toast';
import { apiCall, dataOf, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { deepCopy } from './wsState';

let previewTimerId: number | null = null;
const previewSerials = new Map<NodeId, number>(); // a newer slider preview replaces a waiting one

const toldWarnings = new Map<NodeId, string>();

/** Say what went wrong beside a change that is in use; once, not again with every step of a slider. */
function tellWarning(nodeId: NodeId, warning: string): void {
  if (warning && warning !== toldWarnings.get(nodeId)) showToast(warning, 'error', TOAST_LONG_MS);
  toldWarnings.set(nodeId, warning);
}

/** Send the values of one node. */
async function putNodeParams(nodeId: NodeId, body: Record<string, unknown>): Promise<boolean> {
  try {
    const res = await apiCall('PUT', `${API_PATHS.nodes}/${encodeURIComponent(nodeId)}`, body);
    if (!isSuccess(res)) {
      showToast(`${NODE_CATALOG_META[nodeId].title} was not changed. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    const data = dataOf(res);
    tellWarning(nodeId, warningOf(res));
    if (nodeId === 'eq') takeEqResponse(data);
    return true;
  } catch {
    return body.preview ? tellPreviewUnanswered() : tellChangeLost();
  }
}

const nodeSends = new Map<NodeId, Promise<boolean>>();

/**
 * The values of a node as the app gets them. The microphone of Mic Input is left out: the global
 * settings change it, and the app sets it in the node itself. Sent with the node, a microphone that is
 * missing or refused would count as the one in use.
 */
function paramsOf(nodeId: NodeId, stateObj: NodeBaseState): Record<string, unknown> {
  if (nodeId !== 'input') return { ...stateObj };
  const { dev: _microphone, ...params } = stateObj;
  return params;
}

/**
 * Send the node state as it is now. Updates of one node go out one after another in call order,
 * so a slow reply can never put an older state on top of a newer one (KD-051).
 * isSuperseded is asked right before sending; true skips the request.
 */
export function syncNodeParams(
  nodeId: NodeId,
  stateObj: NodeBaseState,
  isPreview = false,
  isSuperseded: () => boolean = () => false
): Promise<boolean> {
  if (!connection.online) return Promise.resolve(false);
  const body = deepCopy<Record<string, unknown>>({
    bypassed: Boolean(stateObj.bypassed),
    mode: stateObj.mode || 'basic',
    active_preset: stateObj._activePreset || null,
    preview: Boolean(isPreview),
    params: paramsOf(nodeId, stateObj),
  });
  const previous = nodeSends.get(nodeId) ?? Promise.resolve(true);
  const send = previous.then(() => (isSuperseded() ? true : putNodeParams(nodeId, body)));
  nodeSends.set(nodeId, send);
  return send;
}

/** Send a value that is still being changed; a newer one of the same node takes its place. */
function sendPreview(nodeId: NodeId, snapshot: NodeBaseState): void {
  const serial = (previewSerials.get(nodeId) ?? 0) + 1;
  previewSerials.set(nodeId, serial);
  void syncNodeParams(nodeId, snapshot, true, () => previewSerials.get(nodeId) !== serial);
}

// The equalizer is throttled, not debounced, so the sound follows a drag (EQ-U3).
const eqThrottle = createThrottle<NodeBaseState>(
  (snapshot) => sendPreview('eq', snapshot),
  EQ_DRAG_INTERVAL_MS,
  {
    /** The time the throttle counts in. */
    now: () => performance.now(),
    /** The timer of the throttle. */
    schedule: (run, delayMs) => void window.setTimeout(run, delayMs),
  }
);

/** Drop the previews that still wait. */
export function cancelNodePreview(): boolean {
  if (previewTimerId) window.clearTimeout(previewTimerId);
  previewTimerId = null;
  eqThrottle.cancel();
  for (const [nodeId, serial] of previewSerials) {
    previewSerials.set(nodeId, serial + 1);
  }
  return true;
}

/** Send the waiting equalizer value now, for example at the end of a drag. */
export function flushNodePreview(): void {
  eqThrottle.flush();
}

/** Let the app play a value that is still being changed. */
export function scheduleNodePreview(nodeId: NodeId | null, stateObj: NodeBaseState | null): boolean {
  if (!connection.online || !nodeId || !stateObj) return false;
  const snapshot = deepCopy(stateObj);
  if (nodeId === 'eq') {
    eqThrottle.push(snapshot);
    return true;
  }
  cancelNodePreview();
  previewTimerId = window.setTimeout(() => {
    previewTimerId = null;
    sendPreview(nodeId, snapshot);
  }, PREVIEW_DEBOUNCE_MS);
  return true;
}
