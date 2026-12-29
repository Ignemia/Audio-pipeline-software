// The switches of a node dialog: sent one after the other, and a refused one goes back alone.
// One switch may set several values; they are sent and go back together.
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

/** Popup state for one request: this toggle's values, and the accepted one for every other waiting key. */
function stateForToggle(nodeState: NodeBaseState, changes: Record<string, unknown>, queue: ToggleQueue): NodeBaseState {
  const body = deepCopy(nodeState);
  for (const [waitingKey, count] of queue.waiting) {
    if (count > 0) body[waitingKey] = queue.accepted.get(waitingKey);
  }
  Object.assign(body, changes);
  return body;
}

/**
 * Every PUT sends the whole popup state, so a value the backend rejected must not stay in it: it
 * would make every later edit and Apply fail too. Toggles are therefore sent one at a time, and a
 * rejection undoes only its own toggle (KD-038, KD-048).
 */
async function sendToggle(type: NodeId, nodeState: NodeBaseState, changes: Record<string, unknown>, queue: ToggleQueue): Promise<void> {
  const ok = queue.cancelled || (await syncNodeParams(type, stateForToggle(nodeState, changes, queue), true));
  for (const key of Object.keys(changes)) queue.waiting.set(key, (queue.waiting.get(key) ?? 1) - 1);
  queue.open -= 1;
  if (ok) {
    for (const [key, value] of Object.entries(changes)) queue.accepted.set(key, value);
    return;
  }
  if (!connection.online) return;
  for (const [key, value] of Object.entries(changes)) {
    if (queue.waiting.get(key) !== 0 || nodeState[key] !== value) continue;
    const accepted = queue.accepted.get(key);
    if (accepted === undefined) delete nodeState[key];
    else nodeState[key] = accepted;
  }
  if (popup.tempState !== nodeState) return;
  redrawPopup();
  // Slider edits made meanwhile were sent together with the rejected value: send them again.
  if (queue.open === 0) scheduleNodePreview(type, nodeState);
}

/** Set the values of a switch and send them after those before it. */
export function queueToggle(type: NodeId, nodeState: NodeBaseState, changes: Record<string, unknown>): void {
  const queue = toggleQueues.get(nodeState) ?? {
    tail: Promise.resolve(),
    open: 0,
    cancelled: false,
    waiting: new Map<string, number>(),
    accepted: new Map<string, unknown>(),
  };
  toggleQueues.set(nodeState, queue);
  for (const [key, value] of Object.entries(changes)) {
    const waiting = queue.waiting.get(key) ?? 0;
    if (waiting === 0) queue.accepted.set(key, nodeState[key]);
    queue.waiting.set(key, waiting + 1);
    nodeState[key] = value;
  }
  queue.open += 1;
  queue.tail = queue.tail.then(() => sendToggle(type, nodeState, changes, queue));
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
