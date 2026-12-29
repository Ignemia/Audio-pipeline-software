// The switches of a node dialog: sent one after the other, and a refused one goes back alone.
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { connection } from './connection';
import { scheduleNodePreview, syncNodeParams } from './nodeParamQueue';
import { deepCopy, popup, redrawPopup } from './wsState';

/** The switches of one dialog that still wait for an answer. */
interface ToggleQueue {
  tail: Promise<void>;
  open: number;
  cancelled: boolean;
  waiting: Map<string, number>;
  accepted: Map<string, unknown>;
}

const toggleQueues = new WeakMap<NodeBaseState, ToggleQueue>();

/** Popup state for one request: this toggle's value, and the accepted one for every other waiting key. */
function stateForToggle(nodeState: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): NodeBaseState {
  const body = deepCopy(nodeState);
  for (const [waitingKey, count] of queue.waiting) {
    if (count > 0) body[waitingKey] = queue.accepted.get(waitingKey);
  }
  body[key] = value;
  return body;
}

/**
 * Every PUT sends the whole popup state, so a value the backend rejected must not stay in it: it
 * would make every later edit and Apply fail too. Toggles are therefore sent one at a time, and a
 * rejection undoes only its own toggle (KD-038, KD-048).
 */
async function sendToggle(type: NodeId, nodeState: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): Promise<void> {
  const ok = queue.cancelled || (await syncNodeParams(type, stateForToggle(nodeState, key, value, queue), true));
  const left = (queue.waiting.get(key) ?? 1) - 1;
  queue.waiting.set(key, left);
  queue.open -= 1;
  if (ok) {
    queue.accepted.set(key, value);
    return;
  }
  if (!connection.online) return;
  if (left === 0 && nodeState[key] === value) {
    const accepted = queue.accepted.get(key);
    if (accepted === undefined) delete nodeState[key];
    else nodeState[key] = accepted;
  }
  if (popup.tempState !== nodeState) return;
  redrawPopup();
  // Slider edits made meanwhile were sent together with the rejected value: send them again.
  if (queue.open === 0) scheduleNodePreview(type, nodeState);
}

/** Set a switch and send it after those before it. */
export function queueToggle(type: NodeId, nodeState: NodeBaseState, key: string, value: unknown): void {
  const queue = toggleQueues.get(nodeState) ?? {
    tail: Promise.resolve(),
    open: 0,
    cancelled: false,
    waiting: new Map<string, number>(),
    accepted: new Map<string, unknown>(),
  };
  toggleQueues.set(nodeState, queue);
  const waiting = queue.waiting.get(key) ?? 0;
  if (waiting === 0) queue.accepted.set(key, nodeState[key]);
  queue.waiting.set(key, waiting + 1);
  queue.open += 1;
  nodeState[key] = value;
  queue.tail = queue.tail.then(() => sendToggle(type, nodeState, key, value, queue));
}

/** Run action once no toggle of this popup state is open, counting those clicked while waiting (KD-058). */
export function whenTogglesSettled(nodeState: NodeBaseState | null, action: () => void): void {
  const queue = nodeState ? toggleQueues.get(nodeState) : undefined;
  if (!queue || queue.open === 0) action();
  else void queue.tail.then(() => whenTogglesSettled(nodeState, action));
}

/** Send no more of the switches that still wait. */
export function cancelToggles(nodeState: NodeBaseState | null): void {
  const queue = nodeState ? toggleQueues.get(nodeState) : undefined;
  if (queue) queue.cancelled = true;
}
